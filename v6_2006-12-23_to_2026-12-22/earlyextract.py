import numpy as np,pandas as pd,hashlib,zipfile,re,io,sys,datetime as dt,pathlib
kind=sys.argv[1];fo=kind=='options'
audit=[];seen=set();days=set();frames=[];hashes=[]
for arc in (['early.zip'] if fo else [str(i)+'.zip' for i in range(2006,2018)]):
 with open(arc,'rb') as f:hashes.append((arc,hashlib.file_digest(f,'sha256').hexdigest()))
 z=zipfile.ZipFile(arc)
 for f in z.namelist():
  match=re.search(r'(?:cm|fo)(\d\d[A-Za-z]{3}\d{4})bhav.csv$',f,re.I)
  if not match:continue
  day=dt.datetime.strptime(match[1],'%d%b%Y')
  if not dt.datetime(2006,12,23)<=day<=dt.datetime(2017,7,2) and not fo:continue
  b=z.read(f);h=hashlib.sha256(b).hexdigest();r=dict(day=day,archive=arc,file=f,sha256=h,status='excluded');audit.append(r)
  if h in seen or day in days:continue
  try:
   a=pd.read_csv(io.BytesIO(b),encoding='latin1',keep_default_na=False,low_memory=False)
   a.columns=a.columns.str.strip()
   a=a.rename(columns={'OPTIONTYPE':'OPTION_TYP'})
   if len(a.TIMESTAMP.unique())!=1 or dt.datetime.strptime(a.TIMESTAMP.iloc[0].strip(),'%d-%b-%Y')!=day:continue
   if fo:
    a=a[a.INSTRUMENT.isin(['OPTIDX','OPTSTK']) & (pd.to_numeric(a.CONTRACTS,errors='coerce')>0)]
    x=a[['SYMBOL','INSTRUMENT','EXPIRY_DT','STRIKE_PR','OPTION_TYP','OPEN','HIGH','LOW','CLOSE','CONTRACTS','OPEN_INT','CHG_IN_OI']].copy()
    x.columns='symbol type expiry strike side o h l c vol oi doi'.split()
    x.expiry=pd.to_datetime(x.expiry,format='%d-%b-%Y',errors='coerce')
    x.side=x.side.str.strip()
    keys=['symbol','type','expiry','strike','side']
   else:
    x=a[a.SERIES.str.strip()=='EQ'][['SYMBOL','OPEN','HIGH','LOW','CLOSE','TOTTRDQTY']].copy()
    x.columns='symbol o h l c vol'.split();keys=['symbol']
   x.symbol=x.symbol.str.strip()
   for k in x.columns:
    if k not in ['symbol','type','side','expiry'] and x[k].dtype=='object':x[k]=pd.to_numeric(x[k],errors='coerce')
   ok=(x.vol>0)&(x.l>0)&x.c.between(x.l,x.h)&x.o.between(x.l,x.h)&x.symbol.ne('')&~x.duplicated(keys,False)
   if fo:ok&=(x.expiry>=day)&(x.strike>0)&x.side.isin(['CE','PE','CA','PA'])&(x.oi>=0)&x.doi.notna()
   y=x[ok].copy();y['d']=day
   if not len(y):continue
   seen.add(h);days.add(day);frames.append(y);r.update(status='ok',eligible=len(x),saved=len(y))
   if len(frames)%250==0:print(len(frames),day,flush=True)
  except Exception as e:r['error']=str(e)[:80]
 pd.DataFrame(audit).to_csv('out/early'+kind+'_audit.csv',index=False)
pd.DataFrame(hashes,columns=['archive','sha256']).to_csv('out/early'+kind+'_sources.csv',index=False)
for year in sorted({d.year for d in days}):
 x=pd.concat([y for y in frames if y.d.iloc[0].year==year],ignore_index=True).sort_values(['d','symbol'])
 assert not x.duplicated(keys+['d']).any()
 x.to_parquet(kind+str(year)+'.parquet',compression='zstd',index=False)
 print(year,len(x),x.d.nunique(),flush=True)
