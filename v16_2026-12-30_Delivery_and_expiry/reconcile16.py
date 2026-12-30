import pandas as pd,numpy as np,hashlib
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=Path('raw16');out=Path('v16')
c=pd.read_csv(out/'crosscheck.csv');assert c.gap.abs().max()<1 and c.vol.eq(c.vol_total).all()
old=pd.read_csv('v15/manifest.csv')
logs=[]
for p in sorted(r.glob('*')):
 if p.name=='budget.zip' or p.name.startswith('202') or p.suffix=='.tmp':continue
 folder='nsccl' if p.name.startswith('fao') else 'indices' if p.name.startswith('ind') else p.name.split('_')[2].lower()
 h=sha(p)
 if folder=='cm':assert h in set(old.sha256)
 logs.append(['2026-12-29','https://archives.nseindia.com/content/'+folder+'/'+p.name,h,p.stat().st_size])
m=pd.DataFrame(logs,columns=['date','url','sha256','bytes']);assert m.sha256.is_unique
m.to_csv(out/'manifest.csv',index=False)
p=next(r.glob('ind*'));before=next(Path('raw15').glob('ind*'));assert sha(before) in set(old.sha256)
a=pd.read_csv(p);orig=pd.read_csv(before)
assert a.iloc[:len(orig)].equals(orig) and a['Index Name'].is_unique and a['Index Date'].eq('29-12-2026').all()
z=a.iloc[len(orig):,:6].copy();z.columns=['name','d','o','h','l','c'];z.d='2026-12-29'
for k in 'ohlc':z[k]=pd.to_numeric(z[k],errors='coerce')
z=z[(z.l>0)&z.c.between(z.l,z.h)&z.o.between(z.l,z.h)]
assert not set(z.name)&set(pd.read_parquet('v15/indices.parquet').name)
print('appended',len(a)-len(orig),'valid',len(z))
z.to_parquet(out/'new_indices.parquet',index=False,compression='zstd')
