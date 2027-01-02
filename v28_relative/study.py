"""Fixed historical experiment. Never use retrospective outcomes as forward signals."""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score
from v27_execution.engine import require
from v27_execution.replay import PIN, sha

from .derivatives import marks
from .paper import select, settle, size
from .signals import PAIRS, WINDOW, analyze, holm, vetoes


def validate(cash):
    names = sum(PAIRS, ())
    x = cash[cash.symbol.isin(names)].sort_values(["d", "symbol"])
    calendar = cash[["d", "session"]].drop_duplicates().sort_values("d")
    require(
        calendar.d.is_unique
        and len(calendar) == 146
        and calendar.session.diff().dropna().eq(1).all(),
        "calendar",
    )
    require(
        len(x) == len(calendar) * len(names)
        and not x.duplicated(["symbol", "d"]).any(),
        "missing or duplicate",
    )
    require(
        np.isfinite(x[["o", "l", "h", "c", "prev", "vol"]]).all().all()
        and (
            (x.l > 0) & (x.vol > 0) & x.o.between(x.l, x.h) & x.c.between(x.l, x.h)
        ).all(),
        "invalid prices",
    )
    require(
        (x.prev - x.groupby("symbol").c.shift()).abs().dropna().le(0.011).all(),
        "previous close mismatch",
    )
    return x


def forecasts(cash):
    x = validate(cash)
    close = x.pivot(index="d", columns="symbol", values="c")
    events = []
    for i in range(WINDOW, len(close) - 1):
        obs = close.iloc[i - WINDOW : i + 1]
        results = [analyze(obs[list(pair)]) for pair in PAIRS]
        adjusted = holm([s["static"]["eg"] for s in results])
        day = []
        for pair, estimates, p in zip(PAIRS, results, adjusted, strict=True):
            for method, values in estimates.items():
                r = dict(
                    pair="/".join(pair),
                    method=method,
                    signal=close.index[i],
                    outcome=close.index[i + 1],
                    a=obs[pair[0]].iloc[-1],
                    b=obs[pair[1]].iloc[-1],
                    adjusted=p,
                    **values,
                )
                day.append(dict(**r, veto=",".join(vetoes(r))))
        events.append(day)
    return events, {(r.symbol, r.d): r for r in x.itertuples()}


def performance(g):
    f = g[g.status == "hypothetical"]
    n = f.net
    dd = 1 - g.cash / g.cash.cummax().clip(lower=15000)
    return {
        "days": len(g),
        "trades": len(f),
        "wins": int((n > 0).sum()),
        "win_rate": float((n > 0).mean()) if len(n) else None,
        "net": round(float(n.sum()), 2),
        "gross": round(float(f.gross.sum()), 2),
        "fees": round(float(f.fees.sum()), 2),
        "expectancy": float(n.mean()) if len(n) else None,
        "profit_factor": float(n[n > 0].sum() / -n[n < 0].sum())
        if (n < 0).any()
        else None,
        "drawdown": float(dd.max()),
        "status": g.status.value_counts().to_dict(),
    }


def simulate(events, lookup):
    rows = []
    for method, filtered, neutral in [
        ("static", False, False),
        ("kalman", False, False),
        ("static", True, False),
        ("kalman", True, False),
        ("static", False, True),
    ]:
        name = (
            "dollar_control"
            if neutral
            else method + ("_filtered" if filtered else "_raw")
        )
        for mult in (1, 2):
            cash = 15000.0
            for day in events:
                r = select(day, method, filtered)
                record = {
                    "track": name,
                    "multiple": mult,
                    "day": day[0]["outcome"],
                    "gross": 0.0,
                    "fees": 0.0,
                    "net": 0.0,
                    "status": "cash",
                }
                if r:
                    hedge = 1.0 if neutral else r["beta"]
                    qty = size(r["a"], r["b"], hedge, cash, mult)
                    bars = [lookup[s, r["outcome"]] for s in r["pair"].split("/")]
                    record.update(
                        pair=r["pair"],
                        hedge=hedge,
                        **settle(dict(**r, hedge=hedge), qty, bars, cash, mult),
                    )
                cash += record["net"]
                require(cash >= 0, "insolvent")
                rows.append(dict(**record, cash=cash))
    return pd.DataFrame(rows)


def diagnose(events, lookup):
    records = []
    for day in events:
        for r in day:
            a, b = [lookup[s, r["outcome"]] for s in r["pair"].split("/")]
            delta = np.log(a.c / r["a"]) - r["beta"] * np.log(b.c / r["b"])
            intra = np.log(a.c / a.o) - r["beta"] * np.log(b.c / b.o)
            records.append(dict(**r, actual=delta, intraday=intra))
    df = pd.DataFrame(records)
    metrics = {}
    for (pair, method), g in df.groupby(["pair", "method"]):
        actual = g.actual > 0
        pred = g.delta > 0
        metrics[pair + " " + method] = {
            "n": len(g),
            "directional": float((pred == actual).mean()),
            "balanced": float(balanced_accuracy_score(actual, pred)),
            "always_positive": float(actual.mean()),
            "intraday_directional": float((pred == (g.intraday > 0)).mean()),
            "coverage90": float(g.actual.between(g.low, g.high).mean()),
            "triggers": int((g.z.abs() >= 2).sum()),
            "eligible": int(((g.z.abs() >= 2) & g.veto.eq("")).sum()),
            "holm_pass": int((g.adjusted <= 0.05).sum()),
            "rank_one": int((g["rank"] == 1).sum()),
        }
    return df, metrics


def run(root, dest):
    p = root / "local_panel16.parquet"
    require(sha(p) == PIN[p.name], "cash revision")
    x = pd.read_parquet(p)
    events, lookup = forecasts(x)
    ledger = simulate(events, lookup)
    pairs, diagnostics = diagnose(events, lookup)
    fo = marks(root, x)
    require(
        not fo.duplicated(["symbol", "day"]).any() and fo.parity.notna().any(),
        "FO coverage",
    )
    result = {
        "start": str(ledger.day.min().date()),
        "end": str(ledger.day.max().date()),
        "days": len(events),
        "execution_qualified": 0,
        "cash_baseline_net": 0,
        "signals": diagnostics,
        "derivatives": {
            "dates": fo.day.nunique(),
            "futures": len(fo),
            "synthetic_pairs": int(fo.parity.count()),
            "median_abs_carry_residual": float(fo.carry_residual.abs().median()),
            "median_abs_parity_residual": float(fo.parity.abs().median()),
        },
        "tracks": {
            f"{k}_{n}x": performance(g)
            for (k, n), g in ledger.groupby(["track", "multiple"])
        },
    }
    for name, frame in [("ledger", ledger), ("signals", pairs), ("marks", fo)]:
        frame.to_csv(dest / (name + ".csv"), index=False, float_format="%.12g")
    (dest / "results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False, sort_keys=True)
    )
