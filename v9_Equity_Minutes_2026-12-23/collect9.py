from pathlib import Path
import duckdb,zipfile,hashlib,pandas as pd,shutil,json,os
db=duckdb.connect()
db.execute("set threads=3;set memory_limit='3GB'")
paths=['equity2015.parquet','equity2016.parquet','equity2017.parquet','../v4NSE-cash.parquet','out/addE.parquet','../preveq_20261222.parquet']
db.execute(f"create table daily as select symbol,d::date day_,l,h,vol from read_parquet({paths},union_by_name=true) where d>='2015-01-01'")
skip={v.split('.')[0] for v in json.load(open('v2manifest.json'))}|{'NIFTY 50','NIFTY BANK','RELIANCE'}
z=zipfile.ZipFile('stocks9.zip')
audit=[];seen=set();part=1;batch=[]
def pack():
 global part,batch
 if not batch:return
 target=Path('v9/Stocks_%02d.zip'%part)
 with zipfile.ZipFile('tmp9.zip','w') as q:
  for p in batch:q.write(p,arcname=p.name)
 os.replace('tmp9.zip',target)
 print(target,target.stat().st_size,flush=True)
 part+=1;batch=[]
for f in sorted(z.namelist()):
 if not f.endswith('_minute.csv'):continue
 sym=f[:-11];r=dict(symbol=sym,file=f);audit.append(r)
 if sym in skip:r['status']='prior symbol';continue
 with z.open(f) as src, open('one9.csv','wb') as dst:shutil.copyfileobj(src,dst)
 sha=hashlib.file_digest(open('one9.csv','rb'),'sha256').hexdigest()
 r['sha256']=sha
 if sha in seen:r['status']='duplicate';continue
 seen.add(sha)
 db.execute("""create or replace table src as select try_cast(date as timestamp) ts,open::double o,high::double h,low::double l,close::double c,volume::double v from read_csv('one9.csv',header=true)""")
 r['source']=db.execute('select count(*) from src').fetchone()[0]
 db.execute("""create or replace table clean as
 with t as (select *,count(*) over(partition by ts) dup from src)
 select ts,t.o,t.h,t.l,t.c,t.v::bigint v from t join daily b on ts::date=b.day_ and b.symbol=?
 where t.dup=1 and ts::time between time '09:15' and time '15:29' and ts=date_trunc('minute',ts) and t.v>0 and t.v=floor(t.v) and t.v<=b.vol
 and t.l>0 and t.o between t.l and t.h and t.c between t.l and t.h and t.l>=b.l-0.011 and t.h<=b.h+0.011
 qualify sum(t.v) over(partition by ts::date)<=b.vol order by ts""",[sym])
 n,nu,first,last,nd=db.execute('select count(*),count(distinct ts),min(ts),max(ts),count(distinct ts::date) from clean').fetchone()
 assert n==nu
 if n==0:r['status']='no verified matches';continue
 p=Path('pieces9/'+sym+'.parquet')
 db.execute(f"copy clean to '{p}' (format parquet,compression zstd,compression_level 5,row_group_size 50000)")
 if sum(f.stat().st_size for f in batch)+p.stat().st_size>85000000:pack()
 batch.append(p)
 r.update(status='accepted',saved=n,first=first,last=last,sessions=nd,part=part)
 print(sym,n,r['source'],flush=True)
pd.DataFrame(audit).to_csv('v9/manifest.csv',index=False)
pack()
