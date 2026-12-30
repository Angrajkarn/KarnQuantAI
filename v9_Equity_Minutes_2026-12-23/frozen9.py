import duckdb,pandas as pd,numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import balanced_accuracy_score,roc_auc_score
db=duckdb.connect();db.execute("set threads=3;set memory_limit='3GB'")
a=db.execute("""select symbol as filename,ts::date d,
arg_min(o,ts) filter(where ts::time<'09:45') op,
max(h) filter(where ts::time<'09:45') hi,
min(l) filter(where ts::time<'09:45') lo,
arg_max(c,ts) filter(where ts::time<'09:45') last_,
sum(v*c) filter(where ts::time<'09:45') turnover,
arg_min(o,ts) filter(where ts::time>='09:45') entry,
arg_max(c,ts) filter(where ts::time>='09:45') exit_,
count(*) filter(where ts::time<'09:45') first_n,
count(*) filter(where ts::time>='09:45') next_n
from read_parquet('hfstage/*.parquet')
where ts::time<'10:15' group by symbol,d having first_n=30 order by d,filename""").df()
a['r']=a.last_/a.op-1;a['amp']=a.hi/a.lo-1;a['loc']=(a.last_-a.lo)/(a.hi-a.lo+.01);a['lv']=np.log1p(a.turnover)
a['rel']=a.r-a.groupby('d').r.transform('median')
a['y']=a.exit_>a.entry
tr=a[(a.d<'2023-01-01')&(a.next_n==30)]
te=a[a.d>='2023-01-01'].copy()
cols=['r','amp','loc','lv','rel']
import lightgbm as lgb
m=lgb.Booster(model_file='open9.txt')
te['score']=m.predict(te[cols]);v=te[te.next_n==30]
print(len(tr),len(te),len(v),v.d.nunique(),v.d.min(),v.d.max())
print('majority,acc,balanced,auc',(v.y==(False)).mean(),(v.y==(v.score>=.5)).mean(),balanced_accuracy_score(v.y,v.score>=.5),roc_auc_score(v.y,v.score))
