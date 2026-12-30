import pandas as pd,numpy as np,glob,zipfile,pyarrow.parquet as pq,io,lightgbm as l
a=pd.read_csv('out/paper.csv')
for (k,m),g in a.groupby(['rule','multiplier']):
 assert g.signal.is_unique and g.cash.min()>0
 assert np.allclose(g.cash,15000+g.pnl.fillna(0).cumsum())
 v=g.dropna(subset=['pnl'])
 assert np.allclose(v.pnl,(v.exit-v.entry)*v.shares-m*(20+.001*(v.exit+v.entry)*v.shares))
 print(k,m,len(v),v.pnl.sum(),(v.pnl>0).sum(),g.cash.iloc[-1])
n=0
for f in glob.glob('out/*zip'):
 if 'Research' in f:continue
 z=zipfile.ZipFile(f)
 for p in z.namelist():n+=pq.read_metadata(io.BytesIO(z.read(p))).num_rows
for f in glob.glob('out/*.parquet'):n+=pq.read_metadata(f).num_rows
assert n==13660086
print(n)
for k in 'EFO':print(k,l.Booster(model_file='model'+k+'.txt').num_trees())
