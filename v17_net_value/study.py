"""Historical ablation on the pinned v16 panel. No order or live-data interface."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as Classifier
from sklearn.ensemble import HistGradientBoostingRegressor as Regressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, brier_score_loss, mean_pinball_loss

FEATURES = ["change", "intraday", "bar_range", "location", "delivery",
            "turnover", "delivery_delta", "turnover_delta", "ticket", "vwap_gap"]
PARAMS = dict(max_iter=45, learning_rate=.06, max_leaf_nodes=9,
              min_samples_leaf=150, l2_regularization=5, random_state=17,
              early_stopping=False)


def candidates(x):
    x = x.sort_values(["symbol", "session"]).copy()
    if x.duplicated(["symbol", "session"]).any():
        raise ValueError("duplicate symbol-session")
    dates = x[["session", "d"]].drop_duplicates().sort_values("session")
    if (not dates.session.is_unique or not dates.d.is_unique or
            not dates.d.is_monotonic_increasing or not dates.session.diff().dropna().eq(1).all()):
        raise ValueError("session calendar mismatch")
    x["change"] = x.c / x.prev - 1
    x["intraday"] = x.c / x.o - 1
    x["bar_range"] = x.h / x.l - 1
    x["location"] = (x.c - x.l) / (x.h - x.l + .01)
    x["delivery"] = x.delivered / x.vol
    x["turnover"] = np.log1p(x.lakhs)
    x["ticket"] = np.log1p(x.lakhs * 1e5 / x.trades)
    x["vwap_gap"] = x.c / x.vwap - 1
    g = x.groupby("symbol")
    for col in ["delivery", "turnover"]:
        x[col + "_delta"] = x[col] - g[col].transform(lambda v: v.shift().rolling(5).mean())
    x["qty"] = 10000 // x.c
    x["target"] = x.session + 1
    x["day"] = x.target.map(dates.set_index("session").d)
    ok = (x.session - g.session.shift(5) == 5) & x.c.between(50, 5000) & (x.lakhs >= 1000)
    return x.loc[ok & x.day.notna()].copy()


def label(universe, panel):
    realized = panel[["symbol", "session", "prev", "o", "c"]].rename(
        columns=dict(session="target", prev="basis", o="entry", c="exit"))
    a = universe.merge(realized, on=["target", "symbol"], how="left", validate="one_to_one")
    a["valid"] = ((a.basis - a.c).abs() <= .011) & a.entry.gt(0) & a.exit.gt(0)
    a["gross"] = a.qty * (a.exit - a.entry)
    a["cost"] = 20 + .001 * a.qty * (a.entry + a.exit)
    a["net"] = a.gross - a.cost
    return a


def settle(picks, panel, multiple):
    cash = peak = 15000.
    drawdown = 0.
    gains = []
    for r in label(picks, panel).sort_values("day").itertuples():
        if not r.valid or r.qty * r.entry + multiple * (20 + .002 * r.qty * r.entry) > cash:
            continue
        net = r.gross - multiple * r.cost
        gains.append(net)
        cash += net
        peak = max(peak, cash)
        drawdown = max(drawdown, 1 - cash / peak)
    loss = -sum(v for v in gains if v < 0)
    return dict(picks=len(picks), trades=len(gains), wins=sum(v > 0 for v in gains),
                win_rate=sum(v > 0 for v in gains) / len(gains) if gains else None,
                net=round(cash-15000, 2), drawdown=drawdown,
                expectancy=float(np.mean(gains)) if gains else None,
                profit_factor=sum(v for v in gains if v > 0)/loss if loss else None)


def run(panel):
    panel = panel[panel.d.between("2025-01-01", "2025-05-31")].copy()
    x = candidates(panel)
    hist = label(x[x.day < "2025-05-01"], panel)
    tr = hist[hist.valid & (hist.day < "2025-04-01")]
    cal = hist[hist.valid & (hist.day >= "2025-04-01")]
    test = x[x.day >= "2025-05-01"].copy()
    assert tr.day.max() < cal.day.min() <= cal.day.max() < test.day.min()
    assert (x.d < x.day).all()
    def fit(model, y):
        return model.fit(tr[FEATURES], y)
    direction = fit(Classifier(**PARAMS), tr.gross > 0)
    win = fit(Classifier(**PARAMS), tr.net > 0)
    mean = fit(Regressor(**PARAMS), tr.net)
    tail = fit(Regressor(loss="quantile", quantile=.10, **PARAMS), tr.net)
    def logits(frame):
        return win.decision_function(frame[FEATURES]).reshape(-1, 1)
    calibrator = LogisticRegression().fit(logits(cal), cal.net > 0)
    test["up"] = direction.predict(test[FEATURES])
    test["raw"] = win.predict_proba(test[FEATURES])[:, 1]
    test["prob"] = calibrator.predict_proba(logits(test))[:, 1]
    test["value"] = mean.predict(test[FEATURES])
    test["q10"] = tail.predict(test[FEATURES])
    def rank(frame, col):
        return frame.sort_values([col, "symbol"], ascending=[False, True]).drop_duplicates("day")
    rules = {"turnover": rank(test, "turnover"), "probability": rank(test, "prob"),
             "expected_net": rank(test, "value"),
             "screen": rank(test[(test.prob >= .80) & (test.value > 0) &
                                 (test.q10 >= -150)], "value")}
    a = label(test, panel).query("valid")
    truth = a.net > 0
    up = a.gross > 0
    return dict(train=len(tr), calibration=len(cal), candidates=len(test), scored=len(a),
                dates=int(test.day.nunique()), directional=float((up == a.up).mean()),
                balanced=balanced_accuracy_score(up, a.up), non_up=float((~up).mean()),
                brier={k:brier_score_loss(truth, v) for k,v in
                       [("train_rate", np.full(len(a), (tr.net > 0).mean())),
                        ("raw", a.raw), ("calibrated", a.prob)]},
                q10_breach=float((a.net < a.q10).mean()),
                pinball=mean_pinball_loss(a.net, a.q10, alpha=.1),
                baseline_pinball=mean_pinball_loss(a.net, np.full(len(a),tr.net.quantile(.1)),alpha=.1),
                max_calibrated=float(test.prob.max()),
                paper={k:[settle(v, panel, i) for i in [1, 2]] for k,v in rules.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panel", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(pd.read_parquet(args.panel)), indent=2, allow_nan=False))
