import time,json,joblib
from features import prepare,OUT
import numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score,balanced_accuracy_score,log_loss,brier_score_loss
from lightgbm import LGBMClassifier
BASE='days dow idx r range clv activity oi_delta turn context rank'.split()
CASH='intraday amplitude r1 r5 r20 vshock sigma tr20'.split()
def features(group):
    return BASE+CASH+(['put','relative','distance','scaled','time_value'] if group=='options' else ['basis'])
def new():
    return LGBMClassifier(n_estimators=48,num_leaves=11,max_bin=63,learning_rate=.07,min_child_samples=200,reg_lambda=3,n_jobs=2,force_col_wise=True,random_state=77,verbosity=-1)
def matrix(x,cols):
    return x[cols].replace([np.inf,-np.inf],np.nan).clip(-25,25).astype('float32')
def main():
    start=time.perf_counter();x=prepare();prep=time.perf_counter()-start
    rows=[];preds=[];fits=0
    for group,mask in [('futures',x.type.isin(['IDF','STF'])),('options',x.type.isin(['IDO','STO']))]:
        g=x[mask].reset_index(drop=True)
        cols=features(group);X=matrix(g,cols)
        for a,b in [('2024-01-01','2025-01-01'),('2025-01-01','2026-01-01'),('2026-01-01','2026-08-01'),('2026-08-01','2027-01-01')]:
            tr=(g.nextday<a)&g.valid
            te=(g.d>=a)&(g.nextday<b)&g.valid
            assert g.nextday[tr].max()<g.d[te].min()
            t=time.perf_counter();model=new().fit(X[tr],g.up[tr])
            p=model.predict_proba(X[te])[:,1];fits+=time.perf_counter()-t
            y=g.up[te].values
            row=dict(group=group,block=a,n=len(p),train=int(tr.sum()),auc=roc_auc_score(y,p),accuracy=(y==(p>=.5)).mean(),balanced=balanced_accuracy_score(y,p>=.5),brier=brier_score_loss(y,p),logloss=log_loss(y,p),high=int(((p>=.8)|(p<=.2)).sum()))
            print(row,flush=True);rows.append(row)
            test=g.loc[te,['d','symbol','type','expiry','strike','side','up']].copy()
            test['group']=group;test['block']=a;test['v4']=p;preds.append(test)
        model.booster_.save_model(str(OUT/(group+'.txt')))
        pd.Series(model.booster_.feature_importance(importance_type='gain'),index=cols).sort_values(ascending=False).to_csv(OUT/(group+'-gain.csv'))
    perf=dict(features_seconds=prep,fit_predict_seconds=fits,elapsed=time.perf_counter()-start)
    pd.DataFrame(rows).to_csv(OUT/'metrics.csv',index=False)
    pd.concat(preds).to_parquet(OUT/'predictions.parquet',index=False)
    perf['including_export']=time.perf_counter()-start
    print(perf)
    (OUT/'time.json').write_text(json.dumps(perf))
if __name__=='__main__':main()
