import pandas as pd, duckdb, zipfile, hashlib, shutil, os
from pathlib import Path
db=duckdb.connect()
db.execute("set threads=2;set memory_limit='3GB'")
db.execute("""create table mapping as
select symbol||upper(strftime(expiry,'%d%b%y'))||regexp_replace(cast(strike as varchar),'[.]0$','')||side||'.NFO' as ticker,symbol,expiry,strike,side,d,lot,h,l,vol from 'latestO202410.parquet' where type='STO'
union all select symbol||'-'||repeat('I',row_number() over(partition by d,symbol order by expiry))||'.NFO',symbol,expiry,strike,'F',d,lot,h,l,vol from 'latestF202410.parquet' where type='STF' qualify count(*) over(partition by d,symbol)=3""")
assert db.execute("select count(*) from (select d,ticker from mapping group by all having count(*)>1)").fetchone()[0]==0
z=zipfile.ZipFile('kaalicharan9080.zip');audit=[];seen=set()
for name in sorted(z.namelist()):
 with z.open(name) as f,open('part.csv','wb') as g:shutil.copyfileobj(f,g)
 h=hashlib.file_digest(open('part.csv','rb'),'sha256').hexdigest()
 assert h not in seen;seen.add(h)
 db.execute("""create or replace table src as select Ticker, strptime(Date,'%d/%m/%Y')::date d,Time::time t,Open::double o,High::double h,Low::double l,Close::double c,Volume::bigint v,"Open Interest"::bigint oi from read_csv('part.csv',all_varchar=true,header=true)""")
 d,last,n=db.execute('select min(d),max(d),count(*) from src').fetchone()
 r=dict(member=name,sha256=h,first=d,last=last,source_rows=n,accepted=0);audit.append(r)
 if d!=last or str(d) not in name:
  print('quarantine',name,d,last,flush=True);continue
 db.execute("""create or replace table clean as
 with x as (select *,count(*) over(partition by Ticker,d,t) dup from src)
 select m.symbol,m.expiry,m.strike,m.side,m.lot::integer lot,x.d,x.t,x.o,x.h,x.l,x.c,x.v,x.oi
 from x join mapping m using(d,ticker)
 where dup=1 and t between time '09:15:00' and time '15:29:59' and second(t)=59
 and x.o between x.l and x.h and x.c between x.l and x.h and x.l>=m.l-0.001 and x.h<=m.h+0.001 and x.l>0
 and m.expiry>=x.d and x.oi>=0 and x.v>0 and x.v%m.lot=0
 qualify sum(x.v) over(partition by x.ticker)<=m.vol*m.lot""")
 r['accepted'],r['futures']=db.execute("select count(*),count(*) filter(where side='F') from clean").fetchone()
 db.execute(f"copy (select * from clean order by symbol,expiry,strike,side,t) to 'bars/{d}.parquet' (format parquet,compression zstd)")
 print(d,r['accepted'],r['futures'],flush=True)
pd.DataFrame(audit).to_csv('increment/minute_audit.csv',index=False)
