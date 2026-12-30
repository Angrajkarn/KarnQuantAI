import pandas as pd,numpy as np,zipfile,hashlib,io
s=pd.read_csv('out/equity_audit.csv',parse_dates=['day'])
reports=[]
for year,g in s.groupby(s.day.dt.year):
 z=zipfile.ZipFile(str(year)+'.zip')
 rows=[]
 for r in g.itertuples():
  data=z.read(r.file);assert hashlib.sha256(data).hexdigest()==r.sha256
  a=pd.read_csv(io.BytesIO(data),encoding='latin1',keep_default_na=False)
  a.columns=a.columns.str.strip()
  assert pd.to_datetime(a.TIMESTAMP.str.strip(),format='%d-%b-%Y').eq(r.day).all()
  a=a[a.SERIES.str.strip()=='EQ'].copy()
  a['symbol']=a.SYMBOL.str.strip();a['d']=r.day
  cols=['symbol','d','TOTTRDQTY','TOTTRDVAL','LOW','HIGH','CLOSE']
  if 'TOTALTRADES' in a:cols+=['TOTALTRADES']
  rows.append(a[cols])
 x=pd.concat(rows,ignore_index=True)
 y=pd.read_parquet(f'equity{year}.parquet')
 x=x[~x.duplicated(['symbol','d'],False)].merge(y,on=['symbol','d'],validate='one_to_one')
 x['turnover_inr']=pd.to_numeric(x.TOTTRDVAL,errors='coerce')
 x['trades']=pd.to_numeric(x.get('TOTALTRADES',np.nan),errors='coerce')
 x=x[(x.vol==x.TOTTRDQTY)&(x.l==x.LOW)&(x.h==x.HIGH)&(x.c==x.CLOSE)&(x.turnover_inr>0)&(x.turnover_inr/x.vol).between(x.l-.01,x.h+.01)].copy()
 x.loc[~x.trades.between(1,x.vol),'trades']=np.nan
 x['trades']=x.trades.astype('Int64')
 print(year,len(x),x.trades.count(),flush=True)
 reports.append(x[['symbol','d','turnover_inr','trades']])
p=pd.concat(reports,ignore_index=True);assert not p.duplicated(['d','symbol']).any()
print(len(p),p.symbol.nunique(),p.d.nunique(),p.trades.count())
p.to_parquet('increment/turnover.parquet',index=False,compression='zstd')
