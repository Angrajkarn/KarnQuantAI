"""Secondary exploratory study. Positive net premium after simplified costs, not a direction proxy."""
import numpy as np,pandas as pd,joblib
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score,balanced_accuracy_score
q=pd.read_parquet('results/selected.parquet')
q=q[q.type.isin(['IDO','STO'])&(q.lot>0)].copy()
q['valid']=(q.lot==q.next_lot)&q.entry.gt(0)&q.exit_price.gt(0)&(q.nextday-q.d).dt.days.between(1,4)
q['net']=(q.exit_price-q.entry)*q.lot-60-.005*(q.entry+q.exit_price)*q.lot
q['target']=q.net>0
q['range']=q.high/q.low-1
q['move']=q.close/q.open-1
q['premium']=q.close*q.lot
q['days']=(q.expiry-q.d).dt.days
q['put']=(q.side=='PE').astype(int)
q['clv']=(q.close-q.low)/(q.high-q.low+1e-8)
q['idx']=(q.type=='IDO').astype(int)
cols='range move clv volume oi doi premium days put idx'.split()
train=q[q.valid & (q.nextday<'2026-08-01')]
test=q[(q.d>='2026-08-01')&(q.d<q.d.max())].copy()
model=LGBMClassifier(n_estimators=70,num_leaves=12,learning_rate=.05,n_jobs=2,random_state=17,verbosity=-1)
model.fit(train[cols],train.target)
joblib.dump((model,cols),'results/net.joblib')
test['p']=model.predict_proba(test[cols])[:,1]
v=test[test.valid]
print('training',len(train),'test',len(v),'unscored',len(test)-len(v),'positive fraction',v.target.mean(),'AUC',roc_auc_score(v.target,v.p),'balanced acc',balanced_accuracy_score(v.target,v.p>=.5),'highest p',v.p.max())
for t in [.8,.55,.5]:
    # Rank before matching future fills. Full-premium risk check at next open.
    candidates=test[test.p>=t].sort_values(['d','p','symbol'],ascending=[True,False,True]).drop_duplicates('d')
    fills=candidates[candidates.valid&(candidates.entry*candidates.lot*1.01+60<=150)]
    print('threshold',t,'selected days',len(candidates),'fills within planned risk',len(fills),'winners',int(fills.target.sum()),'net',fills.net.sum())
test[['d','symbol','expiry','side','strike','p','target','valid','net']].to_parquet('results/net-test.parquet',index=False)
