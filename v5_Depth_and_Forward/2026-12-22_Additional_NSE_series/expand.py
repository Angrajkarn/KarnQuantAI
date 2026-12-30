import pandas as pd,hashlib
from pathlib import Path
rows=[];audit=[]
s=pd.read_csv('out/sessions.csv')
assert s.sha256.is_unique and s.date.is_unique
for i,r in s.iterrows():
 p=Path('raw/'+r.date+'.csv')
 assert hashlib.sha256(p.read_bytes()).hexdigest()==r.sha256
 a=pd.read_csv(p,skipinitialspace=True,keep_default_na=False)
 d=pd.Timestamp(r.date)
 assert pd.to_datetime(a.DATE1.str.strip(),format='%d-%b-%Y').eq(d).all()
 a.SERIES=a.SERIES.str.strip()
 a=a[a.SERIES.isin(['SM','ST','BE','BZ','SZ'])].copy()
 b=a[['SYMBOL','SERIES','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY','NO_OF_TRADES','DELIV_QTY','DELIV_PER','TURNOVER_LACS','AVG_PRICE','PREV_CLOSE']].copy()
 b.columns='symbol series o h l c vol trades delivered pct lakhs vwap prev'.split()
 b.symbol=b.symbol.str.strip()
 unavailable=b.series.isin(["BE","BZ"])&b.delivered.astype(str).str.strip().eq("-")&b.pct.astype(str).str.strip().eq("-")
 for col in b.columns[2:]:b[col]=pd.to_numeric(b[col],errors='coerce')
 ok=(~b.duplicated(['symbol','series'],False))&b.symbol.ne('')&(b.l>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&(b.vol>=b.trades)&(b.trades>0)&(b.lakhs>0)&(b.prev>0)&b.vwap.between(b.l-.01,b.h+.01)&(unavailable|(b.delivered.between(0,b.vol)&((100*b.delivered/b.vol-b.pct).abs()<=.011)))
 b=b[ok].copy()
 b['d']=d;b['session']=i
 rows.append(b);audit.append(dict(date=r.date,source_sha256=r.sha256,source=r.url,candidates=len(a),verified=len(b)))
x=pd.concat(rows,ignore_index=True)
base=pd.concat([pd.read_parquet(p,columns=['symbol','d']) for p in ['v4NSE-cash.parquet','preveq_20261222.parquet']])
x=x.merge(base.drop_duplicates(),on=['symbol','d'],how='left',indicator=True)
print('overlap excluded',sum(x._merge=='both'))
x=x[x._merge=='left_only'].drop(columns=['_merge','pct'])
assert not x.duplicated(['symbol','series','d']).any()
print('days symbols records',x.d.nunique(),x.symbol.nunique(),len(x));print(x.series.value_counts())
a=pd.DataFrame(audit);a['saved']=a.date.map(x.groupby(x.d.dt.strftime('%Y-%m-%d')).size()).fillna(0)
a.to_csv('plus/cash_manifest.csv',index=False)
x.to_parquet('plus/extra_series.parquet',compression='zstd',index=False)
