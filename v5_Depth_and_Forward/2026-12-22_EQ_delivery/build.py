from pathlib import Path
import pandas as pd,numpy as np,hashlib
from fetch import url
out=Path('out')
days=pd.DatetimeIndex(pd.to_datetime(pd.read_csv('v3audit.csv').day,format='%Y%m%d')).union([pd.Timestamp('2026-12-22')])
days=days[days>='2025-08-01'].sort_values()
assert days.is_unique
known=pd.read_csv('v4sources.csv').set_index('date').sha256.to_dict()
known['2026-12-22']='255c7e05af23923a4f6393d24a50a2feded2128254a5af5042caac713a5d9c5b'
rows=[];audit=[];used=set()
for i,d in enumerate(days):
 key=str(d.date());p=Path('raw/'+key+'.csv')
 r=dict(date=key,url=url(d),status='missing');audit.append(r)
 if not p.exists():continue
 h=hashlib.sha256(p.read_bytes()).hexdigest();r.update(sha256=h)
 if h in used or known.get(key,h)!=h:r['status']='hash conflict';continue
 try:
  a=pd.read_csv(p,skipinitialspace=True,keep_default_na=False)
  if not pd.to_datetime(a.DATE1.str.strip(),format='%d-%b-%Y').eq(d).all():r['status']='date mismatch';continue
 except Exception:r['status']='unreadable';continue
 a=a[a.SERIES.str.strip()=='EQ'].copy()
 b=a[['SYMBOL','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY','NO_OF_TRADES','DELIV_QTY','DELIV_PER','TURNOVER_LACS','AVG_PRICE','PREV_CLOSE']].copy()
 b.columns='symbol o h l c vol trades delivered pct lakhs vwap prev'.split()
 b.symbol=b.symbol.str.strip()
 for col in b.columns[1:]:b[col]=pd.to_numeric(b[col],errors='coerce')
 ok=(~b.symbol.duplicated(False))&b.symbol.ne('')&(b.l>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&(b.vol>=b.trades)&(b.trades>0)&(b.lakhs>0)&(b.prev>0)&b.vwap.between(b.l-.01,b.h+.01)&b.delivered.between(0,b.vol)&((100*b.delivered/b.vol-b.pct).abs()<=.011)
 b=b[ok].copy()
 if not len(b):r['status']='empty';continue
 b['d']=d;b['session']=i
 used.add(h);rows.append(b);r.update(status='verified',eq=len(a),accepted=len(b))
pd.DataFrame(audit).to_csv(out/'sessions.csv',index=False)
x=pd.concat(rows,ignore_index=True)
k=['symbol','d'];base=pd.concat([pd.read_parquet(f) for f in ('v4NSE-cash.parquet','preveq_20261222.parquet')])
base=base[base.d>=days[0]]
j=x.merge(base,on=k,how='left',validate='one_to_one',suffixes=('','_old'))
new=j.vol_old.isna()
same=np.logical_and.reduce([(j[c]-j[c+'_old']).abs()<=.00001 for c in ['o','h','l','c','vol']])
print('verified',len(rows),'of',len(days),'observations',len(j),'new bars',new.sum(),'existing matched',same.sum(),'excluded conflicts',(~new&~same).sum())
j.loc[new,list(base.columns)].to_parquet(out/'missing_EQ.parquet',index=False,compression='zstd')
x=j.loc[new|same,x.columns].copy()
x[k+['trades','delivered','lakhs','vwap','prev']].to_parquet(out/'delivery.parquet',index=False,compression='zstd')
print('features',len(x),x.symbol.nunique(),x.d.min(),x.d.max())
x.to_parquet('panel.parquet',index=False)
