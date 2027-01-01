from pathlib import Path
import json,sys
import pandas as pd
from v22_ev.study import HASH,resolve
from v23_rank.data import require,hashfile
from .core import features,fit,score


def prepare(root,out):
    out.mkdir(exist_ok=False)
    files=[Path('local_panel16.parquet'),root/'later.parquet',root/'indices.parquet']
    hashes={p.name:hashfile(p) for p in files}
    require(hashes[files[0].name]==HASH,'wrong v16')
    idx=pd.read_parquet(files[2])
    resolved=[]
    for i,path in enumerate(files[:2]):
        cash=pd.read_parquet(path)
        a,y=features(cash,idx)
        resolved.append(resolve(a[a.day.notna()],y))
        a.to_parquet(out/f'x{i}.parquet',index=False)
        y.to_parquet(out/f'y{i}.parquet',index=False)
    train=pd.concat(resolved,ignore_index=True)
    require(train.day.max()==pd.Timestamp('2027-01-01'),'wrong end date')
    frozen=fit(train)
    frozen['inputs']=hashes
    (out/'frozen.json').write_text(json.dumps(frozen,indent=2))
    live=score(a[a.day.isna()],frozen)
    live.to_parquet(out/'latest.parquet',index=False)
    print(len(live),frozen['days'])


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
