"""Check provenance, original baseline reproduction, journal timing fields and evaluation keys."""
from pathlib import Path
import json,sys,v22_ev
import numpy as np
import pandas as pd
from v21_factors.store import hashfile,require

def verify(root,dest,old):
    source=pd.read_csv(root/'manifest.csv',parse_dates=['d'])
    require(source.sha256.is_unique and source.url.is_unique,'hash or URL repeat')
    fo=source[source.url.str.contains('BhavCopy')].copy()
    prior=pd.read_csv(old,dtype={'day':str}).set_index('day').sha256
    require(prior.index.is_unique,'duplicate old day')
    known=fo.d.dt.strftime('%Y%m%d').map(prior)
    conflict=known.notna()&known.ne(fo.sha256)
    require(not conflict.any(),f'v3 conflict {fo[conflict].d.tolist()}')
    x=pd.read_parquet(root/'fo.parquet')
    require(not x.duplicated(['d','symbol']).any() and x.expiry.gt(x.d).all(),'contracts')
    require((x.expiry-x.d).dt.days.eq(x.dte).all(),'expiry')
    reports=json.loads((dest/'results.json').read_text())
    baseline=json.loads((Path(v22_ev.__file__).parent.parent/'v22_ev/results.json').read_text())
    replay=reports['july_2025']['v22']
    for k in ['matched','candidates','directional','balanced']:
        require(np.isclose(baseline[k],replay[k]),k)
    for rule in ['primary','ev']:
        for i,cost in enumerate(['1x','2x']):
            require(baseline['simulations'][rule][i]==replay['simulations'][rule][cost],'v22 cash reproduction')
    for block in ['july_2025','later']:
        a,b=[pd.read_parquet(dest/f'{block}_{v}.parquet') for v in ['v22','v23']]
        require(a[['symbol','day']].equals(b[['symbol','day']]) and not a.duplicated(['symbol','day']).any(),'keys')
        require(not set(['o','h','l','c','gross','profit','up']).intersection(b),'outcome in scores')
    j=pd.read_csv(dest/'paper23.csv')
    require(j.symbol.is_unique and j.selected.sum()<=1 and j.model_sha256.eq(hashfile(dest/'rank23.joblib')).all(),'journal')
    require(j.recorded_at.nunique()==1 and pd.Timestamp(j.recorded_at.iloc[0]).tz is not None,'clock')
    summary=dict(verified_files=len(source),verified_bytes=int(source['size'].sum()),sessions=fo.d.nunique(),
                 matched_v3=int(known.notna().sum()),fo_symbol_sessions=len(x),
                 pcr_available=int(x.pcr.count()),fo_symbols=x.symbol.nunique(),
                 baseline_reproduced=True)
    (dest/'verification.json').write_text(json.dumps(summary,indent=2))
    print(summary)

if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
