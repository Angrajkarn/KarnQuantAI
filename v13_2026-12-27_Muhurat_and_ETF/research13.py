import pandas as pd,numpy as np,hashlib,json
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for f in ['models.json','indices.parquet','participants.parquet','manifest.csv','forward.csv']:
 assert sha('out/'+f)+'  '+f in Path('v12SHA256SUMS.txt').read_text()
cal=pd.read_csv('v6calendar.csv').query("d>='2026-06-01'").d.tolist()
cal=sorted(cal+['2026-11-08'])
days=[d for d in cal if d>='2026-09-01']
assert days==sorted(set(days))
seen=set(pd.read_csv('out/manifest.csv').sha256)|set(pd.read_csv('v3audit.csv').sha256)
rows=[];log=[]
for d in days:
 f='ind_close_all_'+pd.Timestamp(d).strftime('%d%m%Y')+'.csv'
 p=Path('raw')/f
 h=sha(p);assert h not in seen;seen.add(h)
 a=pd.read_csv(p).iloc[:,:6];a.columns=['name','d','o','h','l','c']
 assert pd.to_datetime(a.d,format='%d-%m-%Y').eq(d).all() and a.name.is_unique
 a.d=d
 for k in 'ohlc':a[k]=pd.to_numeric(a[k],errors='coerce')
 b=a[(a.l>0)&a.o.between(a.l,a.h)&a.c.between(a.l,a.h)&np.isfinite(a.h)]
 rows.append(b);log.append([d,'https://archives.nseindia.com/content/indices/'+f,h,len(a),len(b),0 if d==days[-1] else len(b)])
pd.DataFrame(log,columns='date url sha256 source valid added'.split()).to_csv('v13/manifest.csv',index=False)
new=pd.concat(rows[:-1]);assert not new.duplicated(['name','d']).any()
new.to_parquet('v13/indices.parquet',compression='zstd',index=False)
print(len(new),Path('v13/indices.parquet').stat().st_size)
a=pd.concat([pd.read_parquet('out/indices.parquet')]+rows).query("name=='Nifty 50'").set_index('d').reindex(cal)
p=[pd.read_parquet('out/participants.parquet')]
for k in ['OI','VOL']:
 f='participant_'+k+'.parquet'
 assert sha('add'+f)+'  '+f in Path('addSHA256SUMS.txt').read_text()
 t=pd.read_parquet('add'+f);t['date']=t.date.dt.strftime('%Y-%m-%d');t['metric']=k.lower();p.append(t)
t=pd.read_parquet('eqparticipant_OI.parquet');t['date']=t.date.dt.strftime('%Y-%m-%d');t['metric']='oi';p.append(t)
p.append(pd.read_parquet('v13/participants.parquet'))
p=pd.concat(p).query("product=='Future Index'")
assert not p.duplicated(['date','metric','participant']).any()
g=p.groupby(['date','metric']);assert g.size().eq(4).all() and g.long_contracts.sum().eq(g.short_contracts.sum()).all()
p=p[p.participant=='FII'].copy();p['imb']=(p.long_contracts-p.short_contracts)/(p.long_contracts+p.short_contracts)
x=p.pivot(index='date',columns='metric',values='imb').reindex(cal)
x['ret']=a.c/a.o-1;x['range']=a.h/a.l-1
x['target']=a.index.to_series().shift(-1);x['outcome']=x.ret.shift(-1)
train=x[x.target<'2026-09-01'].dropna();test=x[(x.target>='2026-09-01')&(x.target!='2026-11-08')].dropna()
print(len(train),len(test),set(days)-set(test.target))
pred=test[['target','outcome']].copy();pred['non_up']=0.;pred['always_up']=1.
fits={}
for key,m in json.load(open('out/models.json')).items():
 cols=m['columns'];v=test[cols].values
 pred[key]=1/(1+np.exp(-(((v-m['mean'])/m['scale'])@m['coef']+m['intercept'])))
 s=StandardScaler().fit(train[cols].values)
 model=LogisticRegression(C=.25).fit(s.transform(train[cols].values),train.outcome>0)
 pred[key+'_refit']=model.predict_proba(s.transform(v))[:,1]
 fits[key]=dict(columns=cols,mean=s.mean_.tolist(),scale=s.scale_.tolist(),coef=model.coef_[0].tolist(),intercept=model.intercept_[0])
json.dump(fits,open('v13/refit.json','w'))
etf=pd.concat([pd.read_parquet(f,filters=[('symbol','=','NIFTYBEES')]) for f in ['v4NSE-cash.parquet','baseeq_20261222.parquet']])
etf=etf.set_index(etf.d.dt.strftime('%Y-%m-%d')).reindex(pred.target)
assert etf.o.between(etf.l,etf.h).all() and etf.c.between(etf.l,etf.h).all() and etf.vol.gt(0).all()
res=[]
for k in list(pred.columns[2:]):
 up=pred.outcome>0; signal=pred[k]>=.5
 for mult in [1,2]:
  cash=peak=15000;dd=0;profits=[]
  for i,go in enumerate(signal):
   if not go:continue
   r=etf.iloc[i];qty=int(10000//r.o);cost=mult*(20+.001*qty*(r.o+r.c))
   if qty*r.o+cost>cash:continue
   pnl=qty*(r.c-r.o)-cost;profits.append(pnl);cash+=pnl;peak=max(peak,cash);dd=max(dd,1-cash/peak)
   pred.loc[pred.index[i],k+'_net_'+str(mult)]=pnl
  z=np.array(profits)
  res.append([k,mult,(signal==up).mean(),balanced_accuracy_score(up,signal),len(z),(z>0).mean() if len(z) else None,z.sum(),dd,z.mean() if len(z) else None,z[z>0].sum()/-z[z<0].sum() if (z<0).any() else None])
pred.to_csv('v13/scores.csv')
r=pd.DataFrame(res,columns='rule cost direction balanced fills win net drawdown mean PF'.split());print(r.round(4).to_string(index=False));r.to_csv('v13/results.csv',index=False)
