import pandas as pd,numpy as np,json
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import balanced_accuracy_score
cal=pd.read_csv('v6calendar.csv').query("'2026-06-01'<=d<='2026-08-31'").d.tolist()
def features(days):
 a=pd.read_parquet('out/indices.parquet').query("name=='Nifty 50'").set_index('d').reindex(days)
 p=pd.read_parquet('out/participants.parquet').query("participant=='FII' and product=='Future Index'").copy()
 p['imb']=(p.long_contracts-p.short_contracts)/(p.long_contracts+p.short_contracts)
 x=p.pivot(index='date',columns='metric',values='imb').reindex(days)
 x['ret']=a.c/a.o-1;x['range']=a.h/a.l-1
 x['target']=a.index.to_series().shift(-1);x['outcome']=x.ret.shift(-1)
 return x
x=features(cal).dropna()
train=x[x.target<'2026-08-01'];test=x[x.target>='2026-08-01']
print(len(train),len(test))
f=features(['2026-12-24'])
out=test[['target','outcome']].copy(); y=test.outcome>0
out['non_up']=0.
params={};scores={}
for key,cols in [('price',['ret','range']),('augmented',['ret','range','oi','vol'])]:
 model=make_pipeline(StandardScaler(),LogisticRegression(C=0.25)).fit(train[cols],train.outcome>0)
 out[key]=model.predict_proba(test[cols])[:,1]
 s,m=model.steps[0][1],model.steps[1][1]
 params[key]=dict(columns=cols,mean=s.mean_.tolist(),scale=s.scale_.tolist(),coef=m.coef_[0].tolist(),intercept=m.intercept_[0])
 scores[key]=model.predict_proba(f[cols])[0,1]
for col in ['non_up','price','augmented']:
 pred=out[col]>=.5
 print(col,(pred==y).mean(),balanced_accuracy_score(y,pred),pred.sum())
print(scores)
out.to_csv('out/august.csv')
json.dump(params,open('out/models.json','w'),indent=2)
pd.DataFrame([dict(asof='2026-12-24',target='next regular NSE cash session after 2026-12-26',instrument='Nifty 50',label='close > open',selected=False,frozen_utc=pd.Timestamp.now(tz='UTC').isoformat(),**scores)]).to_csv('out/forward.csv',index=False)
