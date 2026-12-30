"""Process one pinned shard at a time. Only include symbols absent from previous minute collections."""
from pathlib import Path
import pandas as pd,duckdb,json,hashlib,sys
n=int(sys.argv[1]);src=Path(sys.argv[2])
spec=json.load(open('tree9.json'))[n]
assert src.stat().st_size==spec['size'] and hashlib.file_digest(src.open('rb'),'sha256').hexdigest()==spec['lfs']['oid']
db=duckdb.connect()
db.execute("set threads=3;set memory_limit='3GB';set timezone='Asia/Kolkata'")
db.execute("""create table daily as select symbol,d::date as d,l,h,vol from read_parquet(['v4NSE-cash.parquet','v6addE.parquet']) where d>='2022-01-01'""")
skip=set(pd.read_csv('v9manifest.csv').symbol)|set(pd.read_csv('v9supplement.csv').symbol)|set(pd.read_csv('v10supplement.csv').symbol)|{'M&M','NIFTY','BANKNIFTY'}
db.execute('create table previous(sym varchar)')
db.executemany('insert into previous values (?)',[(s,) for s in skip])
db.from_parquet(str(src)).create_view('source')
print(db.execute('describe source').fetchall(),flush=True)
assert 'WITH TIME ZONE' in db.execute("select typeof(timestamp) from source limit 1").fetchone()[0]
out=Path('v9')
total=db.execute('select count(*) from source').fetchone()[0];print(total,flush=True)
dest=Path('hfstage');dest.mkdir(exist_ok=True)
db.execute("copy (select symbol,timestamp at time zone 'Asia/Kolkata' as local_ts,open,high,low,close,volume,hash(symbol)%20 as bucket from source where symbol not in (select sym from previous)) to 'partitions9' (format parquet,partition_by (bucket),overwrite_or_ignore)")
for k in range(20):
 sql=f"""with x as (select symbol, local_ts ts,open o,high h,low l,close c,volume v,
 count(*) over(partition by symbol,local_ts) dup from read_parquet('partitions9/bucket={k}/*.parquet'))
 select x.symbol,ts,x.o,x.h,x.l,x.c,x.v from x join daily b on b.symbol=x.symbol and b.d=ts::date
 where dup=1 and x.l>0 and x.o between x.l and x.h and x.c between x.l and x.h and ts::time between time '09:15' and time '15:29'
 and ts=date_trunc('minute',ts) and x.h<=b.h+.011 and x.l>=b.l-.011 and x.v>0 and x.v<=b.vol
 qualify sum(x.v) over(partition by x.symbol,ts::date)<=b.vol order by x.symbol,ts"""
 db.execute(f"copy ({sql}) to 'hfstage/p{n}_{k}.parquet' (format parquet,compression zstd,row_group_size 50000)")
 print(k,flush=True)
