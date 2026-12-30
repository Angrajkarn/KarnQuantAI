import pandas as pd,numpy as np,zipfile,glob,hashlib,pathlib
c=pd.read_csv('cal.csv',parse_dates=['d']).set_index('d')
a=pd.read_csv('out/options_audit.csv',parse_dates=['day']).set_index('day')
c.loc[a.index,'O']=a.saved
deltas={k:[] for k in 'EFO'};audit=[]
for f in sorted(glob.glob('eq[0-9]*')+glob.glob('fo[0-9]*')+glob.glob('gap/*.zip')):
 p=pathlib.Path(f);day=pd.to_datetime(p.name[2:] if '/' not in f else p.stem,format='%d%b%Y')
 r=dict(d=day,file=f,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),status='rejected');audit.append(r)
 try:
  z=zipfile.is_zipfile(f)
  if z:assert len(zipfile.ZipFile(f).namelist())==1
  x=pd.read_csv(f,compression='zip' if z else None,keep_default_na=False,skipinitialspace=True,encoding='latin1',low_memory=False)
  if f.startswith('eq'):
   x=x.rename(columns={'DATE1':'TIMESTAMP','OPEN_PRICE':'OPEN','HIGH_PRICE':'HIGH','LOW_PRICE':'LOW','CLOSE_PRICE':'CLOSE','TTL_TRD_QNTY':'TOTTRDQTY'})
   assert pd.to_datetime(x.TIMESTAMP,format='%d-%b-%Y').eq(day).all()
   b=x.loc[x.SERIES.str.strip()=='EQ',['SYMBOL','OPEN','HIGH','LOW','CLOSE','TOTTRDQTY']].copy();b.columns='symbol o h l c vol'.split()
   b['type']='EQ';b['side']='';b['expiry']=day;b['strike']=0
  elif 'TradDt' in x:
   assert x.TradDt.eq(str(day.date())).all() and x.BizDt.eq(str(day.date())).all() and x.Sgmt.eq('FO').all()
   b=x[['TckrSymb','FinInstrmTp','XpryDt','StrkPric','OptnTp','OpnPric','HghPric','LwPric','ClsPric','TtlTradgVol','OpnIntrst','ChngInOpnIntrst']].copy()
   b.columns='symbol type expiry strike side o h l c vol oi doi'.split()
   b.expiry=pd.to_datetime(b.expiry);b.strike=b.strike.replace('',0)
  else:
   assert pd.to_datetime(x.TIMESTAMP,format='%d-%b-%Y').eq(day).all()
   b=x[['SYMBOL','INSTRUMENT','EXPIRY_DT','STRIKE_PR','OPTION_TYP','OPEN','HIGH','LOW','CLOSE','CONTRACTS','OPEN_INT','CHG_IN_OI']].copy()
   b.columns='symbol type expiry strike side o h l c vol oi doi'.split()
   b.expiry=pd.to_datetime(b.expiry,format='%d-%b-%Y')
   b.type=b.type.map(dict(OPTSTK='STO',OPTIDX='IDO',FUTIDX='IDF',FUTSTK='STF'))
  b['d']=day;b.symbol=b.symbol.str.strip()
  for col in ['o','h','l','c','vol','strike']:b[col]=pd.to_numeric(b[col],errors='coerce')
  b=b[(b.expiry>=day)&(b.vol>0)&(b.l>0)&b.c.between(b.l,b.h)&b.o.between(b.l,b.h)&~b.duplicated(['symbol','expiry','type','strike','side'],False)]
  for k,s in b.groupby(b.type.str[-1].replace('Q','E')):
   if pd.notna(c.loc[day,k]):continue
   if k=='O':s=s[(s.strike>0)&s.side.isin(['PE','CE','PA','CA'])&(s.oi>=0)]
   if k=='F':s=s[(s.strike==0)&s.side.isin(['XX',''])]
   if len(s):deltas[k].append(s);r[k]=len(s);c.loc[day,k]=len(s);r['status']='accepted'
 except Exception as e:r['reason']=str(e)[:80]
for k,v in deltas.items():
 if v:
  t=pd.concat(v,ignore_index=True)
  if k=='E':t=t['symbol d o h l c vol'.split()]
  t.to_parquet('out/add'+k+'.parquet',compression='zstd',index=False)
  print(k,len(t),t.d.nunique())
pd.DataFrame(audit).to_csv('out/direct.csv',index=False)
c.to_csv('out/calendar.csv')
print(c.count(),c.sum())
