"""Two funded hypothetical legs. No borrow or short eligibility inferred."""

from math import isfinite

from v27_execution.engine import Fees, require

from .signals import vetoes


def select(records, method, filtered):
    candidates = [
        r
        for r in records
        if r["method"] == method
        and abs(r["z"]) >= 2
        and (not filtered or not vetoes(r))
    ]
    return max(candidates, key=lambda r: abs(r["z"]), default=None)


def size(a, b, beta, cash, multiple):
    require(
        all(isfinite(x) for x in [a, b, beta, cash])
        and min(a, b) >= 0.01
        and multiple in (1, 2),
        "inputs",
    )
    if beta <= 0:
        return None
    cap = (min(cash, 15000) - 40 * multiple) / (1 + 0.002 * multiple)
    best = None
    for q in range(1, int(cap / a) + 1):
        target = q * a * beta
        lo = max(1, int(0.95 * target / b))
        u = int(min(cap - q * a, 1.05 * target) / b)
        if u >= lo:
            gross = q * a + u * b
            if (
                gross <= cap
                and abs(u * b - target) <= 0.05 * target
                and (best is None or gross > best[0])
            ):
                best = (gross, q, u)
    return best[1:] if best else None


def settle(r, qty, bars, cash, multiple):
    if qty is None:
        return {"status": "sizing", "net": 0.0}
    q, u = qty
    require(
        all(type(n) is int and n > 0 for n in qty)
        and multiple in (1, 2)
        and isfinite(cash)
        and cash >= 0
        and isfinite(r["hedge"])
        and r["hedge"] > 0,
        "invalid sizing",
    )
    a, b = bars
    require(
        a.d == b.d == r["outcome"]
        and (a.symbol, b.symbol) == tuple(r["pair"].split("/")),
        "leg identity",
    )
    require(
        abs(a.prev - r["a"]) <= 0.011 and abs(b.prev - r["b"]) <= 0.011, "discontinuity"
    )
    require(all(isfinite(v) and v > 0 for v in [a.o, a.c, b.o, b.c]), "bad prices")
    n = q * a.o + u * b.o
    if n + multiple * (40 + 0.002 * n) > min(cash, 15000):
        return {"status": "opening_cash", "net": 0.0}
    beta = r["hedge"]
    mismatch = abs(u * b.o - beta * q * a.o) / (beta * q * a.o)
    if mismatch > 0.05:
        return {"status": "opening_mismatch", "net": 0.0}
    sign = 1 if r["z"] < 0 else -1
    gross = sign * (q * (a.c - a.o) - u * (b.c - b.o))
    tariff = Fees(a.d.date(), a.d.date())
    buy, sell = (a, b) if sign == 1 else (b, a)
    l, s = (q, u) if sign == 1 else (u, q)
    fee = tariff.charge(l * buy.o, l * buy.c, multiple) + tariff.charge(
        s * sell.c, s * sell.o, multiple
    )
    return {
        "status": "hypothetical",
        "signed_a": sign * q,
        "signed_b": -sign * u,
        "entry_gross": n,
        "mismatch": mismatch,
        "gross": gross,
        "fees": fee,
        "net": gross - fee,
    }
