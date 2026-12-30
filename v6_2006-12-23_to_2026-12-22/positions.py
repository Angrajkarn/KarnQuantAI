import pandas as pd,numpy as np
x=pd.read_csv('oi.zip',dtype=str)
x.index=pd.to_datetime(x.pop('Date'),format='%d-%m-%Y',errors='coerce')
x=x[x.index.isin(pd.to_datetime(pd.read_csv('cal.csv').d))].copy()
x=x.apply(lambda s:pd.to_numeric(s.str.replace(',','',regex=False),errors='coerce'))
rows=[]
for c in x.columns:
 if c.startswith('TOTAL.') and c.endswith(' Long') and 'Total' not in c:
  product=c[6:-5]
  names=['Client','DII','FII','Pro','TOTAL']
  a=x[[n+'.'+product+' '+side for side in ['Long','Short'] for n in names]].copy()
  a.columns=range(10)
  a=a[(a>=0).all(axis=1)&(a%1==0).all(axis=1)&(a[4]==a[9])&(a.iloc[:,:4].sum(axis=1)==a[4])&(a.iloc[:,5:9].sum(axis=1)==a[9])&(a[4]>0)]
  a=a.reset_index().drop_duplicates()
  a=a[~a.Date.duplicated(False)]
  for i,n in enumerate(names[:-1]):rows.append(pd.DataFrame(dict(d=a.Date,participant=n,product=product,long=a[i],short=a[i+5])))
z=pd.concat(rows,ignore_index=True)
print(len(z),z.d.nunique(),z.d.min(),z.d.max())
assert not z.duplicated(['d','participant','product']).any()
z.to_parquet('out/position_history.parquet',compression='zstd',index=False)
