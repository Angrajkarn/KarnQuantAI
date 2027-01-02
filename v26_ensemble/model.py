"""Equal-weight adapter to the v25 direction and barrier-payoff interfaces."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from v25_regime.core import FACTORS,fit,score,choose,require
from .bolt import Q

MODELS=['ridge25','bolt','catboost','blend']
CAT=FACTORS+['rv20','vix_rank','market','breadth']


def join(a,q):
    b=a.merge(q,on=['signal','symbol'],validate='one_to_one',how='left')
    require(np.isfinite(b[Q]).all().all(),'missing forecasts')
    return b


def train(a):
    w=1/a.groupby('day').day.transform('size').to_numpy()
    w=w/w.mean()
    y=np.column_stack([a.c/a.o-1,a.gross])*100
    cat=CatBoostRegressor(iterations=80,depth=5,learning_rate=.05,l2_leaf_reg=15,
        loss_function='MultiRMSE',random_seed=26,thread_count=2,verbose=False,allow_writing_files=False)
    cat.fit(a[CAT],y,sample_weight=w)
    # Fit a linear transfer head only. The pretrained model remains frozen.
    x=np.column_stack([np.ones(len(a)),100*a[Q].to_numpy()])
    beta=np.linalg.solve(x.T@(w[:,None]*x)+np.diag([0]+[100]*9),x.T@(w[:,None]*y))
    return cat,dict(beta=beta.tolist(),ridge=fit(a),cat_inputs=CAT)


def save(pair,root):
    cat,aux=pair
    cat.save_model(str(root/'catboost.cbm'))
    (root/'heads.json').write_text(json.dumps(aux,indent=2))


def restore(root):
    cat=CatBoostRegressor()
    cat.load_model(str(root/'catboost.cbm'))
    return cat,json.loads((root/'heads.json').read_text())


def predict(pair,a):
    cat,aux=pair
    require(aux['cat_inputs']==CAT,'feature mismatch')
    r=score(a,aux['ridge'])
    out=r[['symbol','signal','day','state','spot','stop','target','next']].copy()
    out[['ridge25_direction','ridge25']]=r[['regime_direction','regime']]
    out[['bolt_direction','bolt']]=np.column_stack([np.ones(len(a)),100*a[Q].values])@aux['beta']/100
    out[['catboost_direction','catboost']]=cat.predict(a[CAT],thread_count=2)/100
    for k in MODELS[:-1]:
        out[k]=out[k].clip(-out.stop,out.target)
    for suffix in ['', '_direction']:
        out['blend'+suffix]=out[[k+suffix for k in MODELS[:-1]]].mean(axis=1,skipna=False)
    require(np.isfinite(out[MODELS+ [k+'_direction' for k in MODELS]]).all().all(),'invalid score')
    return out


def adapter(a,k):
    require(k in MODELS,'model')
    return a.assign(regime=a[k],regime_direction=a[k+'_direction'],
                    pooled=a.ridge25,pooled_direction=a.ridge25_direction)


def diagnostic(a):
    return {k:{rule:choose(adapter(a,k),rule) for rule in ['regime','ev']} for k in MODELS}
