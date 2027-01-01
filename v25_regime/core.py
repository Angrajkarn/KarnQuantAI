"""Cross-sectional regressions, paper quantities and settlement. No order interface."""
import numpy as np
import pandas as pd
from v22_ev.engine import FEE,FIXED,MARGIN,label
from v23_rank.model import enhance,RANKED
from v23_rank.data import require

FACTORS=[k+'_xs' for k in RANKED]
STATES=['stress','advance','mixed']
RULES=['pooled','regime','ev']


def features(cash,idx):
    require(cash.d.nunique()>=21 and not cash.duplicated(['symbol','d']).any(),'cash calendar')
    empty=pd.DataFrame(columns=['symbol','contract','expiry','dte','oi_frac','basis','oi_price','pcr'],
                       dtype=float).assign(d=pd.Series(dtype='datetime64[ns]'))
    empty['symbol']=empty.symbol.astype(str)
    a,y=enhance(cash,idx,empty)
    calendar=cash[['session','d']].drop_duplicates().set_index('session').d
    a['signal']=a.session.map(calendar)
    a['state']=np.select([a.vix_rank>=.8,(a.breadth>0)&(a.market>0)],STATES[:2],default='mixed')
    return a,y


def design(a):
    return np.column_stack([np.ones(len(a)),a[FACTORS].fillna(.5).values-.5])


def ridge(a):
    x=design(a)
    y=np.column_stack([a.c/a.o-1,a.gross])
    w=1/a.groupby('day').day.transform('size').to_numpy()
    penalty=np.diag([0]+[2.]*len(FACTORS))
    return np.linalg.solve(x.T@(x*w[:,None])+penalty,x.T@(y*w[:,None]))


def fit(train):
    require(train.day.notna().all() and train.day.nunique()>=30,'training history')
    base=ridge(train)
    weights={'pooled':base.tolist()}
    counts={}
    for state in STATES:
        a=train[train.state==state]
        n=a.day.nunique()
        counts[state]=n
        weights[state]=((base*30+ridge(a)*n)/(n+30) if n>=12 else base).tolist()
    return dict(weights=weights,days=counts,features=FACTORS,through=str(train.day.max().date()))


def score(a,model):
    require(model['features']==FACTORS and a.state.isin(STATES).all(),'model inputs')
    require(a.signal.min()>=pd.Timestamp(model['through']),'future model')
    out=a[['symbol','signal','day','state','spot','stop','target','next']].copy()
    x=design(a)
    out[['pooled_direction','pooled']]=x@model['weights']['pooled']
    out[['regime_direction','regime']]=np.einsum('ij,ijk->ik',x,np.array(
        [model['weights'][s] for s in a.state]))
    for col in ['regime','pooled']:
        out[col]=out[col].clip(-out.stop,out.target)
    return out


def choose(a,rule,cash=15000.):
    require(rule in RULES and a.signal.nunique()==1 and a.symbol.is_unique,'decision keys')
    capital=min(cash,15000.)
    if capital*.01<=FIXED:
        return None
    s=a.spot.to_numpy()
    stop=a.stop.to_numpy()
    qty=np.floor(np.minimum.reduce([10000/s,(capital-FIXED)/(s*(1+2*FEE)),
        (.01*capital-FIXED)/(s*(stop+FEE*(2+stop)))])).astype(int)
    pred=a['pooled' if rule=='pooled' else 'regime'].to_numpy()
    edge=qty*s*(pred-FEE*(2+pred)-MARGIN)-FIXED
    ok=(qty>0)&np.isfinite(edge)
    if rule=='ev':
        ok&=edge>0
    if not ok.any():
        return None
    ix=np.where(ok)[0]
    key=edge if rule=='ev' else pred
    i=ix[np.lexsort((a.symbol.values[ix],-key[ix]))[0]]
    r=a.iloc[i]
    return dict(symbol=r.symbol,qty=int(qty[i]),spot=float(s[i]),stop=float(stop[i]),
                target=float(r.target),gross_prediction=float(pred[i]),surplus_inr=float(edge[i]))


def settle(plan,bar,cash,mult=1):
    if plan is None:
        return dict(status='cash',net=0.)
    if bar is None or abs(bar['prev']-plan['spot'])>.011:
        return dict(status='unresolved',net=None)
    o,h,l,c=[bar[k] for k in 'ohlc']
    require(np.isfinite([o,h,l,c,bar['prev']]).all() and 0<l<=min(o,c)<=max(o,c)<=h,'OHLC')
    n=plan['qty']*o
    if n*(1+2*mult*FEE)+mult*FIXED>cash:
        return dict(status='unaffordable',net=0.)
    hit=l<=o*(1-plan['stop'])
    target=h>=o*(1+plan['target'])
    r=-plan['stop'] if hit else plan['target'] if target else c/o-1
    fees=mult*(FIXED+n*FEE*(2+r))
    return dict(status='filled',net=float(n*r-fees),fees=float(fees),ambiguous=bool(hit and target))
