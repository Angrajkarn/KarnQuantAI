import duckdb,pandas as pd,numpy as np
from pathlib import Path
import hashlib,time,json
from functools import lru_cache
OUT=Path('output');OUT.mkdir(exist_ok=True)
def digest(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def prepare():
    selected=Path('v3/results/selected.parquet')
    if not selected.exists():
        import os,sys
        here=Path.cwd();os.chdir('v3');sys.path.insert(0,str(Path.cwd()))
        try:
            import fit
            fit.build()
        finally:os.chdir(here)
    paths=[selected,Path('NSE-cash.parquet'),Path(__file__)]
    key=':'.join(digest(p) for p in paths)
    cache=Path('feature_cache.parquet')
    if cache.exists() and Path('cache.key').exists() and Path('cache.key').read_text()==key:return pd.read_parquet(cache)
    con=duckdb.connect(config={'threads':3,'memory_limit':'2200MB'})
    con.execute("""CREATE TEMP TABLE a AS SELECT * FROM 'v3/results/selected.parquet'""")
    # Only cash histories of symbols in the derivatives research set are needed.
    df=con.execute("""with px as (
      select symbol,d,c as spot, c/o-1 as intraday, h/l-1 as amplitude,ln(1+vol) as amount,
        c/lag(c,1) over w-1 as r1, c/lag(c,5) over w-1 as r5,c/lag(c,20) over w-1 as r20
      from 'NSE-cash.parquet' where symbol in (select distinct symbol from a)
      window w as (partition by symbol order by d)),
    stats as (
      select *,amount-avg(amount) over trail as vshock,
      stddev_samp(case when abs(r1)<.25 then r1 end) over trail as sigma,
      avg(amplitude) over trail as tr20 from px
      window trail as (partition by symbol order by d rows between 19 preceding and current row))
    select a.*,s.spot,s.intraday,s.amplitude,s.r1,s.r5,s.r20,s.vshock,s.sigma,s.tr20
    from a left join stats s using(symbol,d) order by d, symbol,type,side""").df()
    con.close()
    x=df
    x['days']=(x.expiry-x.d).dt.days
    x['dow']=x.d.dt.weekday
    x['put']=(x.side=='PE').astype(int)
    x['idx']=x.type.str.startswith('I').astype(int)
    x['r']=x.close/x.open-1
    x['range']=x.high/x.low-1
    x['clv']=(x.close-x.low)/(x.high-x.low+1e-6)
    x['activity']=np.log1p(x.volume)
    x['oi_delta']=x.doi/(x.oi.abs()+1)
    x['turn']=x.volume/(1+x.oi.abs())
    x['relative']=x.close/x.spot
    x['basis']=x.relative-1
    x['distance']=(x.spot-x.strike)/x.spot*(1-2*x.put)
    x['intrinsic']=x.distance.clip(lower=0)
    x['time_value']=x.relative-x.intrinsic
    x['scaled']=x.distance/(x.sigma.clip(lower=.001)*np.sqrt(x.days))
    x['context']=x.groupby(['d','type','side']).r.transform('median')
    x['rank']=x.groupby(['d','type','side']).r.rank(pct=True)
    x['valid']=(x.nextday-x.d).dt.days.between(1,4)&(x.entry>0)&(x.exit_price>0)
    x['up']=(x.exit_price>x.entry)
    x.to_parquet(cache,index=False,compression='zstd');Path('cache.key').write_text(key)
    return x
if __name__=='__main__':
    t=time.perf_counter();x=prepare();print(len(x),x.spot.notna().groupby(x.type).mean(),time.perf_counter()-t)
