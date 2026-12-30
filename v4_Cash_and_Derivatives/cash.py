"""Merge historical cash bars and official EQ daily reports without changing v3."""
from pathlib import Path
import duckdb,pandas as pd,numpy as np,hashlib,json
def build():
    extra=[];manifest=[]
    for p in sorted(Path('raw').glob('*.csv')):
        date=pd.to_datetime(p.stem,format='%d%m%Y')
        if date<=pd.Timestamp('2026-08-05'):continue
        a=pd.read_csv(p,skipinitialspace=True,low_memory=False)
        a.columns=a.columns.str.strip()
        dates=pd.to_datetime(a.DATE1.str.strip(),format='%d-%b-%Y')
        if not dates.eq(date).all():
            print('skip',p.name,dates.iloc[0]);continue
        df=a[a.SERIES.str.strip()=='EQ'][['SYMBOL','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY']].copy()
        df.columns=['symbol','o','h','l','c','vol'];df['d']=date
        df.symbol=df.symbol.str.strip()
        extra.append(df)
        manifest.append([date.date(),len(df),hashlib.sha256(p.read_bytes()).hexdigest(),'https://archives.nseindia.com/products/content/sec_bhavdata_full_'+p.name])
    pd.DataFrame(manifest,columns=['date','rows','sha256','source']).sort_values('date').to_csv('sources.csv',index=False)
    inc=pd.concat(extra,ignore_index=True)
    inc.to_parquet('recent.parquet',index=False,compression='zstd')
    con=duckdb.connect(config={'threads':3,'memory_limit':'2400MB'})
    con.execute("""COPY (WITH bars AS (
        SELECT Symbol as symbol, TradeDate as d, Open as o, High as h, Low as l, Close as c, Volume as vol FROM 'cash.parquet'
        UNION ALL BY NAME SELECT * FROM inc)
        SELECT * FROM bars WHERE l>0 AND h>=greatest(c,o) and l<=least(c,o) and vol>0 and isfinite(c)
        QUALIFY count(*) over(partition by d,symbol)=1 ORDER BY symbol,d)
        TO 'NSE-cash.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)""")
    print('cash',con.execute("SELECT min(d),max(d),count(*),count(distinct d),count(distinct symbol) FROM 'NSE-cash.parquet'").fetchall())
    con.close()
if __name__=='__main__':build()
