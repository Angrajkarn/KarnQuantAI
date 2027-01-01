"""Replay saved weights on the shortlist. Use trusted local checkpoints only."""
from pathlib import Path
import json,sys
import joblib
import torch
import pandas as pd
import numpy as np
from .fit import network,KEYS,LAGS,batch
from .evaluate import calibrate,evaluate,optimize,PUBLIC
from v23_rank.data import require,hashfile


def check(root):
    results=json.loads((root/'results.json').read_text())
    torch.set_num_threads(2)
    dates=set()
    for i in range(3):
        f=pd.read_parquet(root/f'candidates{i}.parquet')
        f=f[(f.stage!='pending')|f.d.eq(f.d.max())].copy()
        a=f[f.stage=='test']
        require(f[f.stage=='cal'].day.max()<a.d.min(),'label overlap')
        require(not dates.intersection(a.day),'test repeated')
        dates.update(a.day)
        model,hmm=joblib.load(root/f'rank_hmm{i}.joblib')
        np.testing.assert_allclose(model.predict(f[KEYS]),f.score,atol=1e-7)
        np.testing.assert_allclose(hmm.transmat_.sum(1),1.)
        net=network()
        net.load_state_dict(torch.load(root/f'tft{i}.pt',map_location='cpu',weights_only=True))
        net.eval()
        with torch.inference_mode():
            x=torch.tensor(f[LAGS].values*100,dtype=torch.float32)
            pred=net(batch(x)).prediction[:,0,:].numpy()/100
        np.testing.assert_allclose(np.sort(pred,axis=1),f[['lo','mid','hi']],atol=1e-6)
        y,_=calibrate(f)
        stats=evaluate(y[y.stage=='test'],pd.read_parquet(root/f'ic{i}.parquet'))
        require(stats==results[str(i)]['metrics'],'replay')
    pending=y[y.stage=='pending'][PUBLIC]
    paper=pd.read_csv(root/'paper24.csv')
    require(len(paper)==5 and paper.symbol.is_unique and paper.d.eq(str(pending.d.max().date())).all(),'journal')
    require(paper.rank_hash.eq(hashfile(root/'rank_hmm2.joblib')).all() and
            paper.tft_hash.eq(hashfile(root/'tft2.pt')).all(),'journal hashes')
    require(dict(zip(paper.symbol,paper.qty))==(dict.fromkeys(pending.symbol,0)|optimize(pending,15000)),'position mismatch')
    print('Verified three folds, saved predictions and portfolio metrics on',len(dates),'distinct sessions.')


if __name__=='__main__':
    check(Path(sys.argv[1]))
