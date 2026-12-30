"""Exploratory, long-only option diagnostic. Charge an illustrative fee plus proportional friction."""
from train import *
from sklearn.metrics import roc_auc_score
x=prepare()
q=x[x.type.isin(['IDO','STO']) & (x.lot>0)].copy()
q['premium']=np.log1p(q.close*q.lot)
q['matched']=q.valid & (q.lot==q.next_lot)
q['net']=(q.exit_price-q.entry)*q.lot-60-.005*(q.entry+q.exit_price)*q.lot
q['stress']=(q.exit_price-q.entry)*q.lot-120-.01*(q.entry+q.exit_price)*q.lot
tr=q.matched&(q.nextday<'2026-08-01')
te=(q.d>='2026-08-01')&(q.d<q.d.max())
cols=features('options')+['premium']
m=new().fit(matrix(q[tr],cols),q.net[tr]>0)
m.booster_.save_model(str(OUT/'net.txt'))
test=q[te].copy()
test['p']=m.predict_proba(matrix(test,cols))[:,1]
v=test[test.matched]
print('Train',sum(tr),'observations',len(v),'unmatched',len(test)-len(v),'positive',(v.net>0).mean(),'max p',test.p.max(),'AUC',roc_auc_score(v.net>0,v.p),'brier',brier_score_loss(v.net>0,v.p))
ledger=[]
for t in [.80,.55,.50]:
    signals=test[test.p>=t].sort_values(['d','p','symbol'],ascending=[True,False,True]).drop_duplicates('d').copy()
    fills=signals[signals.matched&(signals.entry*signals.lot*1.01+60<=150)]
    ledger.append(dict(threshold=t,signals=len(signals),fills=len(fills),wins=int((fills.net>0).sum()),net=fills.net.sum(),stress=fills.stress.sum()))
print(ledger)
pd.DataFrame(ledger).to_csv(OUT/'costs.csv',index=False)
