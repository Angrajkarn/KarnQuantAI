import pandas as pd,zipfile,glob,hashlib
c=pd.read_csv('out/calendar.csv',index_col=0)
x=pd.read_csv('eq13JUL2020',compression='zip',keep_default_na=False)
assert pd.to_datetime(x.TIMESTAMP,format='%d-%b-%y').eq(pd.Timestamp('2020-07-13')).all()
b=x.loc[x.SERIES.str.strip()=='EQ',['SYMBOL','OPEN','HIGH','LOW','CLOSE','TOTTRDQTY']].copy();b.columns='symbol o h l c vol'.split()
b=b[(b.l>0)&(b.vol>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&~b.symbol.duplicated(False)].copy();b['d']=pd.Timestamp('2020-07-13')
v=pd.read_parquet('out/addE.parquet')
if not v.d.eq(b.d.iloc[0]).any():pd.concat([v,b],ignore_index=True).to_parquet('out/addE.parquet',compression='zstd',index=False)
c.loc['2020-07-13','E']=len(b)
r=pd.read_csv('out/direct.csv');r.loc[r.file=='eq13JUL2020',['status','E','reason']]=['accepted',len(b),'two-digit year verified']
r.loc[r.status=='rejected','status']='already covered'
r.to_csv('out/direct.csv',index=False)
a=pd.read_csv('out/earlyoptions_audit.csv');a=a[a.status=='ok'];assert a.day.is_unique
for row in a.itertuples():c.loc[row.day,'O']=row.saved
c=c.sort_index()
c.to_csv('out/calendar.csv')
print(c.count(),c.sum(),len(c),a.saved.sum())
print('gaps',c[c.O.isna()].index.tolist()[:30])
print(c.loc[c.E.isna()])
c.groupby(c.index.str[:4]).count().to_csv('out/years.csv')
with zipfile.ZipFile('out/Options2006-2009.zip','w') as z:
 for f in sorted(glob.glob('options200*.parquet')):z.write(f)
