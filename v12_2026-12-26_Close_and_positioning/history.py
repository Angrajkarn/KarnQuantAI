import pandas as pd,hashlib,pathlib
from pathlib import Path
cal=pd.read_csv('v6calendar.csv').query("'2026-06-01'<=d<='2026-08-31'").d.tolist()
assert len(cal)==len(set(cal))==65
seen=set(pd.read_csv('v3audit.csv').sha256)
assert pd.read_parquet('v6position_history.parquet').d.max()<pd.Timestamp(cal[0])
for k in ['oi','vol']:
 m=pd.read_csv('add'+k+'_sessions.csv')
 assert not set(m.date)&set(cal+['2026-12-24'])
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
for day in cal+['2026-12-24']:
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
 p=Path('raw/ind_close_all'+end)
 r=read(p,day,'indices')
 if not r:continue
 a=pd.read_csv(p).iloc[:,:6];a.columns=['name','d','o','h','l','c']
 assert pd.to_datetime(a.d,format='%d-%m-%Y').eq(d).all() and a.name.is_unique
 a.d=day
 for c in 'ohlc':a[c]=pd.to_numeric(a[c],errors='coerce')
 a=a[(a.l>0)&a.o.between(a.l,a.h)&a.c.between(a.l,a.h)]
 idx.append(a);r['accepted']=len(a)
for k,f in [('cm','cash'),('fo','fo')]:
 r=read(next(Path('raw').glob('*_'+k.upper()+'_*zip')),day,k)
 r['accepted']=len(pd.read_parquet('out/'+f+'_20261224.parquet'))
for a,n,key in [(pd.concat(idx),'indices',['name','d']),(pd.DataFrame(rows,columns='date metric product participant long_contracts short_contracts'.split()),'participants',['date','metric','product','participant'])]:
 assert not a.duplicated(key).any()
 print(n,len(a));a.to_parquet('out/'+n+'.parquet',index=False,compression='zstd')
m=pd.DataFrame(audit);print(m.status.value_counts());m.to_csv('out/manifest.csv',index=False)
