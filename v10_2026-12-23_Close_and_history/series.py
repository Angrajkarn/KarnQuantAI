import numpy as np
import pandas as pd,datetime as dt,lightgbm as lgb
x=pd.read_parquet('../plus/extra_series.parquet')
z=pd.read_parquet('saved/cash_20261223.parquet')
x=pd.concat([x[x.session==338],z[z.series!='EQ']]).sort_values(['series','symbol','session'])
g=x.groupby(['symbol','series'])
x['r']=x.c/x.o-1
x['gap']=x.o/x.prev-1
x['range']=x.h/x.l-1
x['clv']=(x.c-x.l)/(x.h-x.l+.01)
x['move']=x.c/x.vwap-1
x['activity']=np.log1p(x.trades)
x['turn']=np.log1p(x.lakhs)
x['prior']=g.r.shift()
x['target_day']=g.d.shift(-1)
x['up']=g.c.shift(-1)>g.o.shift(-1)
x['matched']=g.session.shift(-1)==x.session+1
x=x[(x.session-g.session.shift()==1)&(x.trades>=20)]
m=lgb.Booster(model_file='../direction.txt')
f=x[x.d=='2026-12-23'].copy()
f['next_session_up_score']=m.predict(f[m.feature_name()])
f['selected']=False;f['frozen_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
f[['d','symbol','series','next_session_up_score','frozen_utc','selected']].to_csv('saved/next_series.csv',index=False)
print(len(f))
