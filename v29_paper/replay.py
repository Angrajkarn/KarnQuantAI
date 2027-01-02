import json
from pathlib import Path

import numpy as np
import pandas as pd
from v27_execution.engine import require
from v27_execution.replay import PIN, sha
from v28_relative.paper import settle
from v28_relative.study import diagnose, forecasts, performance

from .policy import plan

PINS = json.loads(Path(__file__).with_name("inputs.json").read_text())


def liquidity(root):
    out = {}
    for name, h in PINS.items():
        if not name.endswith(".parquet"):
            continue
        p = root / name
        require(sha(p) == h, "depth revision")
        x = pd.read_parquet(p)
        require(
            not x.duplicated(["token", "known_utc"]).any()
            and x.known_utc.dt.strftime("%Y-%m-%d").eq(p.stem).all()
            and np.isfinite(x[["spread_bp", "imbalance5"]]).all().all()
            and x.spread_bp.gt(0).all()
            and x.imbalance5.abs().le(1).all(),
            "depth",
        )
        out[p.stem] = {
            "messages": int(x.messages.sum()),
            "token_minutes": len(x),
            "median_bp": float(x.spread_bp.median()),
            "p90_bp": float(x.spread_bp.quantile(0.9)),
            "median_abs_imbalance": float(x.imbalance5.abs().median()),
        }
    return out


def run(root: Path, dest: Path):
    p = root / "local_panel16.parquet"
    require(sha(p) == PIN[p.name], "revision")
    events, lookup = forecasts(pd.read_parquet(p))
    _, metrics = diagnose(events, lookup)
    rows = []
    for mode in ["baseline", "robust", "cost", "primary"]:
        for m in (1, 2):
            cash = 15000.0
            for day in events:
                d = plan(day, mode, cash, m)
                row = dict(
                    mode=mode,
                    m=m,
                    day=day[0]["outcome"],
                    gross=0.0,
                    fees=0.0,
                    net=0.0,
                    **d,
                )
                if d["status"] == "planned":
                    r = next(
                        x
                        for x in day
                        if x["pair"] == d["pair"] and x["method"] == "kalman"
                    )
                    bars = [lookup[s, r["outcome"]] for s in r["pair"].split("/")]
                    row.update(
                        settle(dict(**r, hedge=r["beta"]), d["qty"], bars, cash, m)
                    )
                cash += row["net"]
                require(
                    cash >= 0 and abs(row["gross"] - row["fees"] - row["net"]) < 1e-7,
                    "account",
                )
                rows.append(dict(**row, cash=cash))
    x = pd.DataFrame(rows)
    require(len(x) == 520 and not x.duplicated(["mode", "m", "day"]).any(), "coverage")
    data = {
        "cash_baseline_net": 0,
        "qualified": 0,
        "depth": liquidity(root),
        "start": str(x.day.min().date()),
        "end": str(x.day.max().date()),
        "directions": {k: v for k, v in metrics.items() if "kalman" in k},
        "tracks": {
            f"{k}_{m}x": performance(g) for (k, m), g in x.groupby(["mode", "m"])
        },
    }
    dest.mkdir()
    x.to_csv(dest / "ledger.csv", index=False, float_format="%.12g")
    (dest / "results.json").write_text(
        json.dumps(data, sort_keys=True, allow_nan=False, indent=2)
    )
