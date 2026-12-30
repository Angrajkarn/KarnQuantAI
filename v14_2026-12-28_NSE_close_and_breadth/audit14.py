import numpy as np,pandas as pd,json,hashlib
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for k,f in [('v12','forward.csv'),('v12','models.json'),('v12','cash_20261224.parquet'),('v13','Research.zip')]:
 assert sha(k+f)+'  '+f in Path(k+'SHA256SUMS.txt').read_text()
a=pd.read_csv('raw/ind_close_all_28122026.csv').iloc[:,:6];a.columns='name d o h l c'.split()
assert a.d.eq('28-12-2026').all() and a.name.is_unique
for k in 'ohlc':a[k]=pd.to_numeric(a[k],errors='coerce')
a=a[(a.l>0)&a.o.between(a.l,a.h)&a.c.between(a.l,a.h)]
a.d='2026-12-28';a.to_parquet('v14/indices.parquet',compression='zstd',index=False)
n=a[a.name=='Nifty 50'].iloc[0];print(len(a),n.to_dict())
r=pd.read_csv('v12forward.csv').iloc[0]
assert pd.Timestamp(r.frozen_utc)<pd.Timestamp('2026-12-28 03:45Z') and not r.selected
print('price,augmented',r.price,r.augmented,n.c>n.o)
seen=set()
for f in ['v3audit.csv','v12manifest.csv','manifest.csv']:seen.update(pd.read_csv(f).sha256)
log=[]
for p in Path('raw').glob('*'):
 name=p.name;h=sha(p);assert h not in seen;seen.add(h)
 folder='nsccl' if name.startswith('fao') else 'indices' if name.startswith('ind') else name.split('_')[2].lower()
 log.append(['2026-12-28','https://archives.nseindia.com/content/'+folder+'/'+name,h,p.stat().st_size])
pd.DataFrame(log,columns='date url sha256 bytes'.split()).to_csv('v14/manifest.csv',index=False)
p=pd.read_parquet('v14/participants.parquet').query("participant=='FII' and product=='Future Index'").set_index('metric')
x=((p.long_contracts-p.short_contracts)/(p.long_contracts+p.short_contracts)).to_dict()
x.update(ret=n.c/n.o-1,range=n.h/n.l-1)
scores={}
for k,m in json.load(open('v12models.json')).items():
 z=([x[c] for c in m['columns']]-np.array(m['mean']))/m['scale']
 scores[k]=1/(1+np.exp(-(z@m['coef']+m['intercept'])))
pd.DataFrame([dict(asof=n.d,target='next regular NSE cash session after 2026-12-28',instrument=n['name'],label='close > open',selected=False,frozen_utc=pd.Timestamp.now(tz='UTC').isoformat(),**scores)]).to_csv('v14/forward.csv',index=False)
