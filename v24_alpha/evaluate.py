from pathlib import Path
import json,sys,itertools,math
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score
from v22_ev.engine import FIXED,FEE,MARGIN
from v23_rank.data import hashfile,require

PUBLIC='symbol d day stage score order stress spot stop target lo mid hi lower upper estimate'.split()


def calibrate(a):
    c=a[a.stage=='cal'].copy()
    error=np.maximum(c.lo-c.gross,c.gross-c.hi).clip(lower=0)
    worst=error.groupby(c.d).max()[error.groupby(c.d).count().eq(5)]
    k=math.ceil(.8*(len(worst)+1))
    require(len(worst)>=15 and k<=len(worst),'incomplete calibration')
    extra=sorted(worst)[k-1]
    # Use recent observed rank-level payoffs to correct a three-quantile proxy.
    def proxy(x):
        return .25*x.lo+.5*x.mid+.25*x.hi
    offset=(c.gross-proxy(c)).groupby(c.order).mean()
    x=a[a.stage!='cal'].copy()
    x['lower']=x.lo-extra
    x['upper']=x.hi+extra
    x['estimate']=(proxy(x)+.5*x.order.map(offset)).clip(-x.stop,x.target)
    return x,dict(complete_dates=len(worst),radius=extra,offset=offset.to_dict())


def optimize(frame,cash,control=False):
    """Enumerate zero, one or two positions at whole-share notional tiers."""
    cash=min(15000.,cash)
    if cash<=FIXED:
        return {}
    rows=[]
    for r in frame.sort_values('order').itertuples():
        if control:
            qty=int(min(10000/r.spot,(cash*.01-FIXED)/(r.spot*(r.stop+FEE*(2+r.stop)))))
            return {r.symbol:qty} if qty>0 else {}
        risk=max(-r.lower,r.stop)
        limit=cash*.01*(1-.5*r.stress)
        for q in sorted({int(t/r.spot) for t in [2500,5000,7500,10000]}):
            n=q*r.spot
            fee=FIXED+n*FEE*(2+r.estimate)
            surplus=n*(r.estimate-MARGIN)-fee
            loss=FIXED+n*(risk+FEE*(2+r.stop))
            if q>0 and surplus>0 and loss<=limit:
                rows.append((r.symbol,q,surplus,n*(1+2*FEE)+FIXED,loss,limit))
    best=0.
    plan={}
    for size in (1,2):
        for group in itertools.combinations(rows,size):
            if len(set(t[0] for t in group))!=size:
                continue
            if sum(t[3] for t in group)>cash or sum(t[4] for t in group)>min(t[5] for t in group):
                continue
            value=sum(t[2] for t in group)
            if value>best:
                best=value
                plan={t[0]:t[1] for t in group}
    return plan


def replay(x,control,mult):
    cash=peak=15000.
    dd=0.
    trades=[]
    selected=active=0
    for day,g in x.groupby('day'):
        plan=optimize(g[PUBLIC],cash,control)
        selected+=len(plan)
        if not plan:
            continue
        b=g[g.symbol.isin(plan)].copy()
        b['notional']=b.symbol.map(plan)*b.o
        # Cancel the basket if any leg is unresolved or exceeds cash at the open.
        if b.gross.isna().any() or b.notional.sum()*(1+2*FEE*mult)+len(b)*FIXED*mult>cash:
            continue
        net=b.notional*b.gross-mult*(FIXED+FEE*b.notional*(2+b.gross))
        cash+=net.sum()
        peak=max(peak,cash)
        dd=max(dd,1-cash/peak)
        trades.extend(net)
        active+=1
    v=np.array(trades)
    return dict(selected=selected,trades=len(v),active_days=active,wins=int((v>0).sum()),
        win_rate=float((v>0).mean()) if len(v) else None,net=round(cash-15000,2),
        expectancy=float(v.mean()) if len(v) else None,drawdown=float(dd),
        profit_factor=float(v[v>0].sum()/-v[v<0].sum()) if (v<0).any() else None)


def evaluate(x,scores):
    b=x.dropna(subset=['gross']).copy()
    coverage=b.gross.between(b.lower,b.upper)
    complete=coverage.groupby(b.day).count().eq(5)
    pred=b.mid>0
    actual=b.gross>0
    ic=scores.dropna(subset=['o','c']).groupby('day').apply(
        lambda t:t.score.corr(t.c/t.o-1,method='spearman'),include_groups=False)
    return dict(days=len(ic),ranked=len(scores),ic=ic.mean(),shortlist=len(x),matched=len(b),
        directional=(pred==actual).mean(),balanced=balanced_accuracy_score(actual,pred),
        always_nonpositive=(~actual).mean(),positive_predictions=int(pred.sum()),
        interval_coverage=coverage.mean(),complete_days=int(complete.sum()),
        simultaneous_coverage=coverage.groupby(b.day).all()[complete].mean(),
        simulations={rule:{str(mult)+'x':replay(x,rule=='rank_only',mult) for mult in (1,2)}
                     for rule in ['rank_only','optimized']})


def run(root):
    frames=[]
    ranks=[]
    results={}
    for i in range(3):
        f=pd.read_parquet(root/f'candidates{i}.parquet')
        x,stats=calibrate(f)
        frames.append(x[x.stage=='test'])
        ranks.append(pd.read_parquet(root/f'ic{i}.parquet'))
        results[str(i)]=dict(calibration=stats)
    p=x[(x.stage=='pending')&x.d.eq(x.d.max())][PUBLIC].copy()
    require(len(p)==5 and p.d.nunique()==1,'pending shortlist')
    p['qty']=p.symbol.map(optimize(p,15000)).fillna(0).astype(int)
    p['recorded_ist']=pd.Timestamp.now(tz='Asia/Kolkata')
    p['rank_hash']=hashfile(root/'rank_hmm2.joblib')
    p['tft_hash']=hashfile(root/'tft2.pt')
    p['valid_for']='next NSE equity session only'
    p.to_csv(root/'paper24.csv',index=False,mode='x')
    results['pending_positions']=int(p.qty.gt(0).sum())
    for i in range(3):
        results[str(i)]['metrics']=evaluate(frames[i],ranks[i])
    results['later']=evaluate(pd.concat(frames[1:]),pd.concat(ranks[1:]))
    results['all']=evaluate(pd.concat(frames),pd.concat(ranks))
    (root/'results.json').write_text(json.dumps(results,indent=2,allow_nan=False))


if __name__=='__main__':
    run(Path(sys.argv[1]))
