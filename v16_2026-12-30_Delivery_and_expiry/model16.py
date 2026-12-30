import numpy as np,pandas as pd,json
from sklearn.metrics import balanced_accuracy_score,roc_auc_score
from sklearn.ensemble import HistGradientBoostingClassifier
from pathlib import Path
import joblib
out=Path('v16')
x=pd.read_parquet('local_panel16.parquet').sort_values(['symbol','session']).copy()
x['ret']=x.c/x.prev-1;x['intraday']=x.c/x.o-1;x['range']=x.h/x.l-1;x['loc']=(x.c-x.l)/(x.h-x.l+.01)
x['delivery']=x.delivered/x.vol;x['ticket']=np.log1p(x.lakhs*1e5/x.trades)
x['value']=np.log1p(x.lakhs);x['vw']=x.c/x.vwap-1
g=x.groupby('symbol')
for k in ['delivery','ticket','value','ret']:
 x[k+'_shock']=x[k]-g[k].transform(lambda s:s.shift().rolling(5).mean())
x['flow']=x.delivery_shock*x.intraday
x['qty']=10000//x.c
x['target']=x.session+1
eligible=x[(x.session-g.session.shift(5)==5)&x.c.between(50,5000)&(x.lakhs>=1000)&(x.session<x.session.max())].copy()
y=x[['symbol','session','o','c','d','prev']].rename(columns={'session':'target','o':'entry','c':'exit','d':'outcome_date','prev':'basis'})
a=eligible.merge(y,on=['symbol','target'],validate='one_to_one',how='left')
a=a[(a.basis-a.c).abs()<=.011].copy()
assert (a.d<a.outcome_date).all()
a['up']=a.exit>a.entry;a['gross']=a.qty*(a.exit-a.entry);a['cost']=20+.001*a.qty*(a.entry+a.exit);a['profit']=a.gross>a.cost
tr=a[a.outcome_date<'2025-06-01'];te=a[a.outcome_date>='2025-06-01'].copy()
print('eligible',len(eligible),sum(eligible.target>=te.target.min()),'train',len(tr),tr.outcome_date.nunique(),'test',len(te),te.target.nunique(),te.outcome_date.min(),te.outcome_date.max())
base='ret intraday range loc value value_shock ret_shock'.split()
rich=base+' delivery delivery_shock ticket ticket_shock vw flow'.split()
results=[];models={}
for k,cols in [('base',base),('flow',rich)]:
 for label in ['up','profit']:
  m=HistGradientBoostingClassifier(max_iter=60,max_leaf_nodes=9,min_samples_leaf=150,l2_regularization=5,learning_rate=.06,early_stopping=False,random_state=16).fit(tr[cols],tr[label])
  te[k+'_'+label]=m.predict_proba(te[cols])[:,1];models[k+'_'+label]=m
joblib.dump(models,out/'models.joblib',compress=3)
te['constant_up']=0.;te['constant_profit']=tr.profit.mean()
for k in ['constant','base','flow']:
 pred=te[k+'_up']>=.5
 results.append(dict(model=k,directional=float((pred==te.up).mean()),balanced=float(balanced_accuracy_score(te.up,pred)),profit_auc=float(roc_auc_score(te.profit,te[k+'_profit'])),max_score=float(te[k+'_profit'].max())))
print(results)
pd.DataFrame(results).to_csv(out/'classification.csv',index=False)
# Final trade ledger is built by check16.py using pre-outcome rankings.
te[['d','outcome_date','symbol','up','profit',*models]].to_parquet(out/'scores.parquet',index=False,compression='zstd')
