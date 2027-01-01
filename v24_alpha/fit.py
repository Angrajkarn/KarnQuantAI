"""Purged cross-sectional LambdaRank + single-step TFT + filtered market state."""
from pathlib import Path
import json,sys,joblib
import numpy as np
import pandas as pd
import torch
from scipy.special import softmax
from lightgbm import LGBMRanker
from hmmlearn.hmm import GaussianHMM
from v19_sequence.full import TemporalFusionTransformer,QuantileLoss,identity,batch
from v23_rank.model import enhance,INPUT
from v23_rank.data import require,hashfile,HASH
from v22_ev.study import resolve
from v22_ev.engine import FIXED,FEE

WINDOW=8
LAGS=[f'r{i}' for i in range(WINDOW-1,-1,-1)]
KEYS=INPUT+['stress']
FOLDS=[('2025-07-01','2025-07-31'),('2026-10-15','2026-11-30'),('2026-12-01','2027-01-01')]


def split(days,first,last):
    d=pd.DatetimeIndex(sorted(set(days.dropna())))
    before=d[d<first]
    require(len(before)>43,'short training history')
    train,cal,test=before[:-22],before[-21:-1],d[(d>=first)&(d<=last)]
    require(len(test)>0 and train.max()<cal.min()<test.min(),'fold dates')
    return train,cal,test


def prepare(root):
    require(hashfile(Path('local_panel16.parquet'))==HASH,'panel')
    idx=pd.read_parquet(root/'indices.parquet')
    fo=pd.read_parquet(root/'fo.parquet')
    frames=[]
    for block,path in enumerate([Path('local_panel16.parquet'),root/'later.parquet']):
        x=pd.read_parquet(path).sort_values(['symbol','session'])
        a,y=enhance(x,idx,fo)
        for i in range(WINDOW):
            x[f'r{i}']=(x.c/x.o-1).groupby(x.symbol).shift(i)
        a=a.merge(x[['session','symbol','d']+LAGS],on=['session','symbol'],validate='one_to_one')
        require(np.isfinite(a[LAGS]).all().all(),'history gap')
        # Unmatched candidates still compete when scoring and selecting.
        outcome=resolve(a,y)[['day','symbol','o','c','gross','up','profit','ambiguous']]
        a=a.merge(outcome,on=['day','symbol'],how='left',validate='one_to_one')
        frames.append(a.assign(block=block))
    return pd.concat(frames,ignore_index=True).sort_values(['day','symbol']).reset_index(drop=True),idx


def filtered(r,model):
    var=model.covars_.ravel()
    mu=model.means_.ravel()
    p=model.startprob_.copy()
    values=[]
    for z in r:
        p=softmax(np.log(p.clip(1e-300))-.5*(np.log(var)+(z-mu)**2/var))
        values.append(p[np.argmax(var)])
        p=p@model.transmat_
    return values


def regimes(idx,end):
    a=idx.sort_values('d').copy()
    r=100*a['Nifty 50']
    model=GaussianHMM(2,n_iter=500,tol=.0001,random_state=24).fit(r[a.d<=end].to_numpy()[:,None])
    require(model.monitor_.iter<500,'HMM convergence')
    a['stress']=r.groupby(a.d.diff().dt.days.gt(20).cumsum()).transform(lambda s:filtered(s,model))
    return a.set_index('d').stress,model


def network():
    return TemporalFusionTransformer(hidden_size=8,attention_head_size=2,lstm_layers=1,
        max_encoder_length=WINDOW,hidden_continuous_size=4,output_size=3,dropout=.1,
        time_varying_reals_encoder=['ret','absolute','position'],time_varying_reals_decoder=['position'],
        x_reals=['ret','absolute','position'],loss=QuantileLoss(quantiles=[.1,.5,.9]),
        output_transformer=identity,log_interval=-1)


def predict_tft(train,score):
    torch.manual_seed(24)
    net=network()
    opt=torch.optim.AdamW(net.parameters(),lr=.002)
    a=train.sample(n=min(8192,len(train)),random_state=24)
    def features(frame):
        return torch.tensor(frame[LAGS].values*100,dtype=torch.float32)
    x=features(a)
    y=torch.tensor(a.gross.values*100,dtype=torch.float32)
    tau=torch.tensor([.1,.5,.9])
    for _ in range(3):
        for k in torch.randperm(len(a)).split(256):
            err=y[k,None]-net(batch(x[k])).prediction[:,0,:]
            loss=torch.maximum(tau*err,(tau-1)*err).mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
    net.eval()
    with torch.inference_mode():
        pred=torch.cat([net(batch(v)).prediction[:,0,:] for v in features(score).split(256)])
    return np.sort(pred.numpy()/100,axis=1),net


def fit(a,idx,fold,root):
    tr,cal,te=split(a.day,*FOLDS[fold])
    state,hmm=regimes(idx,tr.max())
    a=a.assign(stress=a.d.map(state))
    train=a[a.day.isin(tr)&a.gross.notna()].copy()
    net=train.gross-FEE*(2+train.gross)-FIXED/(train.o*train.reference_qty)
    grades=np.digitize(net,[-.01,0,.005,.015])
    model=LGBMRanker(objective='lambdarank',n_estimators=55,num_leaves=12,
        learning_rate=.045,min_child_samples=120,reg_lambda=5,random_state=24,
        n_jobs=2,verbosity=-1,lambdarank_truncation_level=10,deterministic=True,force_col_wise=True)
    model.fit(train[KEYS],grades,group=train.groupby('day',sort=False).size().values)
    f=a[a.day.isin(cal.union(te))|(a.day.isna()&a.d.eq(a.d.max())&(fold==len(FOLDS)-1))].copy()
    f['score']=model.predict(f[KEYS])
    f['stage']=np.select([f.day.isna(),f.day.isin(cal)],['pending','cal'],default='test')
    f['order']=f.groupby('d').score.rank(ascending=False,method='first')
    shortlist=f[f.order<=5].copy()
    shortlist[['lo','mid','hi']],tft=predict_tft(train,shortlist)
    print(fold,len(train),len(shortlist),flush=True)
    joblib.dump((model,hmm),root/f'rank_hmm{fold}.joblib',compress=3)
    torch.save(tft.state_dict(),root/f'tft{fold}.pt')
    f.loc[f.stage=='test',['day','symbol','score','c','o']].to_parquet(root/f'ic{fold}.parquet',index=False)
    shortlist.to_parquet(root/f'candidates{fold}.parquet',index=False)
    return dict(train_end=str(tr.max().date()),training_days=len(tr),rows=len(train),
        calibration_start=str(cal.min().date()),calibration_end=str(cal.max().date()),
        test_start=str(te.min().date()),test_end=str(te.max().date()),test_days=len(te))


if __name__=='__main__':
    torch.set_num_threads(2)
    dest=Path(sys.argv[2])
    dest.mkdir(exist_ok=False)
    a,idx=prepare(Path(sys.argv[1]))
    results=[fit(a,idx,i,dest) for i in range(len(FOLDS))]
    (dest/'folds.json').write_text(json.dumps(results,indent=2))
