from train import *
from replay import ML
x=pd.read_parquet('reports/features.parquet')
log=pd.read_csv('reports/scores.csv',index_col='bar',parse_dates=['bar'])
for i,part in log.groupby('fold'):
    for n in ML[:-1]:
        file=Path(f'models/{i}-{n}.joblib')
        model=joblib.load(file)
        np.testing.assert_allclose(model.predict_proba(x.loc[part.index])[:,1],part[n],atol=1e-6)
        print(i,n,digest(file))
