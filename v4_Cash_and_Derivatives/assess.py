import pandas as pd,numpy as np,time,joblib,json
from pathlib import Path
from train import matrix,features,prepare,OUT,new
from sklearn.metrics import balanced_accuracy_score,roc_auc_score,brier_score_loss,roc_curve
from lightgbm import Booster
x=prepare()
key=['d','symbol','group','side','strike','expiry','block']
a=pd.read_parquet('v3/results/heldout.parquet')
b=pd.read_parquet(OUT/'predictions.parquet')
z=a.merge(b,on=key,validate='one_to_one')
assert len(z)==len(a)==len(b) and (z.actual==z.up).all()
metrics=[]
for group,q in z.groupby('group'):
    for block,t in q.groupby('block'):
        past=q[q.nextday<pd.Timestamp(block)]
        if len(past):
            fp,tp,cut=roc_curve(past.up,past.v4)
            threshold=cut[np.argmax(tp-fp)]
        else:threshold=.5
        metrics.append(dict(group=group,start=block,n=len(t),v3_auc=roc_auc_score(t.up,t.ensemble),v4_auc=roc_auc_score(t.up,t.v4),v3_brier=brier_score_loss(t.up,t.ensemble),v4_brier=brier_score_loss(t.up,t.v4),prior_threshold=threshold,balanced=balanced_accuracy_score(t.up,t.v4>=threshold),accuracy=((t.v4>=threshold)==t.up).mean(),up_predictions=int((t.v4>=threshold).sum())))
    last=q[q.block=='2026-08-01']
    print(group,'v4 up at default',sum(last.v4>=.5),'test days',last.d.nunique())
    # Paired cluster bootstrap for probability error. Resample dates, not individual options.
    delta=(last.v4-last.up.astype(int))**2-(last.ensemble-last.up.astype(int))**2
    s=delta.groupby(last.d).agg(['sum','size']).values
    bts=s[np.random.default_rng(9).integers(len(s),size=(3000,len(s)))].sum(axis=1)
    print('Delta Brier v4-v3',delta.mean(),np.quantile(bts[:,0]/bts[:,1],[.025,.975]))
    part=x[x.valid&(x.d>='2026-08-01') & x.type.isin(['IDO','STO'] if group=='options' else ['IDF','STF'])].copy()
    v4=Booster(model_file=str(OUT/(group+'.txt')))
    v4X=matrix(part,features(group))
    # v3 predictors recreated from the exact original fields.
    part['outstanding']=np.log1p(part.oi.clip(lower=0));part['change']=part.doi/(1+part.oi.abs());part['index']=part.idx;part['breadth']=part.context
    base,cols=joblib.load('v3/results/'+group+'-linear.joblib')
    tree,_=joblib.load('v3/results/'+group+'-trees.joblib')
    X=part[cols].replace([np.inf,-np.inf],np.nan).fillna(0).clip(-25,25)
    def old():return (base.predict_proba(X)[:,1]+tree.predict_proba(X)[:,1])/2
    def fast():return v4.predict(v4X,num_threads=2)
    recorded=part[['d','symbol','expiry','side','strike']].copy();recorded['s3']=old();recorded['s4']=fast()
    chk=recorded.merge(last,on=['d','symbol','expiry','side','strike'],validate='one_to_one')
    assert len(chk)==len(last)
    np.testing.assert_allclose(chk.s3,chk.ensemble,atol=1e-6);np.testing.assert_allclose(chk.s4,chk.v4,atol=1e-6)
    times=[[],[]]
    for i in range(15):
        for j in ([0,1] if i%2 else [1,0]):
            a0=time.perf_counter();[old,fast][j]();times[j].append(1000*(time.perf_counter()-a0))
    print('Median prediction ms v3 then v4',np.median(times,axis=1))
m=pd.DataFrame(metrics);m.to_csv(OUT/'comparison.csv',index=False);print(m.round(5).to_string(index=False))
