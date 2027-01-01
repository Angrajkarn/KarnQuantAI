"""Run the pre-specified offline comparison. No access to an order endpoint."""
from pathlib import Path
import sys,json,joblib
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score,brier_score_loss,recall_score
from v22_ev.engine import Stack,pick
from v22_ev.study import resolve,simulate,audit
from .model import RankStack,enhance,INPUT
from .data import require,hashfile,HASH


def compare(scores,y):
    # Rank primary proposals without changing the predicted direction or the gate.
    ranking=scores.copy()
    if 'rank_score' in scores:
        ranking['direction']=scores.rank_score
    b=resolve(scores,y)
    c=b[b.proposed]
    rank=b['rank_score'] if 'rank_score' in b else b.direction
    ic=pd.DataFrame(dict(pred=rank,actual=b.c/b.o-1,day=b.day)).groupby('day').apply(
        lambda t:t.pred.corr(t.actual,method='spearman'),include_groups=False)
    gates=audit(scores)
    summary=dict(start=str(scores.day.min().date()),end=str(scores.day.max().date()),
        sessions=len(ic),candidates=len(scores),matched=len(b),fo_rows=int(scores.basis.count()),
        pcr_changes=int(scores.pcr_change.count()),proposals=len(c),up_rate=b.up.mean(),
        directional=((b.direction>=.5)==b.up).mean(),balanced=balanced_accuracy_score(b.up,b.direction>=.5),
        recall=recall_score(b.up,b.proposed),brier=brier_score_loss(c.profit,c.p),
        mean_daily_ic=ic.mean(),positive_ic_days=int((ic>0).sum()),
        gate_at_initial_cash=gates.reason.value_counts().to_dict(),
        simulations={rule:{str(i)+'x':simulate(table,y,rule,i) for i in [1,2]}
                     for rule,table in [('primary',ranking),('ev',scores)]})
    return summary,ic


def run(root,dest):
    dest.mkdir(exist_ok=False)
    p=Path('local_panel16.parquet')
    require(hashfile(p)==HASH,'panel hash')
    idx=pd.read_parquet(root/'indices.parquet')
    fo=pd.read_parquet(root/'fo.parquet')
    past=pd.read_parquet(p)
    later=pd.read_parquet(root/'later.parquet')
    require(later.d.min()>past.d.max(),'overlap')
    require(set(idx.d)==set(past.d)|set(later.d)==set(fo.d),'report coverage')
    a,y=enhance(past,idx,fo)
    month=a.day.dt.month
    train,meta,cal=[resolve(a[k],y) for k in [month<=3,month.isin([4,5]),month==6]]
    july=a[month==7]
    require(cal.day.max()<july.day.min(),'test overlap')
    models={'v22':Stack().fit(train,meta,cal),'v23':RankStack().fit(train,meta,cal)}
    joblib.dump(models['v23'],dest/'rank23.joblib',compress=3)
    z,outcomes=enhance(later,idx,fo)
    live=models['v23'].score(z[z.day.isna()])
    choice=pick(live,15000)
    now=pd.Timestamp.now(tz='Asia/Kolkata')
    require(now.tz_localize(None)>later.d.max()+pd.Timedelta(hours=16),'session incomplete')
    log=live[['symbol','direction','rank_score','proposed']].merge(
        audit(live).drop(columns='direction'),on='symbol',how='left',validate='one_to_one')
    log['selected']=log.symbol.eq(choice[1] if choice else None)
    log['as_of']=later.d.max()
    log['recorded_at']=now
    log['valid_for']='next NSE equity session only'
    log['model_sha256']=hashfile(dest/'rank23.joblib')
    log.to_csv(dest/'paper23.csv',index=False,mode='x')
    result=dict(features=len(INPUT),stages={k:v.counts for k,v in models.items()},
                pending=dict(as_of=str(later.d.max().date()),eligible=len(log),proposals=int(log.proposed.sum()),
                             selected=int(log.selected.sum())))
    for name,test,truth in [('july_2025',july,y),('later',z[z.day.notna()],outcomes)]:
        result[name]={}
        correlations={}
        for version,model in models.items():
            print(name,version,flush=True)
            scores=model.score(test)
            scores.to_parquet(dest/f'{name}_{version}.parquet',index=False)
            result[name][version],correlations[version]=compare(scores,truth)
        daily=pd.DataFrame(correlations)
        daily.to_csv(dest/f'{name}_ic.csv')
        delta=(daily.v23-daily.v22).dropna().to_numpy()
        # Paired circular block bootstrap, five adjacent sessions per block.
        starts=np.random.default_rng(23).integers(0,len(delta),size=(3000,(len(delta)+4)//5,1))
        sample=delta[(starts+np.arange(5))%len(delta)].reshape(3000,-1)[:,:len(delta)]
        result[name]['delta_ic']=dict(mean=delta.mean(),interval=np.quantile(sample.mean(1),[.025,.975]).tolist())
    (dest/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
