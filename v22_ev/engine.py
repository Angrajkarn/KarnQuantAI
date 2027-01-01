"""Long-only paper proposals. Prices and returns are INR and fractions."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier,HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from market import widths

FEATURES=['ret','delivery_z','turnover_z','rv20']
META=FEATURES+['direction','stop','target']
TREE=dict(max_iter=45,max_leaf_nodes=9,min_samples_leaf=120,l2_regularization=5,
          learning_rate=.06,early_stopping=False,random_state=22)
MARGIN=.0005
FEE=.001
FIXED=20.


def candidates(a):
    out=a.dropna(subset=FEATURES+['spot']).copy()
    out=out[out.spot.between(50,5000)&out.rv20.between(.001,2)].copy()
    out['target'],out['stop']=widths(out.rv20/np.sqrt(252),1)
    out['reference_qty']=np.floor(10000/out.spot).astype(int)
    return out


def label(a):
    """One daily OHLC bar. A tie always takes the stop."""
    x=a.copy()
    low=x.l<=x.o*(1-x.stop)
    high=x.h>=x.o*(1+x.target)
    x['ambiguous']=low&high
    x['gross']=np.select([low,high],[-x.stop,x.target],default=x.c/x.o-1)
    x['profit']=x.gross>FIXED/(x.reference_qty*x.o)+FEE*(2+x.gross)
    x['up']=x.c>x.o
    return x


def decide(p,win,fail,q10,stop,spot,cash=15000.,margin=MARGIN):
    if (not np.isfinite([p,win,fail,q10,stop,spot,cash,margin]).all() or
        not 0<=p<=1 or min(cash,spot,stop)<=0 or cash>15000 or margin<0):
        raise ValueError('Invalid gate inputs')
    # Failures may include tiny positive gross returns that fail after costs.
    ordinary=p*win+(1-p)*fail
    downside=min(fail,q10,0.)
    conservative=p*win+(1-p)*downside
    fraction=np.clip((conservative-2*FEE)/max(stop,-downside),0,1)
    budget=min(10000.,cash)*fraction
    risk_qty=max(0,(cash*.01-FIXED)/(spot*(max(stop,-downside)+FEE*(2+stop))))
    qty=int(min(budget/spot,risk_qty,max(0,cash-FIXED)/(spot*(1+2*FEE))))
    cost=FIXED/(qty*spot)+FEE*(2+ordinary) if qty else None
    edge=conservative-cost-margin if qty else None
    return dict(model_ev=ordinary,tail_ev=conservative,est_cost=cost,edge=edge,
                trial_qty=qty,qty=qty if qty and edge>0 else 0,
                reason=('pass' if qty and edge>0 else 'fees_or_margin' if qty else
                        'no_variable_edge' if fraction==0 else 'below_one_share'))


class Stack:
    def propose(self,x):
        a=x.copy()
        a['direction']=self.primary.predict_proba(a[FEATURES])[:,1]
        a['proposed']=a.direction>=.40
        return a

    def fit(self,train,meta,cal):
        if not train.day.max()<meta.day.min()<=meta.day.max()<cal.day.min():
            raise ValueError('Overlapping training stages')
        self.primary=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500))
        self.primary.fit(train[FEATURES],train.up)
        b=self.propose(meta).query('proposed')
        c=self.propose(cal).query('proposed')
        self.secondary=HistGradientBoostingClassifier(**TREE).fit(b[META],b.profit)
        self.calibrator=LogisticRegression().fit(self.logits(c),c.profit)
        self.heads={}
        for name,rows,kwargs in [('win',b[b.profit],{}),('fail',b[~b.profit],{}),
                                  ('q10',b[~b.profit],dict(loss='quantile',quantile=.10))]:
            self.heads[name]=HistGradientBoostingRegressor(**TREE,**kwargs).fit(rows[META],rows.gross)
        self.counts=[len(train),len(b),len(c)]
        return self

    def logits(self,x):
        return self.secondary.decision_function(x[META]).reshape(-1,1)

    def score(self,x):
        a=self.propose(x)
        a['p']=self.calibrator.predict_proba(self.logits(a))[:,1]
        for name,head in self.heads.items():
            a[name]=head.predict(a[META])
        return a


def pick(a,cash):
    rows=[]
    for r in a[a.proposed].itertuples():
        d=decide(r.p,r.win,r.fail,r.q10,r.stop,r.spot,min(15000.,cash))
        if d['qty']:
            rows.append((d['edge']*d['qty']*r.spot,r.symbol,d))
    return sorted(rows,key=lambda v:(-v[0],v[1]))[0] if rows else None
