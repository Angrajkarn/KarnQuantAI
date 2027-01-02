"""Replay the exact fixed v26 paper decisions without retraining or substitution."""

import hashlib
import json
from datetime import date
from pathlib import Path

import pandas as pd

from .engine import SCENARIOS, Bar, Fees, Plan, daily, pretrade, require, tariff

PIN = {
    "study26/ledger.csv": "76863ea1e7acac93b0cc3611c33fcf6ed9702d168d611883fabaf26820ab53db",
    "study26/scores.parquet": "090d6d049a9798cda8ee8c1b27347793b8c581883c20647f8ad90988518aef2f",
    "study26/results.json": "f1f17af0213f18363379cfaaf9200ab9c4b5a9c2060157f6e9203fad1ddd0fea",
    "local_panel16.parquet": "95b1cf253c1b21634395ecd4bd34b8c3fb0c544d787daf0a42b2bf770c76bdbb",
    "verified23/later.parquet": "2dde9f18e395170e50babe7bce44befaae56e5d826ee386fe74ac4c4353d8c61",
}
DEFAULT = [Fees(date(2025, 1, 1), date(2027, 1, 1))]


def sha(path: Path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inputs(root):
    for path, h in PIN.items():
        require(sha(root / path) == h, "missing or changed source " + path)
    old = pd.read_csv(root / "study26/ledger.csv", parse_dates=["day"])
    scores = pd.read_parquet(root / "study26/scores.parquet")
    baseline = json.loads((root / "study26/results.json").read_text())
    bars = pd.concat(
        [
            pd.read_parquet(
                root / p, columns=["symbol", "d", "prev", "o", "h", "l", "c", "vol"]
            )
            for p in ["local_panel16.parquet", "verified23/later.parquet"]
        ],
        ignore_index=True,
    )
    require(not bars.duplicated(["d", "symbol"]).any(), "duplicate bar")
    require(
        not old.duplicated(["model", "rule", "multiple", "day"]).any(),
        "duplicate event",
    )
    require(not scores.duplicated(["day", "symbol"]).any(), "duplicate forecast")
    dates = sorted(bars.d.unique())
    before = dict(zip(dates[1:], dates[:-1]))
    require(scores.day.map(before).eq(scores.signal).all(), "signal calendar mismatch")
    require(
        len(old) == 1232
        and old.groupby(["model", "rule", "multiple"]).size().eq(77).all(),
        "ledger size",
    )
    picks = old[old.symbol.notna()].merge(
        scores[["day", "signal", "symbol", "spot", "stop", "target"]],
        on=["day", "symbol"],
        how="left",
        suffixes=("", "_signal"),
        validate="many_to_one",
    )
    require(picks.signal.notna().all(), "unmatched forecast")
    for k in ["spot", "stop", "target"]:
        require(
            (picks[k] - picks[k + "_signal"]).abs().lt(1e-10).all(), "plan mismatch"
        )
    prior = bars[["d", "symbol", "c"]].rename(columns={"d": "signal"})
    joined = picks.merge(
        prior, on=["signal", "symbol"], how="left", validate="many_to_one"
    )
    require((joined.c - joined.spot).abs().lt(0.00001).all(), "signal close mismatch")
    selected = bars.merge(
        picks[["day", "symbol"]].drop_duplicates(),
        left_on=["d", "symbol"],
        right_on=["day", "symbol"],
        validate="one_to_one",
    )
    lookup = {
        (r.day, r.symbol): Bar(r.symbol, r.prev, r.o, r.h, r.l, r.c, r.vol)
        for r in selected.itertuples()
    }
    return old, baseline, lookup


def summary(g):
    f = g[g.status == "filled"]
    v = f.net
    peaks = g.cash.cummax().clip(lower=15000)
    return {
        "days": len(g),
        "trades": len(f),
        "wins": int((v > 0).sum()),
        "win_rate": float((v > 0).mean()) if len(f) else None,
        "gross": round(float(f.gross.sum()), 2),
        "fees": round(float(f.fees.sum()), 2),
        "friction": round(float(f.friction.sum()), 2),
        "net": round(float(v.sum()), 2),
        "expectancy": float(v.mean()) if len(v) else None,
        "profit_factor": float(v[v > 0].sum() / -v[v < 0].sum())
        if (v < 0).any()
        else None,
        "max_drawdown": float((1 - g.cash / peaks).max()),
        "exposure_days": len(f) / len(g),
        "mean_entry_inr": float(f.notional.mean()) if len(f) else None,
        "ambiguous": int(f.ambiguous.sum()),
        "reasons": g.reason.value_counts().to_dict(),
    }


def run(root: Path, dest: Path):
    old, baseline, lookup = inputs(root)
    records = []
    audit = []
    matched = 0
    for s in SCENARIOS:
        # v26 double-cost control had its own compounding and quantities.
        source = 2 if s.name == "double" else 1
        for (model, rule), group in old[old.multiple == source].groupby(
            ["model", "rule"]
        ):
            cash = 15000.0
            for r in group.sort_values("day").itertuples():
                plan = None
                if pd.notna(r.symbol):
                    require(float(r.qty).is_integer(), "fractional qty")
                    plan = Plan(r.symbol, int(r.qty), r.spot, r.stop, r.target)
                b = lookup.get((r.day, r.symbol))
                event = daily(plan, b, cash, tariff(DEFAULT, r.day.date()), s)
                if plan is not None:
                    screen = pretrade(
                        plan, r.gross_prediction, cash, tariff(DEFAULT, r.day.date()), s
                    )
                    audit.append(
                        dict(
                            scenario=s.name,
                            model=model,
                            rule=rule,
                            day=r.day.date().isoformat(),
                            symbol=r.symbol,
                            **screen,
                        )
                    )
                cash += event.net
                if s.name in ("reference", "double"):
                    require(
                        event.status == r.status
                        and abs(event.net - r.net) < 1e-6
                        and abs(cash - r.cash) < 1e-6,
                        "v26 mismatch " + str((model, rule, r.day, event, r.status)),
                    )
                    matched += 1
                records.append(
                    dict(
                        scenario=s.name,
                        model=model,
                        rule=rule,
                        day=r.day.date().isoformat(),
                        symbol=r.symbol,
                        qty=r.qty,
                        cash=cash,
                        **event.fields(),
                    )
                )
    require(matched == len(old), "missing control")
    ledger = pd.DataFrame(records)
    result = {
        "reconciled": matched,
        "coverage": "EQ symbol/date/previous close only",
        "upstream": {k: baseline[k]["metrics"] for k in sorted(old.model.unique())},
        "scenarios": {},
    }
    for (scenario, model, rule), g in ledger.groupby(["scenario", "model", "rule"]):
        result["scenarios"].setdefault(scenario, {}).setdefault(model, {})[rule] = (
            summary(g)
        )
    (dest / "pretrade.json").write_text(
        json.dumps(audit, sort_keys=True, allow_nan=False)
    )
    ledger.to_csv(dest / "events.csv", index=False, float_format="%.10f")
    (dest / "results.json").write_text(
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False)
    )
    return matched
