"""Three fixed folds with separate transfer and tree fits at each cutoff."""
from pathlib import Path
import json,sys
import pandas as pd
import numpy as np
from v25_regime.study import data,FOLDS,metrics,paired,replay
from .model import join,train,save,restore,predict,adapter,diagnostic,MODELS,require


def run(prior,root):
    q=pd.concat([pd.read_parquet(root/f'bolt{i}.parquet') for i in range(2)],ignore_index=True)
    history,panels=data(prior)
    history=join(history,q)
    current=pd.read_parquet(prior/'x1.parquet')
    current=join(current[current.day.isna()],q)
    final=train(history)
    save(final,root)
    latest=predict(restore(root),current)
    pd.testing.assert_frame_equal(latest,predict(final,current),atol=1e-8)
    latest.to_parquet(root/'latest.parquet',index=False)
    (root/'diagnostic.json').write_text(json.dumps(dict(as_of=str(current.signal.max().date()),
        recorded=pd.Timestamp.now(tz='Asia/Kolkata').isoformat(),eligible=len(current),
        status='diagnostic only',choices=diagnostic(latest)),indent=2))
    tests=[]
    for i,(end,start,stop) in enumerate(FOLDS):
        a,y=panels[int(i>0)]
        tr=history[history.day<=end]
        te=join(a[a.day.between(start,stop)],q)
        require(tr.day.max()<te.signal.min(),'purge')
        pred=predict(train(tr),te).assign(fold=i)
        b=pred.merge(y,on=['symbol','next'],how='left',validate='one_to_one')
        b['matched']=(b.prev-b.spot).abs()<=.011
        tests.append(b)
        print(i,len(tr),len(b),flush=True)
    x=pd.concat(tests,ignore_index=True)
    require(not x.duplicated(['symbol','day']).any(),'duplicate')
    x.drop(columns=['o','c','h','l','prev','matched']).to_parquet(root/'scores.parquet',index=False)
    baseline=json.loads((prior/'results.json').read_text())
    result=dict(candidates=len(x),matched=int(x.matched.sum()),sessions=x.day.nunique())
    ledgers=[]
    for k in MODELS:
        z=adapter(x,k)
        stats,daily=metrics(z)
        paper={}
        for rule in ['regime','ev']:
            for mult in [1,2]:
                name=('top' if rule=='regime' else 'ev')+'_'+str(mult)+'x'
                paper[name],ledger=replay(z,rule,mult)
                ledgers.append(ledger.assign(model=k))
                if k=='ridge25':
                    require(paper[name]==baseline['all']['paper'][f'{rule}_{mult}x'],'control mismatch')
        result[k]=dict(metrics=stats['regime'],delta_ic=paired(daily),paper=paper)
        print(k,flush=True)
    pd.concat(ledgers,ignore_index=True).to_csv(root/'ledger.csv',index=False)
    (root/'results.json').write_text(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
