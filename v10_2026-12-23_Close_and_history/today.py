import pandas as pd,numpy as np,lightgbm as lgb,datetime as dt
from sklearn.metrics import balanced_accuracy_score,roc_auc_score,brier_score_loss
from pathlib import Path
d=pd.Timestamp('2026-12-23')
raw=pd.read_csv('sec_bhavdata_full_23122026.csv',skipinitialspace=True,keep_default_na=False)
assert pd.to_datetime(raw.DATE1.str.strip(),format='%d-%b-%Y').eq(d).all()
b=raw[['SYMBOL','SERIES','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY','NO_OF_TRADES','DELIV_QTY','DELIV_PER','TURNOVER_LACS','AVG_PRICE','PREV_CLOSE']].copy()
b.columns='symbol series o h l c vol trades delivered pct lakhs vwap prev'.split()
b.symbol=b.symbol.str.strip();b.series=b.series.str.strip()
b=b[b.series.isin(['EQ','SM','ST','BE','BZ','SZ'])].copy()
for col in b.columns[2:]:b[col]=pd.to_numeric(b[col],errors='coerce')
b['d']=d;b['session']=339
assert not b.duplicated(['symbol','series']).any()
clean=b[(b.l>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&(b.vol>=b.trades)&(b.trades>0)&(b.lakhs>0)&(b.prev>0)&b.vwap.between(b.l-.01,b.h+.01)].copy()
deliv=clean.delivered.between(0,clean.vol)&((100*clean.delivered/clean.vol-clean.pct).abs()<=.011)
clean.loc[~deliv,'delivered']=np.nan
clean.drop(columns=['pct']).to_parquet('saved/cash_20261223.parquet',compression='zstd',index=False)
idx=pd.read_csv('ind_close_all_23122026.csv')
assert pd.to_datetime(idx['Index Date'],format='%d-%m-%Y').eq(d).all() and idx['Index Name'].is_unique
for k in ['Closing Index Value','High Index Value','Low Index Value']:idx[k]=pd.to_numeric(idx[k],errors='coerce')
v=idx[(idx['Closing Index Value']>0)&(idx['High Index Value']>=idx['Low Index Value'])&(idx['Low Index Value']>0)]
v.to_csv('saved/indices_20261223.csv',index=False)
print(len(b),len(clean),clean.series.value_counts().to_dict(),deliv.sum(),len(idx),len(v))
logs=[]
for file in ['../out/forecast_EQ.csv','../plus/direction_only.csv']:
 a=pd.read_csv(file)
 assert pd.to_datetime(a.frozen_utc,utc=True).max()<pd.Timestamp('2026-12-23 03:45:00Z')
 eq='shares' in a
 if eq:a['series']='EQ'
 assert not a['qualified' if eq else 'selected'].any()
 y=a.merge(clean[['symbol','series','o','c']],on=['symbol','series'],how='left',validate='one_to_one')
 logs.append(y)
 z=y[y.o.notna()];up=z.c>z.o
 print(file,len(a),len(z),'always non-up',1-up.mean())
 for col in (['price_up','enhanced_up'] if eq else ['next_session_up_score']):
  print(col,((z[col]>=.5)==up).mean(),balanced_accuracy_score(up,z[col]>=.5),roc_auc_score(up,z[col]))
 if eq:
  pos=(z.c-z.o)*z.shares>20+.001*(z.o+z.c)*z.shares
  for col in ['price_profit','enhanced_profit']:print(col,pos.mean(),roc_auc_score(pos,z[col]),brier_score_loss(pos,z[col]))
pd.concat(logs).to_csv('saved/reconciled.csv',index=False)
x=pd.read_parquet('../panel.parquet')
assert x.d.max()==d-pd.Timedelta(days=1) and x.session.max()==338
x=pd.concat([x[x.session>=330],clean[(clean.series=='EQ')&clean.delivered.notna()]],ignore_index=True).sort_values(['symbol','session'])
g=x.groupby('symbol')
x['ret']=x.c/x.prev-1
x['intraday']=x.c/x.o-1
x['amplitude']=x.h/x.l-1
x['location']=(x.c-x.l)/(x.h-x.l+.01)
x['delivery']=x.delivered/x.vol
x['value']=np.log1p(x.lakhs*1e5/x.trades)
x['vw']=x.c/x.vwap-1
for a in ['vol','ret','delivery','trades']:
 avg=g[a].transform(lambda v:v.rolling(10).mean())
 x[a+'_dev']=x[a]-avg if a in ('delivery','ret') else x[a]/avg-1
x['volatility']=g.ret.transform(lambda v:v.rolling(10).std())
x['shares']=10000//x.c
x=x[(x.d==d)&(x.session-g.session.shift(9)==9)&(x.lakhs>=1000)&x.c.between(50,5000)].copy()
for k in ['price_up','enhanced_up','price_profit','enhanced_profit']:
 m=lgb.Booster(model_file='../'+k+'.txt');x[k]=m.predict(x[m.feature_name()])
x=x.sort_values(['enhanced_profit','symbol'],ascending=[False,True]);x['rank']=np.arange(1,len(x)+1);x['qualified']=(x['rank']==1)&(x.enhanced_profit>=.8);x['frozen_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
x['d symbol shares price_up enhanced_up price_profit enhanced_profit rank qualified frozen_utc'.split()].to_csv('saved/next_EQ.csv',index=False)
print('next',len(x),x.enhanced_profit.max(),x.qualified.sum())
