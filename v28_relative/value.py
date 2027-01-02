"""All valuations assume common currency, synchronized data and European parity."""

from dataclasses import dataclass
from datetime import datetime
from math import exp, isfinite

from v27_execution.engine import require


@dataclass(frozen=True)
class Quote:
    symbol: str
    kind: str
    bid: float
    ask: float
    observed: datetime
    known: datetime
    expiry: datetime | None = None
    strike: float | None = None
    lot: int = 1


def check(q, now, kind, age):
    require(
        isfinite(age)
        and age >= 0
        and now.utcoffset() is not None
        and q.observed.utcoffset() is not None
        and q.known.utcoffset() is not None
        and q.observed <= q.known <= now
        and 0 <= (now - q.observed).total_seconds() <= age,
        "stale or future",
    )
    require(
        q.kind == kind
        and q.symbol.strip()
        and type(q.lot) is int
        and q.lot > 0
        and 0 < q.bid <= q.ask
        and isfinite(q.ask),
        "bad quote",
    )
    if kind in ("future", "call", "put"):
        require(
            q.expiry is not None
            and q.expiry.utcoffset() is not None
            and q.expiry > now,
            "expiry",
        )
    else:
        require(q.expiry is None, "unexpected expiry")
    if kind in ("call", "put"):
        require(q.strike is not None and isfinite(q.strike) and q.strike > 0, "strike")
    else:
        require(q.strike is None, "unexpected strike")


def bounds(low, high, cost):
    require(
        all(isfinite(x) for x in [low, high, cost]) and low <= high and cost >= 0,
        "bounds",
    )
    return {"low": low, "high": high, "discrepancy": max(0.0, low - cost, -high - cost)}


def carry(spot, future, now, rate, dividend, cost=0.0, age=2.0):
    check(spot, now, "spot", age)
    check(future, now, "future", age)
    require(
        spot.symbol == future.symbol and isfinite(rate) and isfinite(dividend),
        "underlying or carry",
    )
    years = (future.expiry - now).total_seconds() / 31536000
    growth = exp((rate - dividend) * years)
    return bounds(future.bid - spot.ask * growth, future.ask - spot.bid * growth, cost)


def parity(call, put, future, now, rate, cost=0.0, age=2.0):
    for q, k in [(call, "call"), (put, "put"), (future, "future")]:
        check(q, now, k, age)
    require(
        call.symbol == put.symbol == future.symbol
        and call.strike == put.strike
        and call.expiry == put.expiry == future.expiry
        and call.lot == put.lot == future.lot
        and isfinite(rate),
        "contract mismatch",
    )
    discount = exp(-rate * (call.expiry - now).total_seconds() / 31536000)
    return bounds(
        call.bid - put.ask - discount * (future.ask - call.strike),
        call.ask - put.bid - discount * (future.bid - call.strike),
        cost,
    )


def basket(
    etf, holdings, quotes, units, cash, liabilities, known, now, cost=0.0, age=2.0
):
    check(etf, now, "etf", age)
    require(
        now.utcoffset() is not None
        and known.utcoffset() is not None
        and known <= now
        and known.astimezone(now.tzinfo).date() == now.date(),
        "basket vintage",
    )
    require(
        bool(holdings)
        and set(holdings) == set(quotes)
        and etf.symbol not in holdings
        and all(isfinite(v) and v > 0 for v in [units, *holdings.values()])
        and isfinite(cash)
        and isfinite(liabilities)
        and liabilities >= 0,
        "incomplete basket",
    )
    low = high = cash - liabilities
    for key, n in holdings.items():
        q = quotes[key]
        check(q, now, "spot", age)
        require(q.symbol == key, "basket mismatch")
        low += n * q.bid
        high += n * q.ask
    require(low > 0, "invalid basket value")
    return dict(
        nav_bid=low / units,
        nav_ask=high / units,
        **bounds(etf.bid - high / units, etf.ask - low / units, cost),
    )
