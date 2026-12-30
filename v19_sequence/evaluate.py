import json
import sys
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score, brier_score_loss, mean_pinball_loss
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .stats import hac, holm, paper


def evaluate(frame):
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing or not np.isfinite(frame.values).all():
        raise ValueError("invalid forecast panel")
    cal = frame.loc['2024':'2025']
    test = frame.loc['2026']
    def win(f):
        return f.qty*(f.c-f.o) > 20+.001*f.qty*(f.c+f.o)
    y = test.y*100
    truth = win(test)
    results = dict(calibration=len(cal),sessions=len(test),start=str(test.index.min().date()),
                   end=str(test.index.max().date()),non_up=float((y<=0).mean()),
                   brier_constant=brier_score_loss(truth,np.full(len(test),win(cal).mean())),
                   always_long=[paper(test,np.ones(len(test)),m) for m in (1,2)],
                   fusion_interval_coverage=float(y.between(test.low,test.high).mean()),
                   pinball={col:mean_pinball_loss(y,test[col],alpha=q)
                            for col,q in [('low',.1),('fusion',.5),('high',.9)]})
    results['tft_interval_coverage'] = float(y.between(test.tft_low,test.tft_high).mean())
    results['tft_crossings'] = int(((test.tft_low>test.tft)|(test.tft>test.tft_high)).sum())
    results['tft_pinball'] = {col:mean_pinball_loss(y,test[col],alpha=q)
                              for col,q in [('tft_low',.1),('tft',.5),('tft_high',.9)]}
    models = {}
    diffs = {}
    for col in ['ridge','chronos','patch','fusion','tft']:
        sigmoid = make_pipeline(StandardScaler(),LogisticRegression()).fit(cal[[col]],win(cal))
        p = sigmoid.predict_proba(test[[col]])[:,1]
        score = test[col]
        take = score > .4
        models[col] = dict(directional=float(((score>0)==(y>0)).mean()),
                           balanced=balanced_accuracy_score(y>0,score>0),
                           mae_pct=float(abs(y-score).mean()),brier=brier_score_loss(truth,p),
                           peak_probability=float(p.max()),paper=paper(test,take),
                           stress=paper(test,take,2),screen=paper(test,take & (p>=.8)))
        if col != 'ridge':
            diffs[col] = hac(abs(y-score)-abs(y-test.ridge))
    adjusted = holm([v['p_two_sided'] if v['p_two_sided'] is not None else 1 for v in diffs.values()])
    for k,p in zip(diffs,adjusted):
        diffs[k]['holm_p'] = p
    return dict(**results,models=models,mae_vs_ridge=diffs)


if __name__ == '__main__':
    print(json.dumps(evaluate(pd.read_csv(sys.argv[1],index_col=0,parse_dates=True)),indent=2,allow_nan=False))
