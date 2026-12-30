import pandas as pd,glob,hashlib,pathlib
d='2026-11-08'
assert d not in set(pd.read_csv('v6calendar.csv').d)
assert not pd.read_parquet('v4NSE-cash.parquet',filters=[('d','=',pd.Timestamp(d))]).shape[0]
a=[]
for f in glob.glob('raw/Bhav*20261108*zip'):
 n=pathlib.Path(f).name
 a.append([d,'https://archives.nseindia.com/content/'+n.split('_')[2].lower()+'/'+n,hashlib.sha256(open(f,'rb').read()).hexdigest()])
m=pd.DataFrame(a,columns=['date','url','sha256'])
h=pd.concat([m,pd.read_csv('v13/manifest.csv'),pd.read_csv('v13/participant_audit.csv')]).sha256
assert len(h)==87 and h.is_unique
m.to_csv('v13/special_sources.csv',index=False)
