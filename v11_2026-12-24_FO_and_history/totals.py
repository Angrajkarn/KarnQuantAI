from pathlib import Path
import pandas as pd,numpy as np,zipfile,io,pyarrow.parquet as pq
s=Path('out')
f=sorted(s.glob('Supplement*.zip'));n=0;seen=set()
for path in f:
 with zipfile.ZipFile(path) as z:
  for p in z.namelist():
   assert p not in seen;seen.add(p)
   n+=pq.read_metadata(io.BytesIO(z.read(p))).num_rows
assert n==pd.read_csv('out/supplement.csv').n.sum()
b=sum(p.stat().st_size for p in f+[s/'participants.csv',s/'fo_20261223.parquet'])
print(len(f),n,b,b+5014909914)
q=pd.read_csv('v10Queue.csv');q.loc[q.shard==2,'state']='filtered';q.to_csv(s/'Queue.csv',index=False)
print(q[q.state=='pending'].bytes_remote.sum())
for k,g in pd.read_csv(s/'simulation.csv').groupby(['rule','stress']):
 assert g.date.is_unique and np.allclose(15000+g.pnl.fillna(0).cumsum(),g.cash)
 print(k,len(g),g.pnl.count(),(g.pnl>0).sum(),g.cash.iloc[-1])
