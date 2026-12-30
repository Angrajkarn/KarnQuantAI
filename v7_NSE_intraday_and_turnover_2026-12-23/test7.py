import pandas as pd,numpy as np,duckdb
from lightgbm import LGBMClassifier
from sklearn.metrics import balanced_accuracy_score,roc_auc_score
db=duckdb.connect();db.execute("set threads=2;set memory_limit='2GB'")
a=db.execute("""select symbol,d,t,expiry,lot,o,h,l,c,v,oi from 'bars/*.parquet' where side='F' and expiry::date-d between 2 and 32 order by d,symbol,expiry,t""").df()
a['minute']=a.t.map(lambda t:t.hour*60+t.minute)
g=a.groupby(['d','symbol','expiry'])
a['move']=a.c/a.o-1
a['range']=a.h/a.l-1
a['loc']=(a.c-a.l)/(a.h-a.l+.01)
a['vol']=np.log1p(a.v/a.lot)
a['lag']=g.c.pct_change()
a['impulse']=g.vol.diff()
a['target']=g.c.shift(-1)>g.o.shift(-1)
x=a[(g.minute.diff()==1)&(g.minute.shift(-1)-a.minute==1)]
tr=x[x.d<'2024-10-28']
te=x[x.d>='2024-10-28']
assert tr.d.nunique()==8 and te.d.nunique()==3
cols='minute move range loc vol lag impulse'.split()
m=LGBMClassifier(n_estimators=40,num_leaves=12,min_child_samples=250,n_jobs=2,random_state=7,verbosity=-1)
m.fit(tr[cols],tr.target);m.booster_.save_model('minute_model.txt')
print(len(a),len(tr),len(te),te.symbol.nunique())
for name,p in [('majority',np.repeat(tr.target.mean(),len(te))),('model',m.predict_proba(te[cols])[:,1])]:
 print(name,(te.target==(p>=.5)).mean(),balanced_accuracy_score(te.target,p>=.5),roc_auc_score(te.target,p))
