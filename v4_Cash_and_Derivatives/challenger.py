"""Compare v3 cost inputs with the same model plus cash features on an internal validation window."""
from train import *
from sklearn.metrics import roc_auc_score
x=prepare()
q=x[x.type.isin(['IDO','STO'])&(x.lot>0)].copy()
q['premium']=q.close*q.lot
q['matched']=q.valid&(q.lot==q.next_lot)
q['net']=(q.exit_price-q.entry)*q.lot-60-.005*(q.exit_price+q.entry)*q.lot
q['y']=q.net>0
base='range r clv volume oi doi premium days put idx'.split()
extended=base+CASH+['relative','distance','scaled','time_value','context','rank']
metrics=[]
for a,b in [('2026-01-01','2026-08-01'),('2026-08-01','2027-01-01')]:
 tr=q[q.matched & (q.nextday<a)]
 te=q[(q.d>=a)&(q.d<b)&(q.d<q.d.max())].copy()
 for name,cols in [('v3',base),('cash_added',extended)]:
    M=LGBMClassifier(n_estimators=70,num_leaves=12,learning_rate=.05,n_jobs=2,random_state=17,verbosity=-1)
    M.fit(tr[cols],tr.y)
    te[name]=M.predict_proba(te[cols])[:,1]
    v=te[te.matched&(te.nextday<b)]
    metrics.append(dict(start=a,model=name,n=len(v),auc=roc_auc_score(v.y,v[name]),brier=brier_score_loss(v.y,v[name]),max_score=te[name].max()))
    if a=='2026-08-01':M.booster_.save_model(str(OUT/(name+'-cost.txt')))
 if a=='2026-08-01':
    for threshold in [.8,.55,.5]:
        chosen=te[te.cash_added>=threshold].sort_values(['d','cash_added','symbol'],ascending=[True,False,True]).drop_duplicates('d')
        risk=chosen.entry*chosen.lot*1.01+60
        print(threshold,len(chosen),sum(chosen.matched & (risk<=150)))
print(pd.DataFrame(metrics))
pd.DataFrame(metrics).to_csv(OUT/'cost_comparison.csv',index=False)
