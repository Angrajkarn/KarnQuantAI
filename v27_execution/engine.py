"""Offline-only long equity simulation. Units: INR, shares, fractional returns."""

from dataclasses import asdict, dataclass
from datetime import date
from math import isfinite


def require(ok: bool, reason: str):
    if not ok:
        raise ValueError(reason)


@dataclass(frozen=True)
class Fees:
    start: date
    end: date
    fixed: float = 20.0
    buy_bp: float = 10.0
    sell_bp: float = 10.0

    def charge(self, buy: float, sell: float, multiple: int) -> float:
        require(
            multiple in (1, 2)
            and all(
                isfinite(v) and v >= 0
                for v in [buy, sell, self.fixed, self.buy_bp, self.sell_bp]
            ),
            "invalid costs",
        )
        return multiple * (
            self.fixed + (buy * self.buy_bp + sell * self.sell_bp) / 10000
        )


def tariff(table: list[Fees], day: date) -> Fees:
    rows = [f for f in table if f.start <= day <= f.end]
    require(len(rows) == 1, "missing or overlapping fee periods")
    return rows[0]


@dataclass(frozen=True)
class Scenario:
    name: str
    penetration_bp: float = 0.0
    friction_bp: float = 0.0
    target_first: bool = False
    allow_target: bool = True
    multiple: int = 1
    risk_check: bool = False


SCENARIOS = (
    Scenario("reference"),
    Scenario("double", multiple=2),
    Scenario("target_first", target_first=True),
    Scenario("through_2bp", penetration_bp=2),
    Scenario("no_target", allow_target=False),
    Scenario("friction_5bp", friction_bp=5),
    Scenario("strict_risk", penetration_bp=2, friction_bp=5, risk_check=True),
    Scenario("combined", penetration_bp=2, friction_bp=5, multiple=2),
)


@dataclass(frozen=True)
class Plan:
    symbol: str
    qty: int
    spot: float
    stop: float
    target: float

    def __post_init__(self):
        require(
            bool(self.symbol.strip())
            and type(self.qty) is int
            and self.qty > 0
            and isfinite(self.spot)
            and self.spot > 0
            and 0 < self.stop < 1
            and 0 < self.target < 1,
            "bad plan",
        )


@dataclass(frozen=True)
class Bar:
    symbol: str
    prev: float
    o: float
    h: float
    l: float
    c: float
    vol: float


@dataclass(frozen=True)
class Event:
    status: str
    reason: str
    gross: float = 0.0
    fees: float = 0.0
    friction: float = 0.0
    notional: float = 0.0
    ambiguous: bool = False
    clearance: float | None = None

    @property
    def net(self):
        return self.gross - self.fees - self.friction

    def fields(self):
        return dict(**asdict(self), net=self.net)


def daily(
    plan: Plan | None, b: Bar | None, cash: float, fees: Fees, s: Scenario
) -> Event:
    """A counterfactual on a daily bar, never evidence of execution."""
    require(isfinite(cash) and cash >= 0, "invalid cash")
    require(
        all(isfinite(x) and x >= 0 for x in [s.penetration_bp, s.friction_bp]),
        "negative friction",
    )
    if plan is None:
        return Event("cash", "no_signal")
    require(b is not None and b.symbol == plan.symbol, "unresolved identity")
    require(
        all(isfinite(v) and v > 0 for v in [b.prev, b.o, b.h, b.l, b.c, b.vol])
        and b.l <= min(b.o, b.c) <= max(b.o, b.c) <= b.h,
        "invalid bar",
    )
    require(abs(b.prev - plan.spot) <= 0.011, "unresolved discontinuity")
    n = b.o * plan.qty
    rate = s.friction_bp / 10000
    reserve = fees.charge(n, n, s.multiple) + 2 * n * rate
    if n + reserve > min(15000.0, cash):
        return Event("unaffordable", "cash_limit")
    if s.risk_check:
        if n > 10000:
            return Event("rejected", "notional_limit")
        if n * plan.stop + reserve > 0.01 * min(cash, 15000):
            return Event("rejected", "risk_limit")
    limit = b.o * (1 + plan.target)
    low = b.l <= b.o * (1 - plan.stop)
    high = s.allow_target and b.h >= limit * (1 + s.penetration_bp / 10000)
    if low and not (high and s.target_first):
        ret, reason = -plan.stop, "stop"
    elif high:
        ret, reason = plan.target, "target"
    else:
        ret, reason = b.c / b.o - 1, "close"
    sell = n * (1 + ret)
    return Event(
        "filled",
        reason,
        n * ret,
        fees.charge(n, sell, s.multiple),
        (n + sell) * rate,
        n,
        low and high,
        b.h - limit,
    )


def pretrade(
    plan: Plan,
    expected: float,
    cash: float,
    fees: Fees,
    s: Scenario,
    margin_bp: float = 5.0,
) -> dict:
    """Incremental screen for a fixed signal. No use of realized prices."""
    require(
        isfinite(cash)
        and cash >= 0
        and isfinite(expected)
        and -plan.stop - 1e-14 <= expected <= plan.target + 1e-14
        and isfinite(margin_bp)
        and margin_bp >= 0
        and isfinite(s.friction_bp)
        and s.friction_bp >= 0,
        "invalid forecast",
    )
    n = plan.qty * plan.spot
    capital = min(15000.0, cash)
    reserve = fees.charge(n, n, s.multiple) + 2 * n * s.friction_bp / 10000
    cost = (
        fees.charge(n, n * (1 + expected), s.multiple)
        + n * (2 + expected) * s.friction_bp / 10000
    )
    surplus = n * (expected - margin_bp / 10000) - cost
    risk = n * plan.stop + reserve
    problems = [
        name
        for name, bad in [
            ("cash", n + reserve > capital),
            ("notional", n > 10000),
            ("risk", risk > 0.01 * capital),
            ("edge", surplus <= 0),
        ]
        if bad
    ]
    return {
        "accepted": not problems,
        "reasons": problems,
        "surplus": surplus,
        "risk": risk,
        "estimated_cost": cost,
    }
