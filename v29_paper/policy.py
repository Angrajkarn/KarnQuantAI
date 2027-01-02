"""Offline paper policy. Only completed closes enter planning."""

from math import ceil, floor, isfinite

from v27_execution.engine import require
from v28_relative.paper import select, size
from v28_relative.signals import vetoes


def robust(a: float, b: float, beta: float, cash: float, m: int):
    require(
        all(isfinite(x) for x in (a, b, beta, cash))
        and min(a, b) >= 0.01
        and m in (1, 2)
        and cash >= 0,
        "inputs",
    )
    if beta <= 0:
        return None
    cap = (min(cash, 15000) - 40 * m) / (1 + 0.002 * m) / 1.01
    best = None
    for q in range(1, floor(cap / a) + 1):
        target = q * a * beta
        low = max(1, ceil(0.95 * target * 1.01 / (0.99 * b)))
        u = floor(min(cap - q * a, 1.05 * target * 0.99 / 1.01) / b)
        if u < low:
            continue
        candidate = (q * a + u * b, -abs(u * b / target - 1), q, u)
        if best is None or candidate > best:
            best = candidate
    return best[2:] if best else None


def plan(day: list, mode: str, cash: float, m: int) -> dict:
    require(mode in ("baseline", "robust", "cost", "primary"), "policy")
    r = select(day, "kalman", False)
    if r is None:
        return {"status": "cash"}
    if mode == "primary" and vetoes(r):
        return {"status": "statistical_veto", "pair": r["pair"]}
    qty = (size if mode == "baseline" else robust)(r["a"], r["b"], r["beta"], cash, m)
    if not qty:
        return {"status": "sizing", "pair": r["pair"]}
    q, u = qty
    n = q * r["a"] + u * r["b"]
    edge = (-1 if r["z"] > 0 else 1) * q * r["a"] * r["delta"]
    hurdle = m * (40 + 0.002 * n) + 0.001 * n
    require(isfinite(edge), "forecast")
    d = {"pair": r["pair"], "edge": edge, "hurdle": hurdle}
    if mode in ("cost", "primary") and edge <= hurdle:
        return dict(**d, status="cost_veto")
    return dict(**d, status="planned", qty=qty)
