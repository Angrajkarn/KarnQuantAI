import pandas as pd,hashlib,pathlib
from pathlib import Path
cal=['2026-10-30','2026-11-08','2026-11-16','2026-11-19']
seen=set(pd.read_csv('v3audit.csv').sha256)
assert pd.read_parquet('v6position_history.parquet').d.max()<pd.Timestamp(cal[0])
for k in ['oi','vol']:
 m=pd.read_csv('add'+k+'_sessions.csv')
 assert not set(m.date)&set(cal)
 seen.update(m.sha256)
rows=[];idx=[];audit=[]
def read(p,d,folder):
 url='https://archives.nseindia.com/content/'+folder+'/'+p.name
 rec=dict(date=d,url=url,sha256='',bytes=0,accepted=0,status='missing')
 audit.append(rec)
 if not p.exists():return
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 assert h not in seen
 seen.add(h);rec.update(sha256=h,bytes=p.stat().st_size,status='checked')
 return rec
for day in cal:
 d=pd.Timestamp(day);end=d.strftime('_%d%m%Y.csv')
 for k in ['oi','vol']:
  p=Path('raw/fao_participant_'+k+end)
  r=read(p,day,'nsccl')
  if not r:continue
  header=p.read_text().splitlines()[0]
  assert d.strftime('%b %d, %Y') in header and ('Open Interest' if k=='oi' else 'Trading Volume') in header,header
  a=pd.read_csv(p,skiprows=1,index_col=0);a.index=a.index.str.strip();a.columns=a.columns.str.strip()
  assert list(a.index)==['Client','DII','FII','Pro','TOTAL'] and a.shape==(5,14) and a.ge(0).all().all() and a.mod(1).eq(0).all().all()
  bad=[]
  for c in a.columns:
   if not c.endswith(' Long'):continue
   s=c.replace(' Long',' Short')
   if a.loc['TOTAL',c]==a.loc['TOTAL',s]>0 and a.iloc[:4][c].sum()==a.loc['TOTAL',c] and a.iloc[:4][s].sum()==a.loc['TOTAL',s]:
    for name in a.index[:4]:rows.append((day,k,c[:-5],name,a.loc[name,c],a.loc[name,s]))
    r['accepted']+=4
   else:bad.append(c[:-5])
  if bad:r['status']='excluded '+','.join(bad)
pd.DataFrame(rows,columns='date metric product participant long_contracts short_contracts'.split()).to_parquet('v13/participants.parquet',index=False)
pd.DataFrame(audit).to_csv('v13/participant_audit.csv',index=False)
print(len(rows))
