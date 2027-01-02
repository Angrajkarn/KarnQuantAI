"""Training-only diagnostics and one-step forecasts, in natural log units."""

import numpy as np
from scipy.stats import f, t
from statsmodels.tsa.stattools import coint
from statsmodels.tsa.vector_ar.vecm import coint_johansen
from v27_execution.engine import require

PAIRS = (("HDFCBANK", "ICICIBANK"), ("TCS", "INFY"))
WINDOW = 80


def kalman(x, y):
    # Fit the initial state to the prefix and filter in observation order.
    design = np.column_stack((np.ones(len(x)), x - x[0]))
    h = design[:30]
    state = np.linalg.lstsq(h, y[:30], rcond=None)[0]
    noise = max(1e-10, np.var(y[:30] - h @ state))
    p = noise * np.linalg.pinv(h.T @ h)
    for row, obs in zip(design[30:], y[30:], strict=True):
        p = p + np.diag([1e-6, 1e-4])
        k = p @ row / (row @ p @ row + noise)
        state += k * (obs - row @ state)
        a = np.eye(2) - np.outer(k, row)
        p = a @ p @ a.T + noise * np.outer(k, k)
    return float(state[1])


def break_p(x, y):
    def rss(a, b):
        d = np.column_stack([np.ones(len(a)), a])
        return np.square(b - d @ np.linalg.lstsq(d, b, rcond=None)[0]).sum()

    j = len(x) // 2
    parts = rss(x[:j], y[:j]) + rss(x[j:], y[j:])
    require(parts > 1e-14, "degenerate regression")
    return float(
        f.sf(max(0.0, rss(x, y) - parts) / 2 / (parts / (len(x) - 4)), 2, len(x) - 4)
    )


def holm(p):
    p = np.asarray(p, float)
    require(np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all(), "invalid p-values")
    ix = np.argsort(p)
    out = np.empty_like(p)
    out[ix] = np.minimum(1, np.maximum.accumulate(p[ix] * np.arange(len(p), 0, -1)))
    return out


def posterior(spread, current):
    """Normal-inverse-gamma Bayesian AR(1) on training-standardized spread."""
    mean, sd = spread.mean(), spread.std(ddof=1)
    require(sd > 1e-9, "constant spread")
    s = (spread - mean) / sd
    z = (current - mean) / sd
    d = np.column_stack((np.ones(len(s) - 1), s[:-1]))
    y = s[1:]
    cov = np.linalg.inv(np.eye(2) + d.T @ d)
    coef = cov @ d.T @ y
    shape = 2 + len(y) / 2
    scale = 0.1 + 0.5 * ((y - d @ coef) @ (y - d @ coef) + coef @ coef)
    v = np.array([1.0, z])
    delta = float((v @ coef - z) * sd)
    sigma = float(sd * np.sqrt(scale / shape * (1 + v @ cov @ v)))
    width = float(t.ppf(0.95, 2 * shape) * sigma)
    phi = float(np.linalg.lstsq(d, y, rcond=None)[0][1])
    return {
        "z": float(z),
        "phi": phi,
        "half_life": float(-np.log(2) / np.log(phi)) if 0 < phi < 1 else None,
        "delta": delta,
        "low": delta - width,
        "high": delta + width,
        "prob_up": float(t.cdf(delta / sigma, 2 * shape)),
    }


def analyze(prices):
    """Exactly 80 past closes and one signal close. No future inputs."""
    a = np.asarray(prices, float)
    require(
        a.shape == (WINDOW + 1, 2) and np.isfinite(a).all() and (a > 0).all(), "window"
    )
    logs = np.log(a)
    y, x = logs[:-1].T
    require(min(x.std(), y.std()) > 1e-8, "constant price")
    p = float(coint(y, x, trend="c", maxlag=1, autolag=None)[1])
    joh = coint_johansen(logs[:-1], det_order=0, k_ar_diff=1)
    require(np.isfinite(joh.lr1).all(), "invalid trace")
    rank = 0
    for value, critical in zip(joh.lr1, joh.cvt[:, 1], strict=True):
        if value <= critical:
            break
        rank += 1
    stats = {"eg": p, "rank": rank, "break_p": break_p(x, y)}
    betas = {"static": float(np.polyfit(x, y, 1)[0]), "kalman": kalman(x, y)}
    return {
        k: dict(**stats, beta=b, **posterior(y - b * x, logs[-1, 0] - b * logs[-1, 1]))
        for k, b in betas.items()
    }


def vetoes(r):
    failures = []
    if r["adjusted"] > 0.05:
        failures.append("engle_granger")
    if r["rank"] != 1:
        failures.append("johansen")
    if r["break_p"] < 0.05:
        failures.append("break")
    if r["half_life"] is None or r["half_life"] > 20:
        failures.append("persistence")
    if r["delta"] * r["z"] >= 0:
        failures.append("forecast")
    return failures
