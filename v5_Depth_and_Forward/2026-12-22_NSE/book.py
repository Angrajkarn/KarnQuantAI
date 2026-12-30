"""Sparse historical snapshots. No broker connectivity."""
import orjson,zipfile,datetime as dt,math,sys
import numpy as np,pandas as pd
from pathlib import Path
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score,balanced_accuracy_score,log_loss
def parse(day):
    z=zipfile.ZipFile(day+'.zip')
    assert day+'.jsonl' in z.namelist()
    books={}
    with z.open(day+'.jsonl') as f:
        for count,line in enumerate(f,1):
            r=orjson.loads(line)
            if not r.get('depth') or not r.get('exchange_timestamp'):continue
            t=dt.datetime.fromisoformat(r['received_at'])
            if t.tzinfo is None:continue
            t=t.astimezone(dt.timezone.utc)
            if t.date().isoformat()!=day or not 225<=t.hour*60+t.minute<600:continue
            ts=t.timestamp()
            k=int(ts//5)
            if (k+1)*5-ts>2:continue
            exch=dt.datetime.fromisoformat(r['exchange_timestamp'])
            if exch.tzinfo is None:exch=exch.replace(tzinfo=dt.timezone.utc)
            if not 0<=ts-exch.timestamp()<=3:continue
            key=(int(r['instrument_token']),k)
            if key in books and books[key][0]>=ts:continue
            b=r['depth']['buy'];a=r['depth']['sell']
            if len(b)!=5 or len(a)!=5:continue
            bp=[v['price'] for v in b];ap=[v['price'] for v in a]
            bq=[v['quantity'] for v in b];aq=[v['quantity'] for v in a]
            if min(bp+ap+bq+aq)<=0 or bp[0]>=ap[0] or any(bp[i]<=bp[i+1] or ap[i]>=ap[i+1] for i in range(4)):continue
            row=[ts,bp[0],ap[0],bp[4],ap[4]]
            for n in (1,2,5):
                x,y=sum(bq[:n]),sum(aq[:n]);row.extend([(x-y)/(x+y),math.log1p(x+y)])
            books[key]=row
    print(day,'source messages',count,'snapshots',len(books),flush=True)
    d=pd.DataFrame([(i,k,*v) for (i,k),v in books.items()],columns='id k received bid ask b5 a5 imb1 size1 imb2 size2 imb5 size5'.split()).sort_values(['id','k'])
    d['mid']=(d.bid+d.ask)/2;d['spread']=(d.ask-d.bid)/d.mid
    d['curve']=(d.bid-d.b5-d.a5+d.ask)/d.mid;d['impact']=d.imb1*d.spread
    g=d.groupby('id')
    d['ret']=g.mid.pct_change();d['flow']=g.imb5.diff()
    d['delta']=g.mid.shift(-1)-d.mid;d['cross']=g.bid.shift(-1)-d.ask
    d=d[(g.k.diff()==1)&(g.k.shift(-1)-d.k==1)].copy()
    assert len(d) and not d.duplicated(['id','k']).any()
    print(day,'consecutive',len(d),'tokens',d.id.nunique(),flush=True)
    d.to_parquet(day+'.parquet',index=False)
def fit():
    tr,val,test=[pd.read_parquet(day+'.parquet') for day in ['2026-10-08','2026-11-19','2026-12-17']]
    assert tr.k.max()<val.k.min()<val.k.max()<test.k.min()
    cols='spread imb1 imb2 imb5 size1 size2 size5 curve impact ret flow'.split()
    choices=[]
    for it in (25,75):
        m=LGBMClassifier(n_estimators=it,learning_rate=.06,num_leaves=12,min_child_samples=150,n_jobs=2,verbosity=-1,random_state=11)
        m.fit(tr[cols],tr.delta>0)
        loss=log_loss(val.delta>0,m.predict_proba(val[cols])[:,1])
        choices.append((loss,it,m));print('validation',it,loss)
    m=min(choices)[2];m.booster_.save_model('out/DepthLightGBM.txt')
    p=m.predict_proba(test[cols])[:,1];y=test.delta>0
    rows=[]
    for name,s in [('constant',np.repeat((tr.delta>0).mean(),len(y))),('imbalance',(test.imb1+1)/2),('depth',p)]:
        rows.append(dict(model=name,n=len(y),positive=y.mean(),accuracy=((s>=.5)==y).mean(),balanced=balanced_accuracy_score(y,s>=.5),auc=roc_auc_score(y,s),loss=log_loss(y,s)))
    print(pd.DataFrame(rows).to_string(index=False))
    pd.DataFrame(rows).to_csv('out/depth_metrics.csv',index=False)
    for cutoff in [.5,.8]:
        h=test[p>=cutoff];print('cutoff',cutoff,len(h),'up',(h.delta>0).mean(),'next bid > prior ask',(h.cross>0).mean())
    print('flat',test.delta.eq(0).mean())
if __name__=='__main__':
    if len(sys.argv)>1:parse(sys.argv[1])
    else:fit()
