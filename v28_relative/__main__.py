"""Exclusive publication and reconciliation for offline runs."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from v27_execution.engine import require
from v27_execution.replay import PIN, sha

from .derivatives import MANIFEST
from .study import run

FILES = ("ledger.csv", "signals.csv", "marks.csv", "results.json")
SOURCES = {
    "local_panel16.parquet": PIN["local_panel16.parquet"],
    "verified23/manifest.csv": MANIFEST,
}


def verify(path: Path):
    m = json.loads((path / "manifest.json").read_text())
    require(
        m["version"] == 28 and m["inputs"] == SOURCES and set(m["files"]) == set(FILES),
        "manifest",
    )
    for name in FILES:
        p = path / name
        require(not p.is_symlink() and sha(p) == m["files"][name], "changed " + name)
    r = json.loads((path / "results.json").read_text())
    signals = pd.read_csv(path / "signals.csv")
    ledger = pd.read_csv(path / "ledger.csv")
    marks = pd.read_csv(path / "marks.csv")
    require(
        len(signals) == 260
        and signals.signal.lt(signals.outcome).all()
        and not signals.duplicated(["pair", "signal", "method"]).any(),
        "signals",
    )
    require(
        len(marks) == r["derivatives"]["futures"]
        and not marks.duplicated(["day", "symbol"]).any()
        and marks.expiry.gt(marks.day).all(),
        "marks",
    )
    require(len(ledger) == 650 and len(r["tracks"]) == 10, "coverage")
    for (k, n), g in ledger.groupby(["track", "multiple"]):
        summary = r["tracks"][f"{k}_{n}x"]
        require(
            len(g) == 65 and g.day.is_unique and g.day.is_monotonic_increasing,
            "calendar",
        )
        require(
            np.allclose(g.net, g.gross - g.fees, rtol=0, atol=1e-7)
            and np.allclose(g.cash, 15000 + g.net.cumsum(), rtol=0, atol=1e-6),
            "accounting",
        )
        f = g[g.status == "hypothetical"]
        require(
            len(f) == summary["trades"]
            and abs(g.net.sum() - summary["net"]) <= 0.005001,
            "totals",
        )
        require(
            (f.signed_a * f.signed_b < 0).all() and (f.mismatch <= 0.05000001).all(),
            "hedge",
        )
        require(
            (
                f.entry_gross * (1 + 0.002 * n) + 40 * n
                <= np.minimum(15000, f.cash - f.net) + 1e-6
            ).all(),
            "capital",
        )
    return {
        "ok": True,
        "days": r["days"],
        "rows": len(ledger),
        "execution_qualified": 0,
    }


def publish(root: Path, out: Path):
    lock = out.with_name(out.name + ".lock")
    lock.mkdir()
    try:
        require(not out.exists() and not out.is_symlink(), "existing output")
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage = Path(tmp) / "stage"
            stage.mkdir()
            run(root, stage)
            m = {
                "version": 28,
                "inputs": SOURCES,
                "files": {name: sha(stage / name) for name in FILES},
            }
            (stage / "manifest.json").write_text(
                json.dumps(m, indent=2, sort_keys=True)
            )
            result = verify(stage)
            stage.rename(out)
            return result
    finally:
        lock.rmdir()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["run", "verify"])
    p.add_argument("output", type=Path)
    p.add_argument("--root", type=Path, default=Path("."))
    a = p.parse_args()
    try:
        print(
            json.dumps(
                publish(a.root, a.output) if a.action == "run" else verify(a.output)
            )
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        ArithmeticError,
        RuntimeError,
        AssertionError,
    ) as e:
        print(
            json.dumps({"ok": False, "error": type(e).__name__, "reason": str(e)}),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
