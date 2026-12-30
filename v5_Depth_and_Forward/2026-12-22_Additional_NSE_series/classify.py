import pandas as pd,numpy as np,datetime as dt
from sklearn.metrics import balanced_accuracy_score
from lightgbm import LGBMClassifier
x=pd.read_parquet('plus/extra_series.parquet').sort_values(['series','symbol','session'])
print('null delivery',x.delivered.isna().sum())
g=x.groupby(['symbol','series'])
x['r']=x.c/x.o-1
x['gap']=x.o/x.prev-1
x['range']=x.h/x.l-1
x['clv']=(x.c-x.l)/(x.h-x.l+.01)
x['move']=x.c/x.vwap-1
x['activity']=np.log1p(x.trades)
x['turn']=np.log1p(x.lakhs)
x['prior']=g.r.shift()
x['target_day']=g.d.shift(-1)
x['up']=g.c.shift(-1)>g.o.shift(-1)
x['matched']=g.session.shift(-1)==x.session+1
x=x[(x.session-g.session.shift()==1)&(x.trades>=20)]
tr=x[x.matched&(x.target_day<'2026-09-01')]
te=x[(x.d>='2026-09-01')&(x.d<'2026-12-22')]
test=te[te.matched]
assert tr.target_day.max()<test.d.min()
cols='r gap range clv move activity turn prior'.split()
m=LGBMClassifier(n_estimators=50,num_leaves=10,min_child_samples=250,learning_rate=.05,n_jobs=2,verbosity=-1,random_state=33)
m.fit(tr[cols],tr.up)
m.booster_.save_model('direction.txt')
print('train eligible scored days',len(tr),len(te),len(test),test.d.nunique())
for name,p in [('majority',np.repeat(tr.up.mean()>=.5,len(test))),('model',m.predict_proba(test[cols])[:,1]>=.5)]:
 print(name,'directional balanced',(test.up==p).mean(),balanced_accuracy_score(test.up,p))
f=x[x.d=='2026-12-22'].copy()
f['next_session_up_score']=m.predict_proba(f[cols])[:,1]
f['frozen_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
f['selected']=False
f[['d','symbol','series','next_session_up_score','frozen_utc','selected']].to_csv('plus/direction_only.csv',index=False)
print('new scores',len(f))
