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
a=day('v12cash_20261224.parquet');b=day('v14/cash_20261228.parquet')
a=features(a);a['target']='2026-12-28';test=join(a,b)
future=features(b)
print(len(train),len(dates),len(test),len(a),test.up.mean(),len(future))
params={}
for k,cols in [('price',['ret','loc','range','activity']),('breadth',['ret','loc','range','activity','breadth','interaction'])]:
 for label in ['up','profit']:
  key=k+'_'+label
  m=LogisticRegression(C=1,max_iter=500).fit(train[cols],train[label])
  for t in [test,future]:t[key]=m.predict_proba(t[cols])[:,1]
  params[key]=dict(columns=cols,coef=m.coef_[0].tolist(),intercept=m.intercept_[0])
 p=test[k+'_up']>=.5
 print(k,(p==test.up).mean(),balanced_accuracy_score(test.up,p),test[k+'_profit'].max(),future[k+'_profit'].max())
json.dump(params,open('v14/fit.json','w'))
for frame,name in [(test,'evaluation'),(future,'next_EQ')]:
 frame=frame.sort_values(['breadth_profit','symbol'],ascending=[False,True])
 frame['selected']=(np.arange(len(frame))==0)&(frame.breadth_profit>=.8)
 frame['recorded_utc']=pd.Timestamp.now(tz='UTC').isoformat()
 frame[['symbol','qty',*params,'selected','recorded_utc']+(['up','profit'] if name=='evaluation' else [])].to_csv('v14/'+name+'.csv',index=False)
