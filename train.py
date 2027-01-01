import os,json,joblib
from market import *
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
def models():
    return {'Logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=350)),
    'Forest':RandomForestClassifier(n_estimators=60,max_depth=6,min_samples_leaf=60,n_jobs=2,random_state=7),
    'XGBoost':XGBClassifier(n_estimators=80,max_depth=4,learning_rate=.06,tree_method='hist',n_jobs=2,random_state=7),
    'LightGBM':LGBMClassifier(n_estimators=80,num_leaves=15,min_child_samples=80,learning_rate=.06,n_jobs=2,verbosity=-1,random_state=7),
    'CatBoost':CatBoostClassifier(iterations=80,depth=5,learning_rate=.06,thread_count=2,random_seed=7,verbose=False,allow_writing_files=False)}
def prepare():
    a=acquire()
    m,b,bad=clean(a)
    b.to_parquet('reports/bars.parquet',compression='zstd')
    x=features(b).iloc[np.flatnonzero(np.isin(np.arange(len(b))%75,np.arange(12,69,4)))].astype('float32')
    if not np.isfinite(x).all().all():raise ValueError('Non-finite features')
    x.to_parquet('reports/features.parquet')
    y=outcomes(m,x.index)
    y['win']=(y.exit/y.entry>1.002).astype(int)
    for delay in [3]:
        alt=outcomes(m,x.index,delay)
        y['delayed']=alt.exit/alt.entry-1
    y['regime']=np.select([x.ret12>.002,x.ret12<-.002],['up','down'],'flat')
    y['momentum']=(x.ret3>0).astype(int)
    y.to_parquet('reports/events.parquet')
    audit=dict(source=URL,sha256=HASH,raw=len(a),sessions=len(b)//75,excluded=[str(i.date()) for i in bad],bars=len(b),features=len(x.columns),first=str(b.index.min()),last=str(b.index.max()))
    Path('reports/audit.json').write_text(json.dumps(audit,indent=2))
    print('sessions',audit['sessions'],'features',x.shape,flush=True)
    return x,y
def fit(x,y):
    days=x.index.normalize().unique()
    assert x.index.is_unique and x.index.is_monotonic_increasing and len(days)>=150
    result=[]
    for i,days_test in enumerate(np.array_split(days[int(.6*len(days)):].to_numpy(),4),1):
        train=x.index.normalize()<days_test[0]
        test=x.index.normalize().isin(days_test)
        z=y.loc[test].copy()
        z['fold']=i
        z['train_end']=str(x.index[train][-1].date())
        for name,model in models().items():
            file=Path(f'models/{i}-{name}.joblib')
            if os.getenv('RESUME')=='1':raise ValueError('Retrain with dynamic labels in a clean working copy')
            else:
                model.fit(x.loc[train],y.win[train])
                joblib.dump(model,file.with_suffix('.tmp'))
                file.with_suffix('.tmp').replace(file)
            z[name]=model.predict_proba(x.loc[test])[:,1]
            print(i,name,round(z[name].max(),3),flush=True)
        z['Ensemble']=z[['XGBoost','LightGBM','CatBoost']].mean(axis=1)
        result.append(z)
        pd.concat(result).to_csv('reports/scores.csv',index_label='bar')
if __name__=='__main__':
    for p in ['reports','models']:Path(p).mkdir(exist_ok=True)
    fit(*prepare())
