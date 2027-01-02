"""Offline, pinned, one-session forecasts from completed observations only."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from v23_rank.data import require,hashfile
from v22_ev.study import HASH

REV='b2a474ce261ca45f27a2113e01fc731cf34f9095'
HASHES={'config.json':'278f0086733031635fb1c861cb01c1bad6477420c7fcb19381a2993e335785e0',
        'model.safetensors':'75068728d376d2bec670379eeef4bfb4d24c0cfe24d957451f8d19b447030a32'}
Q=[f'q{i}' for i in range(10,100,10)]


def windows(x,a):
    r=x.assign(r=x.c/x.o-1).pivot(index='session',columns='symbol',values='r')
    t=a.session.values[:,None]-np.arange(20,-1,-1)
    row=r.index.get_indexer(t.ravel()).reshape(t.shape)
    col=r.columns.get_indexer(a.symbol)[:,None]
    require((row>=0).all() and (col>=0).all(),'missing session or stock')
    v=r.to_numpy()[row,col]
    require(np.isfinite(v).all() and np.allclose(v[:,-1],a.ret),'gap or mismatch')
    return v


def load(folder):
    for name,h in HASHES.items():
        require(hashfile(folder/name)==h,'unexpected Chronos-Bolt checkpoint')
    import torch
    from chronos import ChronosBoltPipeline
    torch.set_num_threads(2)
    return ChronosBoltPipeline.from_pretrained(folder,local_files_only=True,use_safetensors=True)


def attach(pipe,x,a):
    import torch
    w=torch.tensor(windows(x,a)*100,dtype=torch.float32)
    with torch.inference_mode():
        pred=torch.cat([pipe.predict(b,prediction_length=1)[:,:,0] for b in w.split(512)])
    q=np.sort(pred.numpy()/100,axis=1)
    require(q.shape==(len(a),9) and np.isfinite(q).all(),'invalid quantiles')
    result=a[['signal','symbol']].copy()
    result[Q]=q
    return result


if __name__=='__main__':
    folder,prior,source,out=map(Path,sys.argv[1:])
    pipe=load(folder)
    out.mkdir(exist_ok=False)
    for i,p in enumerate([Path('local_panel16.parquet'),source/'later.parquet']):
        require(hashfile(p)==[HASH,'2dde9f18e395170e50babe7bce44befaae56e5d826ee386fe74ac4c4353d8c61'][i],'panel')
        a=pd.read_parquet(prior/f'x{i}.parquet')
        b=attach(pipe,pd.read_parquet(p),a)
        b.to_parquet(out/f'bolt{i}.parquet',index=False)
        print(i,len(b),flush=True)
