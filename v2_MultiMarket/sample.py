import duckdb,sys
from pathlib import Path
db=duckdb.connect(config={'threads':3,'memory_limit':'1900MB'})
db.execute("SET preserve_insertion_order=false")
db.execute("SET TimeZone='Asia/Kolkata'")
Path('windows').mkdir(exist_ok=True)
def sample(file):
    opt='_' in file.stem
    dest=Path('windows')/file.name
    if dest.exists():return
    if opt:
        ids="underlying as symbol, expiry, strike, option_type as side, cast(date as date) as d, cast(substr(cast(timestamp as varchar),12,5) as time) as tm"
        filt="and datediff('day',cast(date as date),cast(expiry as date)) between 1 and 14 and option_type in ('CE','PE')"
    else:
        ids=f"'{file.stem}' as symbol, '' as expiry,0 as strike,'EQ' as side, cast(date as date) as d,cast(date as time) as tm"
        filt=''
    sql=f"""COPY (WITH src AS (SELECT {ids},open,high,low,close,volume from read_parquet('{file}')
       where volume>0 and low>0 and low<=least(open,close) and high>=greatest(open,close) {filt}),
    bars AS (SELECT *,hour(tm)*60+minute(tm)-555 as m from src),
    slots AS (SELECT *,floor(m/120)::INTEGER as slot, m%120 as k from bars where m>=0 and m<360 and m%120<=75)
    SELECT symbol,expiry,strike,side,d,slot,
    list(open ORDER BY k) filter(k<60) as o,list(high ORDER BY k) filter(k<60) as h,
    list(low ORDER BY k) filter(k<60) as l,list(close ORDER BY k) filter(k<60) as c,
    list(volume ORDER BY k) filter(k<60) as v,max(open) filter(k=61) as entry,max(close) filter(k=75) as exit_price
    FROM slots group by symbol,expiry,strike,side,d,slot having count(*)=76 and count(distinct k)=76)
    TO '{dest}.part' (FORMAT PARQUET, COMPRESSION ZSTD)"""
    db.execute(sql)
    Path(str(dest)+'.part').rename(dest)
    print(file,db.execute(f"select count(*),min(d),max(d) from '{dest}'").fetchone(),flush=True)
if __name__=='__main__':
    for file in sorted(Path('data').glob('*.parquet'),key=lambda p: p.stat().st_size):sample(file)
