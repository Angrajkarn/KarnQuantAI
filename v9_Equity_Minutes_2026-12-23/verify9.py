import pandas as pd,zipfile,glob,os,hashlib,numpy as np,pyarrow.parquet as pq,io
x=pd.read_csv('v9/manifest.csv').set_index('symbol')
seen=set()
for part in glob.glob('v9/Stocks*.zip'):
 z=zipfile.ZipFile(part)
 for f in z.namelist():
  k=f[:-8];assert k not in seen
  seen.add(k)
  assert pq.read_metadata(io.BytesIO(z.read(f))).num_rows==x.at[k,'saved']
assert len(seen)==100
a=pd.read_csv('ledger9.csv')
for k,g in a.groupby(['rule','stress']):
 assert g.date.is_unique and np.allclose(15000+g.pnl.fillna(0).cumsum(),g.cash)
 print(k,g.pnl.count(),(g.pnl>0).sum(),g.cash.iloc[-1])
