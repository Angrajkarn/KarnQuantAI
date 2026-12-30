import pandas as pd,numpy as np,zipfile,glob,os,pyarrow.parquet as pq,io
from pathlib import Path
names=glob.glob('saved/Supplement*.zip')
rows=0;seen=set()
for p in names:
 with zipfile.ZipFile(p) as z:
  for f in z.namelist():
   assert f not in seen
   seen.add(f);rows+=pq.read_metadata(io.BytesIO(z.read(f))).num_rows
a=pd.read_csv('saved/supplement.csv')
assert rows==a.n.sum() and a.symbol.nunique()==len(a) and a.n.eq(a.unique_n).all()
print('retained',rows,len(a),a.sessions.sum(),len(names))
files=names+['saved/cash_20261223.parquet','saved/indices_20261223.csv']
n=sum(os.stat(f).st_size for f in files)
print('bytes',n,n+4374862419)
x=pd.read_csv('a0Queue.csv');x.loc[x.shard==1,'state']='filtered';x.to_csv('saved/Queue.csv',index=False)
print('remaining',x[x.state=='pending'].bytes_remote.sum())
for k,g in pd.read_csv('saved/simulation.csv').groupby(['rule','stress']):
 assert g.date.is_unique and np.allclose(g.pnl.fillna(0).cumsum()+15000,g.cash)
 print(k,g.pnl.count(),(g.pnl>0).sum(),g.cash.iloc[-1])
