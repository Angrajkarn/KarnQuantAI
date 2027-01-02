"""Check the fitted outputs against the raw-window replay and ledger."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from .model import MODELS,require


def verify(root,replay):
    scores=pd.read_parquet(root/'scores.parquet')
    require(not scores.duplicated(['symbol','day']).any(),'overlap')
    for suffix in ['','_direction']:
        np.testing.assert_allclose(scores['blend'+suffix],
            scores[[k+suffix for k in MODELS[:-1]]].mean(axis=1),atol=1e-10)
    ledger=pd.read_csv(root/'ledger.csv')
    results=json.loads((root/'results.json').read_text())
    for (m,r,n),g in ledger.groupby(['model','rule','multiple']):
        key=('ev' if r=='ev' else 'top')+f'_{n}x'
        stats=results[m]['paper'][key]
        require(g.day.is_unique and len(g)==results['sessions'],'dates')
        require((g.status=='filled').sum()==stats['trades'],'fills')
        require(abs(g.net.sum()-stats['net'])<.005,'P&L')
        np.testing.assert_allclose(15000+g.net.cumsum(),g.cash)
    a=json.loads(replay.read_text())
    b=json.loads((root/'diagnostic.json').read_text())
    require((a['as_of'],a['eligible'])==(b['as_of'],b['eligible']),'window')
    for k in MODELS:
        for rule,x in a['choices'][k].items():
            y=b['choices'][k][rule]
            if not x:
                require(y is None,'abstention')
                continue
            require(x['symbol']==y['symbol'] and x['qty']==y['qty'],'pick')
            for col in ['spot','target','stop','gross_prediction','surplus_inr']:
                np.testing.assert_allclose(x[col],y[col],rtol=1e-5,atol=1e-7)
    print('Verified',len(scores),'scores,',len(ledger),'decisions and',a['eligible'],'latest candidates.')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
