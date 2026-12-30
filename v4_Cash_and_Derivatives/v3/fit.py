"""Point-in-time ranking then next-session alignment. No transactions."""
from pathlib import Path
import pandas as pd,numpy as np,json,joblib
from sklearn.metrics import roc_auc_score,balanced_accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from lightgbm import LGBMClassifier
import duckdb
root=Path('results');root.mkdir(exist_ok=True)
def build():
    con=duckdb.connect(config={'threads':3,'memory_limit':'2200MB'})
    # Rank on the signal day. The left join preserves unobserved outcomes.
    sql="""with active as (
    select * from read_parquet('months/*.parquet',union_by_name=True) where volume>=100 and datediff('day',d,expiry) between 3 and 45
    qualify row_number() over(partition by d,symbol,type,side order by volume desc,expiry,strike)=1),
    cal as (select d, lead(d) over(order by d) as nextday from (select distinct d from active)),
    joined as (select a.*,c.nextday,b.open as entry,b.close as exit_price,b.lot as next_lot
    from active a join cal c using (d) left join read_parquet('months/*.parquet',union_by_name=True) b
    on b.d=c.nextday and b.symbol=a.symbol and b.type=a.type and b.side=a.side and b.expiry=a.expiry and b.strike=a.strike)
    select * from joined order by d,symbol,type,side"""
    a=con.execute(sql).df()
    con.close()
    a.to_parquet(root/'selected.parquet',index=False)
    return a
def main():
    a=build()
    assert not a.duplicated(['d','type','symbol','side']).any()
    a['r']=a.close/a.open-1
    a['range']=a.high/a.low-1
    a['clv']=(a.close-a.low)/(a.high-a.low+1e-6)
    a['activity']=np.log1p(a.volume)
    a['outstanding']=np.log1p(a.oi.clip(lower=0))
    a['change']=a.doi/(1+a.oi.abs())
    a['days']=(a.expiry-a.d).dt.days
    a['dow']=a.d.dt.weekday
    a['put']=(a.side=='PE').astype(float)
    a['index']=a.type.str.startswith('I').astype(float)
    a['breadth']=a.groupby(['d','type','side']).r.transform('median')
    a['rank']=a.groupby(['d','type','side']).r.rank(pct=True)
    a['valid']=(a.nextday-a.d).dt.days.between(1,4)&(a.entry>0)&(a.exit_price>0)
    features='r range clv activity outstanding change days dow put index breadth rank'.split()
    a[features]=a[features].replace([np.inf,-np.inf],np.nan).fillna(0).clip(-25,25)
    scores=[];future=[];logs=[]
    for group,sub in [('futures',a[a.type.isin(['IDF','STF'])]),('options',a[a.type.isin(['IDO','STO'])])]:
        # Only earlier, completed outcomes enter training. Final late-2026 block is evaluated once.
        blocks=[('2024-01-01','2025-01-01'),('2025-01-01','2026-01-01'),('2026-01-01','2026-08-01'),('2026-08-01','2027-01-01')]
        blocks.extend((f'{y}-01-01',f'{y+1}-01-01') for y in range(2027,a.d.max().year+1))
        for start,end in blocks:
            train=sub[sub.valid&(sub.nextday<start)]
            period=sub[(sub.d>=start)&(sub.d<end)]
            test=period[period.valid & (period.nextday<end)].copy()
            tr=train.exit_price>train.entry
            y=test.exit_price>test.entry
            test['actual']=y
            test['group']=group
            test['block']=start
            test['majority']=float(tr.mean())
            latest=period[period.d==a.d.max()].copy()
            for name,model in [('linear',make_pipeline(StandardScaler(),LogisticRegression(max_iter=220))),('trees',LGBMClassifier(n_estimators=70,learning_rate=.05,num_leaves=12,min_child_samples=150,n_jobs=2,random_state=17,verbosity=-1))]:
                model.fit(train[features],tr)
                test[name]=model.predict_proba(test[features])[:,1]
                if len(latest):
                    latest[name]=model.predict_proba(latest[features])[:,1]
                    joblib.dump((model,features),root/(group+'-'+name+'.joblib'))
            test['ensemble']=(test.linear+test.trees)/2
            if len(latest):
                latest['ensemble']=(latest.linear+latest.trees)/2
                future.append(latest[['d','type','symbol','expiry','side','strike','ensemble']])
            for name in ['majority','linear','trees','ensemble']:
                p=test[name];pred=p>=.5
                high=(p>=.8)|(p<=.2)
                scores.append(dict(group=group,block=start,model=name,train=len(train),evaluated=len(test),unscored=len(period)-len(test),accuracy=(pred==y).mean(),balanced=balanced_accuracy_score(y,pred),auc=roc_auc_score(y,p),confident=int(high.sum()),confident_accuracy=(pred[high]==y[high]).mean()))
            logs.append(test[['d','nextday','group','block','symbol','expiry','side','strike','entry','exit_price','lot','next_lot','actual','ensemble']])
            print(scores[-1],flush=True)
    pd.DataFrame(scores).to_csv(root/'metrics.csv',index=False)
    pd.concat(logs).to_parquet(root/'heldout.parquet',index=False)
    pd.concat(future).to_csv(root/'retrospective_unscored.csv',index=False)
if __name__=='__main__':main()
