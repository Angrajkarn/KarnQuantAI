import pandas as pd,numpy as np,glob,io,zipfile
from pathlib import Path
a=pd.read_parquet('v2Futures-EOD.parquet')
a=a[a.TIMESTAMP>='2006-12-23'].copy()
a=a[['INSTRUMENT','SYMBOL','EXPIRY_DT','OPEN','HIGH','LOW','CLOSE','CONTRACTS','TIMESTAMP']]
a.columns='type symbol expiry o h l c vol d'.split()
print(a.type.value_counts(),a.d.min(),a.d.max(),flush=True)
a['type']=a.type.map({'FUTIDX':'IDF','FUTSTK':'STF'})
a=a[a.type.notna()&(a.expiry>=a.d)&(a.vol>0)&(a.l>0)&a.o.between(a.l,a.h)&a.c.between(a.l,a.h)&~a.duplicated(['d','symbol','type','expiry'],False)]
a.to_parquet('oldf.parquet',index=False)
cal=pd.DataFrame(index=pd.DatetimeIndex([]))
def count(x,k):cal[k]=x.groupby('d').size()
idx=pd.read_csv(zipfile.ZipFile('sudalairajkumar.zip').open('NIFTY 50.csv'),parse_dates=['Date'])
new=pd.read_csv(zipfile.ZipFile('pawanmali.zip').open('nifty_index_daily.csv'),parse_dates=['date'])
dates=set(idx.Date)|set(new.date)
cal=pd.DataFrame(index=sorted(d for d in dates if d>=pd.Timestamp('2006-12-23')))
cal['index_ref']=1
cal=cal.reindex(cal.index.union(a.d.unique()))
count(a,'F')
for name in sorted(glob.glob('v3NSE*zip'))+['lastfo_20261222.parquet']:
 z=zipfile.ZipFile(name) if name.endswith('.zip') else None
 for f in (z.namelist() if z else [name]):
  x=pd.read_parquet(io.BytesIO(z.read(f)) if z else f).rename(columns={'open':'o','close':'c','high':'h','low':'l','volume':'vol'})
  assert not x.duplicated(['symbol','d','type','expiry','side','strike']).any()
  assert (x.expiry>=x.d).all()
  for group,t in x.groupby(x.type.str[-1]):
   if group=='O':t=t[t.side.isin(['CE','PE'])&(t.strike>0)]
   for m,g in t.groupby(t.d.dt.strftime('%Y%m')):
    g.to_parquet('latest'+group+m+'.parquet' if z else 'latest'+group+'last.parquet',index=False)
   v=t.groupby('d').size()
   cal=cal.reindex(cal.index.union(v.index))
   cal.loc[v.index,group]=v
eq=pd.concat([pd.read_parquet(p,columns=['d','symbol']) for p in sorted(glob.glob('equity*.parquet'))+['../v4NSE-cash.parquet','../preveq_20261222.parquet']])
assert not eq.duplicated(['d','symbol']).any()
cal=cal.reindex(cal.index.union(eq.d.unique()))
count(eq,'E')
cal.sort_index().to_csv('cal.csv',index_label='d')
print(cal.count(),cal.sum());print(cal[cal.E.isna()].index[:15])
