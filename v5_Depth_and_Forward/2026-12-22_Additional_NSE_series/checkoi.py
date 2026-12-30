from flowfetch import url
import pandas as pd,hashlib
from pathlib import Path
import re
audit=[];rows=[];known=set()
for d in pd.to_datetime(pd.read_csv('out/sessions.csv').date):
 if d<pd.Timestamp('2026-09-01') or d>=pd.Timestamp('2026-11-01'):continue
 p=Path('flows/'+str(d.date())+'.csv')
 r=dict(date=d,url=url(d),status='missing');audit.append(r)
 if not p.exists():continue
 h=hashlib.sha256(p.read_bytes()).hexdigest();r.update(sha256=h)
 try:
  title=p.open().readline()
  assert h not in known and 'Open Interest' in title and pd.to_datetime(re.search(r'as on ([A-Za-z]+ \d+, \d{4})',title)[1])==d
  a=pd.read_csv(p,skiprows=1,index_col=0)
  a.columns=a.columns.str.strip()
  a.index=a.index.str.strip()
  assert list(a.index)==['Client','DII','FII','Pro','TOTAL'] and a.shape==(5,14)
  assert a.ge(0).all().all() and a.mod(1).eq(0).all().all()
  assert len([c for c in a.columns if c.endswith(' Long')])==6
  pairs=[]
  for c in a.columns:
   if "Long" not in c or "Total" in c:continue
   s=c.replace("Long","Short")
   if a.loc["TOTAL",c]==a.loc["TOTAL",s] and a.iloc[:4][c].sum()==a.loc["TOTAL",c] and a.iloc[:4][s].sum()==a.loc["TOTAL",s]:pairs.append(c)
  assert len(pairs)>0
 except Exception:r["status"]="failed";continue
 for c in pairs:
  for name in a.index[:4]:rows.append(dict(date=d,participant=name,product=c[:-5],long_contracts=a.loc[name,c],short_contracts=a.loc[name,c.replace("Long","Short")]))
 known.add(h);r["status"]="verified" if len(pairs)==6 else "partial";r["accepted_pairs"]=len(pairs);r["products"]="|".join(c[:-5] for c in pairs)
pd.DataFrame(audit).to_csv('plus/oi_sessions.csv',index=False)
print('OI',len(rows),len(audit))
if rows:pd.DataFrame(rows).to_parquet('plus/participant_OI.parquet',compression='zstd',index=False)
