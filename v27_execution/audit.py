"""Independent output checks. Compare with a trusted manifest from a separate channel."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .__main__ import verify
from .engine import require


def audit(root: Path):
    verify(root)
    a = pd.read_csv(root / "events.csv")
    b = json.loads((root / "results.json").read_text())["scenarios"]
    keys = ["scenario", "model", "rule"]
    require(len(a) == 4928 and not a.duplicated(keys + ["day"]).any(), "coverage")
    np.testing.assert_allclose(a.gross - a.fees - a.friction, a.net, rtol=0, atol=1e-7)
    for (s, m, r), g in a.groupby(keys):
        report = b[s][m][r]
        require(len(g) == 77 and g.day.is_monotonic_increasing, "timeline")
        require((g.status == "filled").sum() == report["trades"], "fills")
        require(abs(g.net.sum() - report["net"]) <= 0.0050001, "net")
        np.testing.assert_allclose(15000 + g.net.cumsum(), g.cash, rtol=0, atol=1e-6)
        require((g.cash >= 0).all(), "negative balance")
    plans = pd.read_json(root / "pretrade.json")
    require(
        len(plans) == a.symbol.notna().sum()
        and not plans.duplicated(keys + ["day"]).any(),
        "screen",
    )
    require(plans.accepted.eq(plans.reasons.map(len).eq(0)).all(), "screen reasons")
    print(
        json.dumps({"scenario_events": len(a), "screens": len(plans), "verified": True})
    )


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
