import pandas as pd,duckdb,zipfile,glob,os
db=duckdb.connect()
db.execute("set threads=2; set memory_limit='3GB'")
a=pd.read_csv('increment/minute_audit.csv')
files=sorted(glob.glob('bars/*.parquet'))
assert len(files)==11
r=[]
for f in files:
 x=db.execute(f"""select count(*) n,count(distinct (symbol,expiry,strike,side,t)) unique_n,count(*) filter(where side='F') futures,count(distinct symbol) symbols,min(d) d from '{f}'""").df().iloc[0]
 assert x.n==x.unique_n and str(x.d.date()) in f
 r.append(x)
b=pd.DataFrame(r);assert b.n.sum()==a.accepted.sum()
print('total,futures,options',b.n.sum(),b.futures.sum(),b.n.sum()-b.futures.sum())
print(db.execute("select count(distinct symbol) from 'bars/*.parquet'").fetchall())
print(b.to_string(index=False))
for i,group in enumerate([files[:6],files[6:]]):
 with zipfile.ZipFile('increment/minutes_'+str(i+1)+'.zip','w') as z:
  for f in group:z.write(f)
