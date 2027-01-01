"""Run after freezing the prospective journal. Historical weights are fitted separately."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score
from v22_ev.study import resolve
from .core import fit,score,choose,settle,RULES,STATES,require

FOLDS=[('2025-05-29','2025-07-01','2025-07-31'),
       ('2025-07-01','2026-10-15','2026-11-30'),
       ('2026-10-28','2026-12-01','2027-01-01')]


def data(root):
    history=[]
    panels=[]
    for i in range(2):
        a=pd.read_parquet(root/f'x{i}.parquet')
        y=pd.read_parquet(root/f'y{i}.parquet')
        a=a[a.day.notna()]
        history.append(resolve(a,y))
        panels.append((a,y))
    return pd.concat(history,ignore_index=True),panels


def backtest(root):
    history,panels=data(root)
    tests=[]
    for fold,(end,start,stop) in enumerate(FOLDS):
        train=history[history.day<=end]
        a,y=panels[int(fold>0)]
        test=a[a.day.between(start,stop)]
        require(train.day.max()<test.signal.min(),'no purge')
        pred=score(test,fit(train)).assign(fold=fold)
        b=pred.merge(y,on=['symbol','next'],how='left',validate='one_to_one')
        b['matched']=(b.prev-b.spot).abs()<=.011
        tests.append(b)
    test=pd.concat(tests,ignore_index=True)
    require(not test.duplicated(['day','symbol']).any(),'reused date')
    return test


def metrics(x):
    x=x[x.matched].copy()
    x['actual']=x.c/x.o-1
    out=dict(matched=len(x),days=x.day.nunique(),always_nonpositive=(x.actual<=0).mean())
    daily=[]
    for day,g in x.groupby('day'):
        row=dict(day=day,state=g.state.iloc[0],fold=int(g.fold.iloc[0]))
        for k in ['pooled','regime']:
            p=g[k+'_direction']
            row[k]=p.corr(g.actual,method='spearman')
            n=max(1,len(g)//10)
            row[k+'_spread']=g.loc[p.nlargest(n).index].actual.mean()-g.loc[p.nsmallest(n).index].actual.mean()
        daily.append(row)
    a=pd.DataFrame(daily)
    for k in ['pooled','regime']:
        p=x[k+'_direction']>0
        out[k]=dict(directional=(p==(x.actual>0)).mean(),balanced=balanced_accuracy_score(x.actual>0,p),
            daily_ic=a[k].mean(),spread_bp=a[k+'_spread'].mean()*10000,positive_ic=int((a[k]>0).sum()))
    return out,a


def paired(daily):
    rng=np.random.default_rng(25)
    pools=[]
    for _,g in daily.groupby('fold'):
        delta=(g.regime-g.pooled).to_numpy()
        starts=rng.integers(0,len(g),size=(5000,(len(g)+4)//5,1))
        pools.append(delta[(starts+np.arange(5))%len(g)].reshape(5000,-1)[:,:len(g)])
    return dict(change=(daily.regime-daily.pooled).mean(),
                interval=np.quantile(np.hstack(pools).mean(1),[.025,.975]).tolist())


def replay(test,rule,mult):
    cash=peak=15000.
    dd=0.
    ledger=[]
    for day,g in test.groupby('day'):
        plan=choose(g.drop(columns=['o','h','l','c','prev','matched']),rule,cash)
        bar=g[g.symbol==plan['symbol']].iloc[0] if plan else None
        event=settle(plan,bar,cash,mult)
        cash+=event['net'] or 0.
        peak=max(peak,cash)
        dd=max(dd,1-cash/peak)
        ledger.append(dict(day=day,state=g.state.iloc[0],rule=rule,multiple=mult,cash=cash,
                           **(plan or {}),**event))
    ledger=pd.DataFrame(ledger)
    trades=ledger[ledger.status=='filled']
    v=trades.net.to_numpy()
    return dict(trades=len(v),wins=int((v>0).sum()),net=round(cash-15000,2),
        unresolved=int((ledger.status=='unresolved').sum()),cash_days=int((ledger.status=='cash').sum()),
        unaffordable=int((ledger.status=='unaffordable').sum()),drawdown=float(dd),
        win_rate=float((v>0).mean()) if len(v) else None,expectancy=float(v.mean()) if len(v) else None,
        profit_factor=float(v[v>0].sum()/-v[v<0].sum()) if (v<0).any() else None,
        by_regime={state:dict(trades=len(g),net=round(float(g.net.sum()),2)) for state,g in trades.groupby('state')}),ledger


def run(root):
    test=backtest(root)
    out={}
    ledgers=[]
    for name,x in [('all',test),('later',test[test.fold>0])]:
        m,daily=metrics(x)
        out[name]=dict(rows=len(x),metrics=m,paired_ic=paired(daily),paper={})
        for rule in RULES:
            for mult in [1,2]:
                result,ledger=replay(x,rule,mult)
                out[name]['paper'][f'{rule}_{mult}x']=result
                if name=='all':
                    ledgers.append(ledger)
        if name=='all':
            daily.to_csv(root/'daily.csv',index=False)
    out['by_state']={state:metrics(g)[0] for state,g in test.groupby('state')}
    pd.concat(ledgers,ignore_index=True).to_csv(root/'ledger.csv',index=False)
    (root/'results.json').write_text(json.dumps(out,indent=2,allow_nan=False))


if __name__=='__main__':
    run(Path(sys.argv[1]))
