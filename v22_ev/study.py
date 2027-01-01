import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score, brier_score_loss, recall_score
from .engine import candidates,label,Stack,pick,decide,FIXED,FEE

HASH='95b1cf253c1b21634395ecd4bd34b8c3fb0c544d787daf0a42b2bf770c76bdbb'


def panel(x):
    if x.duplicated(['session','symbol']).any():
        raise ValueError('duplicate')
    x=x.sort_values(['symbol','session']).copy()
    dates=x[['session','d']].drop_duplicates().sort_values('session')
    if not (dates.session.diff().dropna().eq(1).all() and dates.d.is_unique and dates.d.is_monotonic_increasing):
        raise ValueError('calendar')
    x['spot']=x.c
    x['ret']=x.c/x.o-1
    x['delivery']=x.delivered/x.vol
    x['activity']=np.log1p(x.lakhs)
    g=x.groupby('symbol')
    for dest,key in [('delivery_z','delivery'),('turnover_z','activity')]:
        roll=g[key].rolling(20)
        mean=roll.mean().droplevel(0).groupby(x.symbol).shift()
        std=roll.std().droplevel(0).groupby(x.symbol).shift()
        x[dest]=(x[key]-mean)/std.where(std>1e-10)
    x['rv20']=g.ret.rolling(20).std().droplevel(0)*np.sqrt(252)
    x['next']=x.session+1
    x['day']=x.next.map(dates.set_index('session').d)
    eligible=(x.session-g.session.shift(20)==20)&(x.lakhs>=1000)&x.day.notna()
    a=candidates(x.loc[eligible,['symbol','next','day','spot','ret','delivery_z','turnover_z','rv20']])
    y=x[['symbol','session','o','h','l','c','prev']].rename(columns={'session':'next'})
    return a,y


def resolve(a,y):
    b=a.merge(y,on=['symbol','next'],how='left',validate='one_to_one')
    b=b[(b.prev-b.spot).abs()<=.011]
    return label(b)


def simulate(test,y,rule,multiple):
    cash=peak=15000.
    drawdown=0.
    pnl=[]
    selections=0
    ambiguous=0
    for date,a in test.groupby('day'):
        if rule=='ev':
            choice=pick(a,cash)
            if choice is None:
                continue
            _,symbol,d=choice
            q=d['qty']
        else:
            b=a[a.proposed]
            if b.empty:
                continue
            r=b.sort_values(['direction','symbol'],ascending=[False,True]).iloc[0]
            symbol=r.symbol
            q=int(min(r.reference_qty,max(0,.01*cash-FIXED)/(r.spot*(r.stop+FEE*(2+r.stop)))))
        if q<1:
            continue
        selections+=1
        hit=resolve(a[a.symbol==symbol],y[y['next']==a['next'].iloc[0]])
        if hit.empty:
            continue
        r=hit.iloc[0]
        if q*r.o*(1+2*multiple*FEE)+multiple*FIXED>cash:
            continue
        net=q*r.o*r.gross-multiple*(FIXED+FEE*q*r.o*(2+r.gross))
        ambiguous+=int(r.ambiguous)
        cash+=net
        peak=max(cash,peak)
        drawdown=max(drawdown,1-cash/peak)
        pnl.append(net)
    v=np.array(pnl)
    return dict(selections=selections,trades=len(v),ambiguous=ambiguous,wins=int((v>0).sum()),
                win_rate=float((v>0).mean()) if len(v) else None,net=round(cash-15000,2),
                expectancy=float(v.mean()) if len(v) else None,drawdown=drawdown,
                profit_factor=float(v[v>0].sum()/-v[v<0].sum()) if (v<0).any() else None)


def audit(a):
    rows=[]
    for r in a[a.proposed].itertuples():
        gate=decide(r.p,r.win,r.fail,r.q10,r.stop,r.spot)
        rows.append(dict(symbol=r.symbol,direction=r.direction,p=r.p,win=r.win,
                         fail=r.fail,q10=r.q10,stop=r.stop,target=r.target,spot=r.spot,**gate))
    return pd.DataFrame(rows,columns=['symbol','direction','p','win','fail','q10','stop','target',
                                      'spot','model_ev','tail_ev','est_cost','edge','trial_qty','qty','reason'])


def run(path,snapshot=None,journal=None,model_out=None):
    if journal and not snapshot:
        raise ValueError('journal requires a snapshot')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=HASH:
        raise ValueError('wrong v16 panel')
    a,y=panel(pd.read_parquet(path))
    month=a.day.dt.month
    train,meta,cal=[resolve(a[idx],y) for idx in (month<=3,month.isin([4,5]),month==6)]
    model=Stack().fit(train,meta,cal)
    test=model.score(a[month==7])
    if cal.day.max()>=test.day.min():
        raise ValueError('date overlap')
    b=resolve(test,y)
    c=b[b.proposed]
    results=dict(gate_at_initial_cash=audit(test).reason.value_counts().to_dict(),stages=model.counts,dates=test.day.nunique(),candidates=len(test),matched=len(b),
        directional=float(((b.direction>=.5)==b.up).mean()),balanced=balanced_accuracy_score(b.up,b.direction>=.5),
        always_up=float(b.up.mean()),non_up=float((~b.up).mean()),proposals=len(c),
        proposal_recall=recall_score(b.up,b.proposed),meta_brier=brier_score_loss(c.profit,c.p),
        constant_brier=brier_score_loss(c.profit,np.full(len(c),model.propose(cal).query('proposed').profit.mean())),
        tail_breach=float((c.loc[~c.profit,'gross']<c.loc[~c.profit,'q10']).mean()),
        simulations={rule:[simulate(test,y,rule,i) for i in (1,2)] for rule in ['primary','ev']})
    if snapshot:
        from v21_factors.intraday import latest
        x=pd.read_parquet(snapshot)
        cutoff=pd.Timestamp.now(tz='UTC')
        x=latest(x,cutoff,500)
        if x.session.min()<=test.day.max():
            raise ValueError('snapshot overlaps history')
        f=model.score(candidates(x))
        results['dry_run']=dict(vintage=x.vintage.iloc[0],session=str(x.session.iloc[0]),eligible=len(f),
                                proposals=int(f.proposed.sum()),gate_passed=bool(pick(f,15000)))
        if journal:
            log=audit(f)
            choice=pick(f,15000)
            log['selected']=log.symbol.eq(choice[1] if choice else None)
            log['vintage']=x.vintage.iloc[0]
            log['session']=x.session.iloc[0]
            log['cutoff']=cutoff
            log['status']='diagnostic_only'
            log.to_csv(journal,index=False,mode='x')
    if model_out:
        import joblib
        with model_out.open('xb') as f:
            joblib.dump(model,f,compress=3)
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('panel',type=Path)
    p.add_argument('--snapshot',type=Path)
    p.add_argument('--journal',type=Path)
    p.add_argument('--model-out',type=Path)
    args=p.parse_args()
    print(json.dumps(run(args.panel,args.snapshot,args.journal,args.model_out),allow_nan=False,indent=2))
