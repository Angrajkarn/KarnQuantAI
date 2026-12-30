import pandas as pd,numpy as np,hashlib,glob,zipfile
from sklearn.metrics import roc_auc_score,brier_score_loss,balanced_accuracy_score
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
d=pd.Timestamp('2026-12-23')
f=glob.glob('BhavCopy*zip')[0]
assert sha(f) not in set(pd.read_csv('v3audit.csv').sha256)
with zipfile.ZipFile(f) as z:assert len(z.namelist())==1 and z.testzip() is None and '20261223' in z.namelist()[0]
a=pd.read_csv(f,low_memory=False)
assert a.TradDt.eq('2026-12-23').all() and a.BizDt.eq('2026-12-23').all() and a.Sgmt.eq('FO').all() and a.Src.eq('NSE').all()
assert a.FinInstrmId.is_unique and a.XpryDt.eq(a.FininstrmActlXpryDt).all()
b=a[['TckrSymb','FinInstrmTp','XpryDt','StrkPric','OptnTp','FinInstrmId','NewBrdLotQty','OpnPric','HghPric','LwPric','ClsPric','TtlTradgVol','OpnIntrst','ChngInOpnIntrst']].copy()
b.columns='symbol type expiry strike side id lot open high low close volume oi doi'.split()
b['d']=d;b.strike=b.strike.fillna(0);b.side=b.side.fillna('');b.expiry=pd.to_datetime(b.expiry)
key=['symbol','type','expiry','strike','side']
assert not b.duplicated(key).any() and b.expiry.ge(d).all() and b.lot.gt(0).all()
assert ((b.type.isin(['IDO','STO'])&b.side.isin(['CE','PE'])&b.strike.gt(0))|(b.type.isin(['IDF','STF'])&b.side.eq('')&b.strike.eq(0))).all()
v=b[(b.volume>0)&(b.low>0)&b.open.between(b.low,b.high)&b.close.between(b.low,b.high)&b.oi.ge(0)&b.doi.notna()].copy()
print(len(b),len(v),v.type.value_counts().to_dict())
v.to_parquet('out/fo_20261223.parquet',compression='zstd',index=False)
p=glob.glob('v5prospective*')[0]
assert sha(p) in open('v5SHA256SUMS.txt').read()
x=pd.read_csv(p,parse_dates=['expiry','d'])
assert x.d.eq(d-pd.Timedelta(days=1)).all() and not x.selected.any() and pd.to_datetime(x.frozen_utc,utc=True).max()<pd.Timestamp('2026-12-23 03:45Z')
t=x.merge(v[key+['lot','id','open','close']],on=key+['lot','id'],how='left',validate='one_to_one')
t['outcome_date']=d
t['hypothetical_net']=(t.close-t.open)*t.lot-60-.005*(t.close+t.open)*t.lot
t.to_csv('out/options_check.csv',index=False)
q=t[t.open.notna()];y=q.hypothetical_net>0
print('options eligible matched positive_count positive_fraction non_positive_baseline balanced auc brier',len(t),len(q),y.sum(),y.mean(),1-y.mean(),balanced_accuracy_score(y,q.net_score>=.5),roc_auc_score(y,q.net_score),brier_score_loss(y,q.net_score))
print('top',q.iloc[0][['symbol','net_score','hypothetical_net']].to_dict())
print('missing',t[t.open.isna()].symbol.tolist()[:20])
rows=[]
for name in ['oi','vol']:
 path=glob.glob('fao_participant_'+name+'*')[0]
 assert 'Dec 23, 2026' in open(path).readline()
 y=pd.read_csv(path,index_col=0,skiprows=1);y.index=y.index.str.strip();y.columns=y.columns.str.strip()
 assert list(y.index)==['Client','DII','FII','Pro','TOTAL'] and y.shape==(5,14) and y.ge(0).all().all() and y.mod(1).eq(0).all().all()
 for c in y.columns:
  if not c.endswith(' Long'):continue
  s=c.replace(' Long',' Short')
  if y[c].iloc[:4].sum()!=y[c].iloc[4] or y[s].iloc[:4].sum()!=y[s].iloc[4] or y[s].iloc[4]!=y[c].iloc[4]:print('rejected',name,c);continue
  for who in y.index[:4]:rows.append([d,name,c[:-5],who,y.at[who,c],y.at[who,s]])
z=pd.DataFrame(rows,columns='date metric product participant long_contracts short_contracts'.split());assert not z.duplicated(list(z.columns[:4])).any()
print(z.metric.value_counts())
z.to_csv('out/participants.csv',index=False)
