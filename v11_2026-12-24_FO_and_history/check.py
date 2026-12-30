import glob,duckdb,os,hashlib,pandas as pd
from pathlib import Path
db=duckdb.connect()
db.execute("set threads=2; set memory_limit='2GB'")
a=pd.concat([db.execute("""select symbol,count(*) n,min(ts) start_ist,max(ts) end_ist,count(distinct ts::date) as sessions,count(distinct ts) unique_n from read_parquet(?) group by symbol order by symbol""",[f]).df() for f in glob.glob('hfstage/*.parquet')],ignore_index=True); assert a.symbol.is_unique
assert (a.n==a.unique_n).all() and not set(a.symbol)&set(pd.read_csv('v9manifest.csv').symbol)
a.to_csv('out/supplement.csv',index=False)
print(len(a),a.n.sum(),a.start_ist.min(),a.end_ist.max(),flush=True)
assert not set(a.symbol)&set(pd.read_csv('v9supplement.csv').symbol)
assert not set(a.symbol)&set(pd.read_csv('v10supplement.csv').symbol)
