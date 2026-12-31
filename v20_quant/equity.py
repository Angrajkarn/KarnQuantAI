import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.covariance import LedoitWolf
from scipy.optimize import minimize
from v19_sequence.data import verify
from .risk import pairs, risk

STOCKS = ['INFY','SBIN','ONGC']
SYMBOLS = STOCKS+['TCS','ICICIBANK','GAIL','NIFTYBEES','BANKBEES']


def load(root):
    paths = [root / k for k in ['v4NSE-cash.parquet','v6addE.parquet','calendar.csv']]
    for p,digest in zip(paths,['67c9ded4b0d257c422a5e978cb6df3836c8df025d15da1aed8dea8b0620e63c6',
                               '991de845dcb7933524027d7687672b78306650bdfafc2fa7092ba4fc2f9cd193',
                               '48c2a44bbf20fae26b7e2fc82b09b819adcb562c9520c75a0bb30cd0c2e31d2e']):
        verify(p,digest)
    a,b = [pd.read_parquet(p,filters=[('symbol','in',SYMBOLS)],use_threads=False) for p in paths[:2]]
    data = pd.concat([a,b[b.d.eq(pd.Timestamp('2025-02-01'))]])
    days = pd.read_csv(paths[2],parse_dates=['d']).d
    days = days[days.between('2021-01-01','2026-12-21')]
    df = data[data.d.isin(days)]
    if not days.is_unique or not days.is_monotonic_increasing or len(df)!=len(days)*len(SYMBOLS):
        raise ValueError("calendar gap")
    if not ((df.l>0)&(df.o>=df.l)&(df.o<=df.h)&(df.c>=df.l)&(df.c<=df.h)&(df.vol>0)).all():
        raise ValueError("OHLCV")
    return [df.pivot(index='d',columns='symbol',values=k).loc[days,SYMBOLS] for k in ['o','c','vol']]


def optimize(history,prev):
    cov = LedoitWolf().fit(history*100).covariance_
    # Re-enter from cash each week. Penalize changes to the target mix.
    fit = minimize(lambda w:w@cov@w+.10*np.square(w-prev).sum(),np.ones(3)/3,
                   bounds=[(0,.45)]*3,constraints={'type':'eq','fun':lambda w:w.sum()-1},
                   method='SLSQP',tol=1e-9)
    if not fit.success or abs(fit.x.sum()-1)>1e-6 or fit.x.max()>.450001:
        raise ValueError("optimizer infeasible")
    return fit.x


def basket(o,c,v,mode,mult):
    r = c/o-1
    dates = r.loc['2026'].index
    cash, prev = 15000.,np.ones(3)/3
    daily, gains = [],[]
    for j,date in enumerate(dates):
        i = r.index.get_loc(date)
        start = cash
        if j%5==0 and mode!='cash':
            w = optimize(r.iloc[i-120:i][STOCKS].values,prev) if mode=='minimum' else prev
            prev = w
            limit = min(10000.,.8*cash)
            q = np.floor(limit*w/c.iloc[i-1][STOCKS].values)
            cap = np.floor(v.iloc[i-20:i][STOCKS].median().values*.0001)
            q = np.minimum(q,cap)
            cost = q*o.iloc[i][STOCKS].values
            if (q>0).all() and cost.max()<=limit*.45 and cost.sum()+mult*(60+.002*cost.sum())<=cash:
                sale = q*c.iloc[i][STOCKS].values
                net = sale.sum()-cost.sum()-mult*(60+.001*(sale+cost).sum())
                gains.append(net)
                cash += net
        daily.append(cash/start-1)
    t = np.asarray(gains)
    path = np.cumprod([1]+[1+d for d in daily])
    x = r.loc[dates,['NIFTYBEES','BANKBEES']].copy()
    x['BANKBEES'] -= x.NIFTYBEES
    reg = sm.OLS(daily,sm.add_constant(x)).fit(cov_type='HAC',cov_kwds=dict(maxlags=5))
    return dict(days=len(dates),trades=len(t),net=round(cash-15000,2),
                win_rate=float((t>0).mean()) if len(t) else None,
                expectancy=float(t.mean()) if len(t) else None,
                profit_factor=float(t[t>0].sum()/-t[t<0].sum()) if (t<0).any() else None,
                max_drawdown=float((1-path/np.maximum.accumulate(path)).max()),
                alpha_bp=reg.params.iloc[0]*1e4,alpha_se_bp=reg.bse.iloc[0]*1e4,
                market_beta=reg.params.iloc[1],bank_excess_beta=reg.params.iloc[2])


if __name__=='__main__':
    o,c,v = load(Path(sys.argv[1]))
    print(json.dumps(dict(sessions=len(c),risk=risk(c/o-1),pairs=pairs(c),
                          basket={k:[basket(o,c,v,k,m) for m in (1,2)] for k in ['cash','equal','minimum']}),
                     allow_nan=False,indent=2))
