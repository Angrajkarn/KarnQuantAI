import pandas as pd,numpy as np,zipfile,hashlib,io
z=zipfile.ZipFile('minute50.zip')
names=['NIFTY 50','NIFTY BANK','INDIA VIX','NIFTY IT','NIFTY AUTO','NIFTY FMCG','NIFTY 100','NIFTY 200','NIFTY 500','NIFTY NEXT 50','NIFTY MIDCAP 100','NIFTY MIDCAP 150','NIFTY METAL','NIFTY FIN SERVICE','NIFTY ENERGY','NIFTY INFRA','NIFTY PHARMA','NIFTY MEDIA','NIFTY PSU BANK','NIFTY REALTY','NIFTY COMMODITIES','NIFTY CONSUMPTION','NIFTY CPSE','NIFTY MNC']
calendar=set(pd.read_csv('out/calendar.csv',parse_dates=['d']).d)
audit=[];known=set();coverage=[]
for i,k in enumerate(names):
 f=k+'_minute.csv'
 if f not in z.namelist():print('absent',k);continue
 b=z.read(f);h=hashlib.sha256(b).hexdigest()
 assert h not in known;known.add(h)
 x=pd.read_csv(io.BytesIO(b),usecols=['date','open','high','low','close'])
 del b
 n=len(x);x.date=pd.to_datetime(x.date,errors='coerce')
 t=x.date.dt.hour*60+x.date.dt.minute
 d=x.date.dt.normalize()
 valid=(~x.date.duplicated(False))&t.between(555,929)&x.date.dt.second.eq(0)&d.isin(calendar)&(x.low>0)&x.open.between(x.low,x.high)&x.close.between(x.low,x.high)&np.isfinite(x.high)
 x=x[valid].sort_values('date').reset_index(drop=True)
 assert x.date.is_unique and len(x)
 if k=='NIFTY BANK':
  ref=pd.read_csv('bindex.zip')
  ref['date']=pd.to_datetime(ref.datetime,utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
  ref=ref[~ref.date.duplicated(False)]
  j=x.merge(ref[['date','close']],on='date',how='left')
  bad=(j.close_x-j.close_y).abs()>.051
  print('Bank matched, excluded',j.close_y.notna().sum(),bad.sum(),flush=True)
  x=x[~bad]
 days=x.groupby(x.date.dt.normalize()).size()
 assert days.max()<=375
 y=days.rename('bars').reset_index();y['name']=k;coverage.append(y)
 audit.append(dict(name=k,file=f,sha256=h,source=n,saved=len(x),first=x.date.min(),last=x.date.max(),days=len(days),full=(days==375).sum(),missing_reference=sum(days.index.min()<=d<=days.index.max() for d in calendar)-len(days)))
 x.to_parquet('panels/'+k.replace(' ','_')+'.parquet',index=False,compression='zstd')
 print(k,n,len(x),flush=True)
pd.DataFrame(audit).to_csv('v8/sources.csv',index=False)
pd.concat(coverage).to_csv('v8/coverage.csv',index=False)
