"""Offline walk-forward comparison. Run from repository root with python -m v18_rank.run PANEL."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMRanker
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, brier_score_loss

from v17_net_value.study import FEATURES, PARAMS, Regressor, candidates, label, settle

PANEL_SHA = "95b1cf253c1b21634395ecd4bd34b8c3fb0c544d787daf0a42b2bf770c76bdbb"
COLS = FEATURES + [f"relative_{k}" for k in FEATURES]


def features(panel):
    x = candidates(panel)
    for k in FEATURES:
        x["relative_" + k] = x.groupby("day")[k].rank(pct=True)
    if not np.isfinite(x[COLS].values).all():
        raise ValueError("nonfinite predictors")
    return x.sort_values(["day", "symbol"]).reset_index(drop=True)


def relevance(tr):
    # Bottom to top quintile within each session, with equal outcomes tied.
    if not tr.day.is_monotonic_increasing:
        raise ValueError("noncontiguous date groups")
    pct = tr.groupby("day").net.rank(pct=True)
    return (np.ceil(5 * pct) - 1).astype(int), tr.groupby("day").size().to_list()


def split(x, month):
    start = pd.Timestamp(2025, month, 1)
    boundary = start - pd.DateOffset(months=1)
    end = start + pd.DateOffset(months=1)
    return x[x.day < boundary], x[(x.day >= boundary) & (x.day < start)], x[(x.day >= start) & (x.day < end)].copy()


def fold(x, panel, month):
    train, calibration, test = split(x, month)
    tr = label(train, panel).query("valid")
    cal = label(calibration, panel).query("valid")
    if not tr.day.max() < cal.day.min() <= cal.day.max() < test.day.min():
        raise ValueError("overlapping dates")
    y, groups = relevance(tr)
    ranker = LGBMRanker(objective="lambdarank", n_estimators=50, num_leaves=9,
                        min_child_samples=150, learning_rate=.05, random_state=18,
                        n_jobs=2, deterministic=True, force_col_wise=True, verbosity=-1,
                        lambdarank_truncation_level=5)
    ranker.fit(tr[COLS], y, group=groups)
    test["rank_score"] = ranker.predict(test[COLS])

    def forest(target):
        return ExtraTreesClassifier(n_estimators=96, min_samples_leaf=100, max_features=.6,
                                    random_state=18, n_jobs=1).fit(tr[COLS], target)
    test["up"] = forest(tr.gross > 0).predict(test[COLS])
    win = forest(tr.net > 0)

    def logits(frame):
        p = np.clip(win.predict_proba(frame[COLS])[:, 1], 1e-6, 1-1e-6)
        return np.log(p / (1-p)).reshape(-1, 1)

    sigmoid = LogisticRegression().fit(logits(cal), cal.net > 0)
    test["prob"] = sigmoid.predict_proba(logits(test))[:, 1]
    test["constant"] = (tr.net > 0).mean()
    for name, kw in [("value", {}), ("q10", dict(loss="quantile", quantile=.1))]:
        test[name] = Regressor(**PARAMS, **kw).fit(tr[COLS], tr.net).predict(test[COLS])
    return test, dict(month=month, train=len(tr), calibration=len(cal), candidates=len(test),
                      dates=test.day.nunique(), max_probability=float(test.prob.max()))


def choose(test, score, screen=False):
    if screen:
        test = test[(test.prob >= .80) & (test.value > 0) & (test.q10 >= -150)]
    return test.sort_values(["day", score, "symbol"], ascending=[True, False, True]).drop_duplicates("day")


def run(panel):
    x = features(panel)
    folds, counts = zip(*(fold(x, panel, m) for m in (5, 6, 7)))
    test = pd.concat(folds)
    rules = {k: choose(test, k) for k in ("turnover", "prob", "value", "rank_score")}
    rules["screen"] = choose(test, "rank_score", True)
    matched = label(test, panel).query("valid")
    actual = matched.gross > 0
    daily = matched.groupby("day")[["rank_score", "net"]].rank()
    ic = daily.groupby(matched.day).apply(lambda z: z.rank_score.corr(z.net))
    return dict(panel_sha256=PANEL_SHA, folds=counts, candidates=len(test), matched=len(matched),
                dates=test.day.nunique(), non_up=float((~actual).mean()),
                directional=float((actual == matched.up).mean()),
                balanced=balanced_accuracy_score(actual, matched.up),
                mean_daily_spearman=float(ic.mean()), rank_days=int(ic.count()),
                brier={k:brier_score_loss(matched.net > 0, matched[k]) for k in ("constant", "prob")},
                results={k:{str(i):settle(p, panel, i) for i in (1, 2)} for k,p in rules.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panel", type=Path)
    path = parser.parse_args().panel
    if hashlib.sha256(path.read_bytes()).hexdigest() != PANEL_SHA:
        parser.error("Expected the verified v16 research panel")
    print(json.dumps(run(pd.read_parquet(path)), allow_nan=False, indent=2))
