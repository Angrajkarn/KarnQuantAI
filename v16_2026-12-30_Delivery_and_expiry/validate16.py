from collect16 import *
import numpy as np,hashlib
out=Path('v16')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(s):return pd.read_csv(next(Path('github_import_source').glob(s)))
cal=read('v6*/calendar.csv')
assert set(cal.query("'2025-01-01'<=d<'2025-08-01'").d)==set(d.strftime('%Y-%m-%d') for d in days)
assert len(days)==len(set(days))
known=read('v4*/sources.csv').set_index('date').sha256.to_dict()
prev=read('v5*/*EQ*/sessions.csv')
used=set(prev.sha256);rows=[];audit=[]
for i,d in enumerate(days+extra):
 key=str(d.date());p=Path('raw16/'+key+'.csv')
 assert key not in set(prev.date)
 r=dict(date=key,url=url(d),status='missing');audit.append(r)
 if not p.exists():continue
 h=sha(p);r.update(sha256=h,bytes=p.stat().st_size)
 if h in used or known.get(key,h)!=h:r['status']='hash conflict';continue
 a=pd.read_csv(p,skipinitialspace=True,keep_default_na=False)
 assert pd.to_datetime(a.DATE1.str.strip(),format='%d-%b-%Y').eq(d).all()
 a=a[a.SERIES.str.strip()=='EQ'].copy()
 b=a[['SYMBOL','OPEN_PRICE','HIGH_PRICE','LOW_PRICE','CLOSE_PRICE','TTL_TRD_QNTY','NO_OF_TRADES','DELIV_QTY','DELIV_PER','TURNOVER_LACS','AVG_PRICE','PREV_CLOSE']].copy()
 b.columns='symbol o h l c vol trades delivered pct lakhs vwap prev'.split()
 b.symbol=b.symbol.str.strip()
 for col in b.columns[1:]:b[col]=pd.to_numeric(b[col],errors='coerce')
 ok=(~b.symbol.duplicated(False))&b.symbol.ne('')&(b.l>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&(b.vol>=b.trades)&(b.trades>0)&(b.lakhs>0)&(b.prev>0)&b.vwap.between(b.l-.01,b.h+.01)&b.delivered.between(0,b.vol)&((100*b.delivered/b.vol-b.pct).abs()<=.011)
 b=b[ok].copy()
 if not len(b):r['status']='empty';continue
 b['d']=d;b['session']=i
 used.add(h);rows.append(b);r.update(status='verified',eq=len(a),accepted=len(b))
base=pd.read_parquet('v4NSE-cash.parquet',filters=[('d','>=',days[0]),('d','<=',days[-1])])
assert sha(Path('v6addE.parquet'))=='991de845dcb7933524027d7687672b78306650bdfafc2fa7092ba4fc2f9cd193'
base=pd.concat([base,pd.read_parquet('v6addE.parquet').query("d=='2025-02-01'")],ignore_index=True)
for f in ['v12cash_20261224.parquet','v14/cash_20261228.parquet','v15/cash_20261229.parquet']:
 t=pd.read_parquet(f).query("series=='EQ'").copy();t.d=pd.to_datetime(t.d);base=pd.concat([base,t[base.columns]],ignore_index=True)
x=pd.concat(rows,ignore_index=True)
k=['symbol','d']
j=x.merge(base,on=k,how='left',validate='one_to_one',suffixes=('','_old'))
same=np.logical_and.reduce([(j[c]-j[c+'_old']).abs()<=.00001 for c in ['o','h','l','c','vol']])
x=j.loc[same,x.columns].copy()
assert not x.duplicated(k).any()
counts=x.groupby('d').size()
for r in audit:r['matched']=int(counts.get(pd.Timestamp(r['date']),0))
print('matched',len(x),'symbols',x.symbol.nunique(),'days',len(counts),'excluded',len(j)-len(x),'2025',sum(x.d.dt.year==2025))
print(pd.DataFrame(audit).status.value_counts())
x[k+['trades','delivered','lakhs','vwap','prev']].to_parquet(out/'delivery.parquet',index=False,compression='zstd')
pd.DataFrame(audit).to_csv(out/'sessions.csv',index=False)
x[x.d.dt.year==2025].to_parquet('local_panel16.parquet',index=False)
