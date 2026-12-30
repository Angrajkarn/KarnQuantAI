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
a=a[a.last_.between(50,5000)].copy()
a['qty']=10000//a.last_
a['net']=(a.exit_-a.entry)*a.qty-20-.001*(a.exit_+a.entry)*a.qty
tr=a[(a.d<'2025-01-01')&(a.next_n==30)]
te=a[a.d>='2025-01-01'].copy()
assert tr.d.max()<te.d.min()
net=LGBMClassifier(n_estimators=50,learning_rate=.05,num_leaves=10,n_jobs=2,random_state=73,verbosity=-1)
net.fit(tr[cols],tr.net>0);net.booster_.save_model('net11.txt')
te['score']=net.predict_proba(te[cols])[:,1]
v=te[te.next_n==30]
print('net training,eligible,matched,days,base positive,auc,max',len(tr),len(te),len(v),v.d.nunique(),(v.net>0).mean(),roc_auc_score(v.net>0,v.score),te.score.max())
te['frozen']=lgb.Booster(model_file='net10.txt').predict(te[cols]);print('frozen auc',roc_auc_score(v.net>0,te.loc[v.index,'frozen']))
logs=[]
for rule in ['turnover','score','frozen']:
 p=te.sort_values(['d',rule,'filename'],ascending=[True,False,True]).drop_duplicates('d')
 for stress in [1,2]:
  cash=peak=15000;dd=0;profits=[]
  for row in p.itertuples():
   q=int(10000/row.last_);net=np.nan
   if row.next_n==30 and q and q*row.entry+stress*(20+.001*q*row.entry)<=cash:
    net=q*(row.exit_-row.entry)-stress*(20+.001*q*(row.exit_+row.entry));cash+=net;peak=max(peak,cash);dd=max(dd,1-cash/peak);profits.append(net)
   logs.append([rule,stress,row.d,row.filename,q,row.entry,row.exit_,net,cash])
  z=np.array(profits);print(rule,stress,len(z),(z>0).mean(),z.sum(),dd,z.mean(),z[z>0].sum()/-z[z<0].sum())
pd.DataFrame(logs,columns='rule stress date file qty entry exit pnl cash'.split()).to_csv('out/simulation.csv',index=False)
