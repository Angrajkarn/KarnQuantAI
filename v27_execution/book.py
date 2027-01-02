"""One-shot marketable IOC on one supplied, dated snapshot. No side effects."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from zoneinfo import ZoneInfo

from .engine import Fees, require

IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class Instrument:
    day: date
    isin: str
    symbol: str
    token: int
    lot: int
    tick: D
    lower: D
    upper: D
    tradable: bool
    opened: datetime
    closed: datetime
    series: str = "EQ"


@dataclass(frozen=True)
class Book:
    token: int
    exchange: datetime
    received: datetime
    bids: tuple[tuple[D, int], ...]
    asks: tuple[tuple[D, int], ...]


def sweep(
    i: Instrument,
    book: Book,
    *,
    isin: str,
    symbol: str,
    side: str,
    qty: int,
    decision: datetime,
    latency_ms: int,
    max_age_ms: int,
    limit: D,
    cash: D,
    inventory: int,
    fees: Fees,
) -> dict:
    require(
        i.tradable is True
        and i.series == "EQ"
        and len(isin) == 12
        and isin.startswith("IN")
        and (isin, symbol, book.token) == (i.isin, i.symbol, i.token)
        and bool(symbol.strip())
        and type(i.token) is int
        and i.token > 0,
        "instrument",
    )
    require(
        all(type(x) is int for x in (qty, i.lot, inventory, latency_ms, max_age_ms))
        and qty > 0
        and i.lot > 0
        and qty % i.lot == 0
        and min(latency_ms, max_age_ms, inventory) >= 0,
        "size or timing",
    )
    require(
        side in ("buy", "sell") and (side == "buy" or inventory >= qty),
        "short sale or invalid side",
    )
    require(
        all(
            isinstance(x, D) and x.is_finite()
            for x in (i.tick, i.lower, i.upper, limit, cash)
        )
        and i.tick > 0
        and 0 < i.lower < i.upper
        and cash >= 0,
        "price specification",
    )
    require(
        all(
            t.utcoffset() is not None and t.astimezone(IST).date() == i.day
            for t in [decision, i.opened, i.closed, book.exchange, book.received]
        ),
        "session date",
    )
    arrival = decision + timedelta(milliseconds=latency_ms)
    require(
        i.opened <= decision <= arrival <= i.closed
        and i.opened <= book.exchange <= book.received <= arrival
        and arrival - book.exchange <= timedelta(milliseconds=max_age_ms),
        "stale or future quote",
    )
    require(fees.start <= i.day <= fees.end, "fee vintage")
    fees.charge(0, 0, 1)

    def valid(p):
        return (
            isinstance(p, D)
            and p.is_finite()
            and i.lower <= p <= i.upper
            and p % i.tick == 0
        )

    require(valid(limit) and book.bids and book.asks, "limit or empty book")
    for levels, sign in [(book.bids, -1), (book.asks, 1)]:
        for j, (p, v) in enumerate(levels):
            require(
                valid(p)
                and type(v) is int
                and v > 0
                and v % i.lot == 0
                and (not j or sign * (p - levels[j - 1][0]) > 0),
                "invalid ladder",
            )
    bid, ask = book.bids[0][0], book.asks[0][0]
    require(bid < ask, "crossed book")
    buy = side == "buy"
    left = qty
    paid = D(0)
    fills = []
    # Reserve the fixed round-trip charge and both variable legs at the buy price.
    budget = min(cash, D(15000)) - D(str(fees.fixed))
    factor = 1 + (D(str(fees.buy_bp)) + D(str(fees.sell_bp))) / 10000
    for price, vol in book.asks if buy else book.bids:
        if (buy and price > limit) or (not buy and price < limit) or not left:
            break
        take = min(left, vol)
        if buy:
            take = min(take, max(0, int((budget - paid * factor) // (factor * price))))
        take -= take % i.lot
        if not take:
            break
        fills.append((str(price), take))
        paid += price * take
        left -= take
    size = qty - left
    vwap = paid / size if size else None
    impact = ((vwap - ask) if buy else (bid - vwap)) if size else None
    return {
        "status": "unfilled" if not size else "partial" if left else "filled",
        "fills": fills,
        "filled": size,
        "cancelled": left,
        "spread": str(ask - bid),
        "vwap": str(vwap) if size else None,
        "walk_per_share": str(impact) if size else None,
    }
