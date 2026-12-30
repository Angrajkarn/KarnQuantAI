import numpy as np,pandas as pd, json,joblib
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from lightgbm import LGBMClassifier
from pathlib import Path
Path('results').mkdir(exist_ok=True)
d=pd.read_parquet('Futures-EOD.parquet')
d=d.loc[(d.INSTRUMENT=='FUTIDX') & d.SYMBOL.isin(['NIFTY','BANKNIFTY']) & (d.CLOSE>0)&(d.OPEN>0)&(d.CONTRACTS>0)&(d.TIMESTAMP<d.EXPIRY_DT)].copy()
d=d.sort_values(['SYMBOL','EXPIRY_DT','TIMESTAMP'])
g=d.groupby(['SYMBOL','EXPIRY_DT'])
d['dte']=(d.EXPIRY_DT-d.TIMESTAMP).dt.days
d['momentum']=g.CLOSE.pct_change(3)
d['intraday']=d.CLOSE/d.OPEN-1
d['ret']=g.CLOSE.pct_change()
d['vol']=np.log1p(d.CONTRACTS)
d['oi']=np.log1p(d.OPEN_INT.clip(lower=0))
d['nextdate']=g.TIMESTAMP.shift(-1)
d['target']=g.CLOSE.shift(-1)/g.OPEN.shift(-1)-1
features='dte momentum intraday ret vol oi'.split()
d=d.replace([np.inf,-np.inf],np.nan).dropna(subset=features+['target'])
d=d.loc[(d.nextdate-d.TIMESTAMP).dt.days<=4].sort_values('dte').drop_duplicates(['TIMESTAMP','SYMBOL']).sort_values('TIMESTAMP')
tr=d.nextdate<'2018-01-01';te=d.TIMESTAMP>='2018-01-01'
model=LGBMClassifier(n_estimators=50,num_leaves=8,learning_rate=.04,n_jobs=2,verbosity=-1,random_state=42)
model.fit(d.loc[tr,features],d.target[tr]>0)
joblib.dump(model,'results/futures.joblib')
t=d[te].copy()
s=t['score']=model.predict_proba(t[features])[:,1]
y=t.target>0
t.to_csv('results/futures.csv',index=False)
stats=dict(train=int(tr.sum()),test=len(t),test_from=str(t.TIMESTAMP.min().date()),end=str(t.TIMESTAMP.max().date()),symbols=t.SYMBOL.unique().tolist(),accuracy=accuracy_score(y,s>=.5),balanced=balanced_accuracy_score(y,s>=.5),auc=roc_auc_score(y,s),base=accuracy_score(y,np.full(len(y),(d.target[tr]>0).mean()>=.5)))
print(stats);Path('results/futures.json').write_text(json.dumps(stats,indent=2))
