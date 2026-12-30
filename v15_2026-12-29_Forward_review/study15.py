import numpy as np,pandas as pd,json
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
def features(a):
 a=a.copy()
 assert not a.duplicated(['symbol','d']).any()
 a['ret']=a.c/a.o-1;a['loc']=(a.c-a.l)/(a.h-a.l+.01)
 a['range']=a.h/a.l-1;a['activity']=np.log1p(a.vol*a.c)
 a['breadth']=(a.ret>0).groupby(a.d).transform('mean')
 a['interaction']=(a['loc']-.5)*(a.breadth-.5)
 a['qty']=10000//a.c
 return a[(a.c*a.vol>=1e8)&a.c.between(50,5000)&a['range'].between(0,.3)].copy()
def join(x,y):
 a=x.merge(y[['symbol','d','o','c']].rename(columns={'d':'target','o':'entry','c':'exit'}),on=['symbol','target'],validate='one_to_one')
 a['up']=a.exit>a.entry
 a['profit']=(a.exit-a.entry)*a.qty>20+.001*(a.entry+a.exit)*a.qty
 return a
h=pd.read_parquet('v4NSE-cash.parquet',filters=[('d','>=',pd.Timestamp('2024-01-01')),('d','<',pd.Timestamp('2026-01-01'))])
dates=sorted(h.d.unique());h['target']=h.d.map(dict(zip(dates,dates[1:])))
train=join(features(h),h)
def day(f):return pd.read_parquet(f).query("series=='EQ'").copy()
import hashlib,zipfile
from pathlib import Path
for f in ['next_EQ.csv','forward.csv','cash_20261228.parquet','Research.zip']:
 assert hashlib.sha256(Path('send14/'+f).read_bytes()).hexdigest()+'  '+f in Path('send14/SHA256SUMS.txt').read_text()
params=json.loads(zipfile.ZipFile('send14/Research.zip').read('fit.json'))
a=day('send14/cash_20261228.parquet');b=day('v15/cash_20261229.parquet')
print('counts',len(pd.read_parquet('v15/cash_20261229.parquet')),len(pd.read_parquet('v15/indices.parquet')))
old=pd.read_csv('send14/next_EQ.csv',keep_default_na=False)
assert pd.to_datetime(old.recorded_utc,utc=True).max()<pd.Timestamp('2026-12-29 03:45Z') and old.selected.sum()==1
keys=['symbol','isin','id']
x=old.merge(a[keys],validate='one_to_one')
y=x.merge(b[keys+['o','c','h','l','vol']],on=keys,how='left',validate='one_to_one')
print('missing',y[y.o.isna()].symbol.tolist())
y.to_csv('v15/outcomes.csv',index=False)
z=y.dropna();up=z.c>z.o
print('matched, nonup',len(z),1-up.mean())
for key in ['price_up','breadth_up']:
 print(key,((z[key]>=.5)==up).mean(),balanced_accuracy_score(up,z[key]>=.5))
r=z[z.selected].iloc[0];assert r.symbol=='GCSL' and r['isin']=='INE199P01028' and r.qty==14
print('net',[(r.c-r.o)*r.qty-m*(20+.001*r.qty*(r.c+r.o)) for m in (1,2)])
def score(frame,params):
 for k,m in params.items():
  frame[k]=1/(1+np.exp(-(frame[m['columns']].values@m['coef']+m['intercept'])))
prior=features(a)
score(prior,params)
assert np.allclose(prior.set_index('symbol').loc[old.symbol,list(params)],old[list(params)])
future=features(b);score(future,params)
future=future.sort_values(['breadth_profit','symbol'],ascending=[False,True])
future['selected']=(np.arange(len(future))==0)&(future.breadth_profit>=.8)
future['recorded_utc']=pd.Timestamp.now(tz='UTC').isoformat()
if not Path('v15/next_EQ.csv').exists():future[['symbol','isin','id','qty',*params,'selected','recorded_utc']].to_csv('v15/next_EQ.csv',index=False)
print(len(future),future.breadth_profit.max(),future.selected.sum())
# Fixed specification challenger, expand through Dec 28. Never replace frozen primary.
h2=pd.read_parquet('v4NSE-cash.parquet',filters=[('d','>=',pd.Timestamp('2026-01-01'))])
h2['d']=h2.d.dt.strftime('%Y-%m-%d')
dates=sorted(h2.d.unique());h2['target']=h2.d.map(dict(zip(dates,dates[1:])))
h2.loc[h2.d=='2026-11-06','target']=None
extra=join(features(h2).dropna(subset=['target']),h2)
a0=features(day('v12cash_20261224.parquet'));a0['target']='2026-12-28'
tr=pd.concat([train,extra,join(a0,a)],ignore_index=True)
cols=params['breadth_up']['columns']
m=LogisticRegression(C=1,max_iter=500).fit(tr[cols],tr.up)
t=prior.merge(z[keys+['o','c']].rename(columns={'o':'open2','c':'close2'}),on=keys)
p=m.predict(t[cols]);u=t.close2>t.open2
print('challenger',len(tr),len(t),(p==u).mean(),balanced_accuracy_score(u,p))
json.dump(dict(columns=cols,coef=m.coef_[0].tolist(),intercept=m.intercept_[0]),open('v15/shadow.json','w'))
future['shadow_up']=m.predict_proba(future[cols])[:,1]
future[['symbol','shadow_up']].assign(frozen_utc=pd.Timestamp.now(tz='UTC').isoformat()).to_csv('v15/shadow.csv',index=False)
