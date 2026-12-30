"""Exploratory overlapping forecast labels only. No trade simulation on overlapping horizons."""
from market import *
from lightgbm import LGBMClassifier
from sklearn.metrics import log_loss,balanced_accuracy_score
from sklearn.isotonic import IsotonicRegression
def run():
    m,_,_=clean(acquire())
    x=pd.read_parquet('reports/features.parquet')
    z=pd.read_csv('reports/scores.csv',index_col='bar',parse_dates=['bar'])
    results=[]
    for h in [5,15,30,60]:
        k=m.index.get_indexer(x.index)+6
        ok=(k%375+h<=375)
        returns=m.close.values[k[ok]+h-1]/m.open.values[k[ok]]-1
        X=x.loc[ok]
        label=pd.Series(np.select([returns<-.002,returns>.002],[0,2],1),index=X.index)
        days=X.index.normalize()
        for fold,g in z.groupby('fold'):
            prev=days[days<g.index.min().normalize()].unique()
            split=prev[int(len(prev)*.85)]
            tr=days<split
            cal=(days>=split)&(days<g.index.min().normalize())
            te=X.index.isin(g.index)
            model=LGBMClassifier(n_estimators=40,num_leaves=10,verbosity=-1,n_jobs=2,random_state=9)
            model.fit(X.loc[tr],label[tr])
            pc=model.predict_proba(X.loc[cal])
            raw=model.predict_proba(X.loc[te])
            adjusted=np.column_stack([IsotonicRegression(out_of_bounds='clip').fit(pc[:,j],(label[cal]==j).astype(float)).predict(raw[:,j]) for j in range(3)])
            adjusted=np.maximum(adjusted,1e-5)
            adjusted/=adjusted.sum(1,keepdims=True)
            base=np.tile(label[tr].value_counts(normalize=True).sort_index().values,(te.sum(),1))
            results.append(dict(horizon=h,fold=fold,n=int(te.sum()),base_loss=log_loss(label[te],base),
              raw_loss=log_loss(label[te],raw),calibrated_loss=log_loss(label[te],adjusted),
              balanced_accuracy=balanced_accuracy_score(label[te],adjusted.argmax(1))))
            print(results[-1],flush=True)
    pd.DataFrame(results).to_csv('reports/horizons.csv',index=False)
if __name__=='__main__':run()
