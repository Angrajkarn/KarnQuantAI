"""One prospective session. Publish commitment externally before settlement."""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from v27_execution.engine import require
from v27_execution.replay import sha
from v28_relative.paper import settle
from v28_relative.signals import PAIRS, analyze, holm, vetoes

from .policy import plan
from .replay import PINS

IST = ZoneInfo("Asia/Kolkata")
TARGET = pd.Timestamp("2027-01-04")
NAMES = sum(PAIRS, ())


def read_day(p: Path, d: pd.Timestamp):
    x = pd.read_csv(p, skipinitialspace=True)
    x = x[x.SERIES.eq("EQ") & x.SYMBOL.isin(NAMES)].copy()
    require(
        len(x) == 4
        and x.SYMBOL.nunique() == 4
        and pd.to_datetime(x.DATE1, format="%d-%b-%Y").eq(d).all(),
        "identity or date",
    )
    x = x.rename(
        columns={
            "SYMBOL": "symbol",
            "PREV_CLOSE": "prev",
            "CLOSE_PRICE": "c",
            "OPEN_PRICE": "o",
            "HIGH_PRICE": "h",
            "LOW_PRICE": "l",
            "TTL_TRD_QNTY": "vol",
        }
    )
    v = x[["o", "c", "l", "h", "prev", "vol"]].astype(float)
    require(
        np.isfinite(v).all().all()
        and v.gt(0).all().all()
        and v.o.between(v.l, v.h).all()
        and v.c.between(v.l, v.h).all(),
        "prices",
    )
    return v.assign(symbol=x.symbol, d=d)


def history(root):
    rows = []
    for name, h in PINS.items():
        if not name.endswith(".csv"):
            continue
        p = root / name
        require(sha(p) == h, "cash revision")
        rows.append(read_day(p, pd.to_datetime(p.stem.split("_")[-1], format="%d%m%Y")))
    x = pd.concat(rows).sort_values("d")
    require(
        (x.prev - x.groupby("symbol").c.shift()).abs().dropna().le(0.011).all(), "gap"
    )
    close = x.pivot(index="d", columns="symbol", values="c")
    require(
        len(close) == 84
        and close.index.max() == pd.Timestamp("2027-01-01")
        and close.notna().all().all(),
        "coverage",
    )
    return close.tail(81)


def source_id():
    import v27_execution
    import v28_relative

    return {
        p.parent.name + "/" + p.name: sha(p)
        for mod in (__file__, v28_relative.__file__, v27_execution.__file__)
        for p in Path(mod).parent.glob("*.py")
        if not p.name.startswith("test")
    }


def write(path, data):
    payload = json.dumps(data, indent=2, sort_keys=True, allow_nan=False)
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(payload)


def freeze(root: Path, dest: Path):
    close = history(root)
    stats = [analyze(close[list(pair)])["kalman"] for pair in PAIRS]
    adj = holm([s["eg"] for s in stats])
    day = []
    for (a, b), s, p in zip(PAIRS, stats, adj, strict=True):
        r = dict(
            **s,
            adjusted=p,
            a=close[a].iloc[-1],
            b=close[b].iloc[-1],
            pair=a + "/" + b,
            method="kalman",
        )
        day.append(dict(**r, veto=vetoes(r)))
    now = datetime.now(IST)
    require(
        "2027-01-01T16:00" <= now.isoformat() < "2027-01-04T09:00",
        "outside freeze window",
    )
    write(
        dest,
        {
            "created": now.isoformat(),
            "signal": "2027-01-01",
            "target": "2027-01-04",
            "code": source_id(),
            "pins": sha(Path(__file__).with_name("inputs.json")),
            "signals": day,
            "plans": {
                k: plan(day, k, 15000, 1)
                for k in ("primary", "cost", "robust", "baseline")
            },
        },
    )


def score(record, x):
    require(record["target"] == "2027-01-04" and x.d.eq(TARGET).all(), "wrong session")
    bars = {r.symbol: r for r in x.itertuples()}
    out = {}
    for r in record["signals"]:
        a, b = [bars[s] for s in r["pair"].split("/")]
        require(abs(a.prev - r["a"]) <= 0.011 and abs(b.prev - r["b"]) <= 0.011, "gap")
        move = np.log(a.c / r["a"]) - r["beta"] * np.log(b.c / r["b"])
        out[r["pair"]] = {"move": move, "correct": bool((r["delta"] > 0) == (move > 0))}
    for mode, d in record["plans"].items():
        if d["status"] != "planned":
            out[mode] = {"status": d["status"], "net": 0}
            continue
        r = next(s for s in record["signals"] if s["pair"] == d["pair"])
        legs = [bars[s] for s in r["pair"].split("/")]
        out[mode] = settle(
            dict(**r, hedge=r["beta"], outcome=TARGET), d["qty"], legs, 15000, 1
        )
    return out


def resolve(path: Path, report: Path, dest: Path):
    require(
        sha(path) == Path(__file__).with_name("commitment.sha256").read_text().strip(),
        "commitment",
    )
    record = json.loads(path.read_text())
    require(
        record["code"] == source_id()
        and datetime.now(IST).isoformat() >= "2027-01-04T16:00",
        "code changed or too early",
    )
    h = sha(report)
    out = score(record, read_day(report, TARGET))
    require(h == sha(report), "report changed")
    write(
        dest,
        {
            "commitment": sha(path),
            "report": h,
            "paper_only": True,
            "qualified": 0,
            "results": out,
        },
    )
