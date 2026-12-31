"""NIFTY Black-76 diagnostic. No position, simulated fill or live connection."""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize
from scipy.stats import norm
from v19_sequence.data import verify

EXP = ['2027-01-25','2027-02-23']
GRID = np.linspace(.96,1.04,9)


def black(f,k,t,sigma):
    a = sigma*np.sqrt(t)
    d = np.log(f/k)/a+a/2
    return f*norm.cdf(d)-k*norm.cdf(d-a)


def implied(f,k,t,price):
    if not (f>0 and k>0 and t>0 and max(f-k,0)<price<f):
        raise ValueError("invalid call price or maturity")
    return brentq(lambda s:black(f,k,t,s)-price,1e-6,10)


def margins(z):
    a = z.reshape(2,-1)
    slope = np.diff(a)/np.diff(GRID)
    return np.concatenate([(a-np.maximum(1-GRID,0)).ravel(),(1-a).ravel(),
                           (-slope).ravel(),(1+slope).ravel(),np.diff(slope).ravel(),a[1]-a[0]])


def surface(root,date,digest):
    path = root/f"BhavCopy_NSE_FO_0_0_0_{date.replace('-','')}_F_0000.csv.zip"
    verify(path,digest)
    a = pd.read_csv(path,low_memory=False)
    if not a.TradDt.eq(date).all() or not a.BizDt.eq(date).all():
        raise ValueError("report date")
    obs,init,raw_violations,counts = [],[],[],[]
    for exp in EXP:
        x = a[(a.TckrSymb=='NIFTY')&(a.XpryDt==exp)&(a.TtlTradgVol>0)]
        f = x.loc[x.FinInstrmTp=='IDF','ClsPric'].item()
        t = (pd.Timestamp(exp)-pd.Timestamp(date)).days/365
        c = x[(x.FinInstrmTp=='IDO')&(x.OptnTp=='CE')].sort_values('StrkPric')
        if not c.StrkPric.is_unique or not c.NewBrdLotQty.eq(65).all():
            raise ValueError("contract mismatch")
        k,p = c.StrkPric.values/f,c.ClsPric.values/f
        if k.min()>GRID.min() or k.max()<GRID.max():
            raise ValueError("strike coverage")
        raw = np.interp(GRID,k,p)
        obs.append(raw)
        counts.append(int(((k>=GRID.min())&(k<=GRID.max())).sum()))
        init.append(black(1,GRID,t,.18))
        if exp==EXP[0]:
            atm = c[c.StrkPric==25500]
            contract = dict(f=f,t=t,price=atm.ClsPric.item(),lot=int(atm.NewBrdLotQty.item()),
                            id=int(atm.FinInstrmId.item()))
    y = np.ravel(obs)
    fit = minimize(lambda z:np.sum((z-y)**2), np.ravel(init),method='SLSQP',
                   jac=lambda z:2*(z-y),constraints={'type':'ineq','fun':margins},tol=1e-11)
    if not fit.success or margins(fit.x).min() < -1e-7:
        raise ValueError("surface constraint failure")
    iv = []
    for expiry,row in zip(EXP,fit.x.reshape(2,-1)):
        t = (pd.Timestamp(expiry)-pd.Timestamp(date)).days/365
        iv.append([implied(1,k,t,p) for k,p in zip(GRID,row)])
    return dict(strikes=counts,raw_failed_checks=int((margins(y)<-1e-7).sum()),
                fitted_failed_checks=int((margins(fit.x)<-1e-7).sum()),
                normalized_rmse=float(np.sqrt(fit.fun/len(y))),iv=iv),contract


def hedge(start,end):
    if start['id']!=end['id'] or start['lot']!=end['lot'] or start['t']<=end['t']:
        raise ValueError("different contract or reversed time")
    f,t,k = start['f'],start['t'],25500
    sigma = implied(f,k,t,start['price'])
    sigma2 = implied(end['f'],k,end['t'],end['price'])
    d = np.log(f/k)/(sigma*np.sqrt(t))+sigma*np.sqrt(t)/2
    delta = norm.cdf(d)
    move = end['f']-f
    parts = dict(delta=delta*move,gamma=.5*norm.pdf(d)/(f*sigma*np.sqrt(t))*move**2,
                 theta=-f*norm.pdf(d)*sigma/(2*np.sqrt(t))*(t-end['t']),
                 vega=f*norm.pdf(d)*np.sqrt(t)*(sigma2-sigma))
    change = end['price']-start['price']
    parts['residual'] = change-sum(parts.values())
    fee = .001*delta*(f+end['f'])
    return dict(points=parts,change=change,delta_hedge_points=-delta*move,
                hedge_cost_proxy_points=fee,hedged_change_less_proxy=change-delta*move-fee,
                premium_per_lot=start['lot']*start['price'],credited_trades=0)


if __name__=='__main__':
    root = Path(sys.argv[1])
    a,x = surface(root,'2026-12-28','a3b2fe51ec3a34d743469927248add8e3741bdb29202d114a3ae65769ade2b5b')
    b,y = surface(root,'2026-12-29','4501e0a76b47677301b056790f6540e128e2712bb33c145b035e5b43dee8ccf0')
    print(json.dumps(dict(day28=a,day29=b,attribution=hedge(x,y)),allow_nan=False,indent=2))
