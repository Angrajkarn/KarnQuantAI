import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as Classifier, HistGradientBoostingRegressor as Regressor
from sklearn.linear_model import LogisticRegression
from v22_ev.engine import FEATURES,TREE,Stack
from v22_ev.study import panel
from .data import BENCH,require

RANKED='ret delivery_z turnover_z rv20 residual pressure close_vwap trade_size'.split()
CONTEXT='market vix breadth dispersion vix_rank'.split()
DERIV='oi_frac basis oi_price dte pcr pcr_change'.split()
INPUT=FEATURES+['residual','pressure','close_vwap','trade_size']+[k+'_xs' for k in RANKED]+CONTEXT+DERIV
SECOND=INPUT+['direction','rank_score','stop','target']


def residuals(returns,bench):
    """Fit on the prior 20 observations. Ridge on market and sector excess returns."""
    x=bench[BENCH].to_numpy(float).copy()
    x[:,1:]-=x[:,[0]]
    out=np.full(returns.shape,np.nan)
    y=returns.to_numpy()
    for i in range(20,len(x)):
        valid=np.isfinite(y[i-20:i+1]).all(axis=0)
        z=x[i-20:i]
        r=y[i-20:i,valid]
        u=z-z.mean(axis=0)
        beta=np.linalg.solve(u.T@u+.001*np.eye(x.shape[1]),u.T@(r-r.mean(axis=0)))
        out[i,valid]=y[i,valid]-r.mean(axis=0)-(x[i]-z.mean(axis=0))@beta
    return pd.DataFrame(out,index=returns.index,columns=returns.columns)


def enhance(x,idx,fo):
    # Calendar-only marker permits latest-session features without invented outcomes.
    marker=pd.DataFrame([dict(session=x.session.max()+1,d=pd.Timestamp.max.normalize(),symbol='__calendar__')])
    a,y=panel(pd.concat([x,marker],ignore_index=True))
    a.loc[a.day.eq(pd.Timestamp.max.normalize()),'day']=pd.NaT
    y=y[y.symbol!='__calendar__']
    dates=x[['session','d']].drop_duplicates().sort_values('session')
    b=idx.set_index('d').loc[dates.d].copy()
    b.index=dates.session
    b['vix_rank']=b.vix.rolling(20).rank(pct=True)
    b['market']=b['Nifty 50']
    x=x.copy()
    x['r']=x.c/x.o-1
    x['pressure']=(2*x.c-x.h-x.l)/(x.h-x.l).replace(0,np.nan)*x.delivered/x.vol
    x['close_vwap']=x.c/x.vwap-1
    x['trade_size']=np.log1p(x.lakhs*100000/x.trades)
    r=x.pivot(index='session',columns='symbol',values='r').sort_index()
    e=residuals(r,b)
    x['residual']=e.to_numpy()[e.index.get_indexer(x.session),e.columns.get_indexer(x.symbol)]
    x=x.merge(fo,on=['symbol','d'],how='left',validate='one_to_one').sort_values(['symbol','session'])
    g=x.groupby('symbol')
    x['pcr_change']=g.pcr.diff().where(g.session.diff().eq(1)&x.contract.eq(g.contract.shift())&
                                         x.expiry.eq(g.expiry.shift()))
    x['next']=x.session+1
    a=a.merge(x[['symbol','next','session','residual','pressure','close_vwap','trade_size']+DERIV],
              on=['symbol','next'],validate='one_to_one').join(b[['market','vix','vix_rank']],on='session')
    groups=a.groupby('session')
    a['breadth']=np.sign(a.ret).groupby(a.session).transform('mean')
    a['dispersion']=groups.ret.transform('std')
    for k in RANKED:
        a[k+'_xs']=groups[k].rank(pct=True)
    require(np.isfinite(a[INPUT].drop(columns=DERIV+['pressure','pressure_xs'])).all().all(),'bad inputs')
    require(not np.isinf(a[INPUT].to_numpy()).any(),'infinite')
    return a,y


class RankStack(Stack):
    def propose(self,x):
        a=x.copy()
        a['direction']=self.primary.predict_proba(a[INPUT])[:,1]
        a['rank_score']=self.ranker.predict(a[INPUT])
        a['proposed']=a.direction>=.40
        return a

    def fit(self,train,meta,cal):
        require(train.day.max()<meta.day.min()<=meta.day.max()<cal.day.min(),'split')
        self.primary=Classifier(**TREE).fit(train[INPUT],train.up)
        rank=(train.c/train.o-1).groupby(train.day).rank(pct=True)
        self.ranker=Regressor(**TREE).fit(train[INPUT],rank)
        b=self.propose(meta).query('proposed')
        c=self.propose(cal).query('proposed')
        self.secondary=Classifier(**TREE).fit(b[SECOND],b.profit)
        self.calibrator=LogisticRegression().fit(self.logits(c),c.profit)
        self.heads={}
        for name,rows,kwargs in [('win',b[b.profit],{}),('fail',b[~b.profit],{}),
                                  ('q10',b[~b.profit],dict(loss='quantile',quantile=.10))]:
            self.heads[name]=Regressor(**TREE,**kwargs).fit(rows[SECOND],rows.gross)
        self.counts=[len(train),len(b),len(c)]
        return self

    def logits(self,x):
        return self.secondary.decision_function(x[SECOND]).reshape(-1,1)

    def score(self,x):
        a=self.propose(x)
        a['p']=self.calibrator.predict_proba(self.logits(a))[:,1]
        for name,head in self.heads.items():
            a[name]=head.predict(a[SECOND])
        return a
