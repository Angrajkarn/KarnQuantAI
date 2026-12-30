from pathlib import Path
import numpy as np,pandas as pd,hashlib,lightgbm as lgb,json,datetime as dt
from sklearn.metrics import balanced_accuracy_score,roc_auc_score
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
out=Path('out')
d=pd.Timestamp('2026-12-22')
a=pd.read_csv('prior/audit.csv');old=pd.read_csv('old/sources.csv')
assert str(a.day.max())=='20261221' and old.date.max()=='2026-12-21'
f=next(Path('.').glob('BhavCopy*'));c=next(Path('.').glob('sec_bhav*'));ix=next(Path('.').glob('ind_close*'))
assert sha(f) not in set(a.sha256) and sha(c) not in set(old.sha256)
fo=pd.read_csv(f,low_memory=False)
assert fo.TradDt.eq(str(d.date())).all() and fo.BizDt.eq(str(d.date())).all() and fo.Sgmt.eq('FO').all() and fo.Src.eq('NSE').all()
assert fo.FinInstrmId.is_unique and fo.XpryDt.eq(fo.FininstrmActlXpryDt).all()
z=fo[['FinInstrmTp','TckrSymb','XpryDt','StrkPric','OptnTp','OpnPric','HghPric','LwPric','ClsPric','TtlTradgVol','OpnIntrst','ChngInOpnIntrst','NewBrdLotQty','FinInstrmId']].copy()
z.columns='type symbol expiry strike side open high low close volume oi doi lot id'.split()
z['d']=d;z.expiry=pd.to_datetime(z.expiry);z.strike=z.strike.fillna(0);z.side=z.side.fillna('')
keys=['symbol','type','strike','side','expiry']
assert not z.duplicated(keys).any()
isopt=z.type.isin(['IDO','STO'])
assert (z.lot>0).all() and (z.expiry>=d).all() and (z.strike[isopt]>0).all() and z.side[isopt].isin(['CE','PE']).all()
assert z.type[~isopt].isin(['IDF','STF']).all() and z.strike[~isopt].eq(0).all() and z.side[~isopt].eq('').all()
def ok(x):
 return (x.l>0)&(x.o>=x.l)&(x.o<=x.h)&(x.c>=x.l)&(x.c<=x.h)&(x.vol>0)
valid=ok(z.rename(columns={'open':'o','high':'h','low':'l','close':'c','volume':'vol'}))
print('FO',len(z),'positive volume',(z.volume>0).sum(),'OHLC clean',sum(valid))
print('invalid close examples',z[(z.volume>0)&~valid].head(3))
z=z[valid].copy()
z.to_parquet(out/'fo_20261222.parquet',index=False,compression='zstd')
cash=pd.read_csv(c,skipinitialspace=True,low_memory=False)
assert pd.to_datetime(cash.DATE1.str.strip(),format='%d-%b-%Y').eq(d).all()
eq=cash[cash.SERIES.str.strip()=='EQ'][['SYMBOL','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY']].copy()
eq.columns='symbol o h l c vol'.split();eq.symbol=eq.symbol.str.strip();eq['d']=d
assert eq.symbol.is_unique
eq=eq[ok(eq)]
eq.to_parquet(out/'eq_20261222.parquet',index=False,compression='zstd')
ind=pd.read_csv(ix);assert ind['Index Name'].is_unique and pd.to_datetime(ind['Index Date'],format='%d-%m-%Y').eq(d).all()
ind=ind[(ind['Closing Index Value']>0)&(ind['High Index Value']>=ind['Low Index Value'])]
ind.to_csv(out/'indices_20261222.csv',index=False)
print('new',len(eq),len(ind),z.type.value_counts().to_dict())
p=pd.read_csv('prior/results/retrospective_unscored.csv',keep_default_na=False,parse_dates=['expiry','d'])
p=p.merge(z[keys+['open','close']],on=keys,how='left',validate='one_to_one')
for k,g in p.groupby(p.type.str[-1]):
 v=g.dropna(subset=['open','close']);y=v.close>v.open
 print('retrospective',k,len(g),len(v),'majority',(y if k=='F' else ~y).mean(),'up',y.mean(),'accuracy',((v.ensemble>=.5)==y).mean(),'balanced',balanced_accuracy_score(y,v.ensemble>=.5),'auc',roc_auc_score(y,v.ensemble))
p.to_csv(out/'retro_check_20261222.csv',index=False)
x=z[(z.volume>=100)&(z.expiry-d).dt.days.between(3,45)].copy()
x=x.sort_values(['volume','expiry','strike'],ascending=[False,True,True]).drop_duplicates(['type','symbol','side'])
x['days']=(x.expiry-d).dt.days
x['put']=(x.side=='PE').astype(int)
x['idx']=x.type.str.startswith('I').astype(int)
x['r']=x.close/x.open-1
x['range']=x.high/x.low-1
x['clv']=(x.close-x.low)/(x.high-x.low+1e-6)
x['premium']=x.close*x.lot
x=x[x.type.isin(['IDO','STO'])].copy()
m=lgb.Booster(model_file='rerun/v3-cost.txt')
assert sha('rerun/v3-cost.txt')==sha('old/output/v3-cost.txt')
x['net_score']=m.predict(x[m.feature_name()],num_threads=2)
x=x.sort_values(['net_score','symbol','type','side','strike'],ascending=[False,True,True,True,True])
x['selected']=False
if x.net_score.max()>=.8:x.iloc[0,x.columns.get_loc('selected')]=True
x['target']='next verified NSE session open to close'
x['frozen_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
x[keys+['d','id','lot','net_score','selected','target','frozen_utc']].to_csv(out/'prospective_20261222.csv',index=False)
print('forward',len(x),x.net_score.max(),x.selected.sum())
for name in [f,c,ix,Path('rerun/v3-cost.txt')]:print(name,sha(name))
