import pandas as pd,numpy as np,datetime as dt
from sklearn.metrics import balanced_accuracy_score,roc_auc_score,brier_score_loss
from lightgbm import LGBMClassifier
from pathlib import Path
out=Path('out')
x=pd.read_parquet('panel.parquet').sort_values(['symbol','session'])
g=x.groupby('symbol')
x['ret']=x.c/x.prev-1
x['intraday']=x.c/x.o-1
x['amplitude']=x.h/x.l-1
x['location']=(x.c-x.l)/(x.h-x.l+.01)
x['delivery']=x.delivered/x.vol
x['value']=np.log1p(x.lakhs*1e5/x.trades)
x['vw']=x.c/x.vwap-1
for a in ['vol','ret','delivery','trades']:
 avg=g[a].transform(lambda v:v.rolling(10).mean())
 x[a+'_dev']=x[a]-avg if a in ('delivery','ret') else x[a]/avg-1
x['volatility']=g.ret.transform(lambda v:v.rolling(10).std())
x['shares']=10000//x.c
for a in ['session','d','o','c']:x['next_'+a]=g[a].shift(-1)
x=x[(x.session-g.session.shift(9)==9)&(x.lakhs>=1000)&x.c.between(50,5000)].copy()
x['ok']=x.next_session.eq(x.session+1)
x['gross']=(x.next_c-x.next_o)*x.shares
x['cost']=20+.001*(x.next_c+x.next_o)*x.shares
x['up']=x.next_c>x.next_o
x['profit']=x.gross>x.cost
base='intraday amplitude location vol_dev volatility'.split()
extra=base+' delivery delivery_dev trades_dev value vw ret ret_dev'.split()
# Keep previous-close returns available to both models
base+=['ret','ret_dev']
parts=[];latest=pd.Timestamp('2026-12-22')
for start in list(pd.date_range('2026-09-01','2026-12-01',freq='MS'))+[latest]:
 tr=x[x.ok&(x.next_d<start)]
 te=x[(x.d>=start)&(x.d<min(start+pd.offsets.MonthBegin(),latest))].copy() if start!=latest else x[x.d==latest].copy()
 assert len(tr) and len(te) and tr.next_d.max()<te.d.min()
 print(start.date(),len(tr),tr.next_d.max().date(),len(te),te.ok.sum(),flush=True)
 te['constant']=tr.up.mean()
 for name,cols in [('price',base),('enhanced',extra)]:
  for target in ['up','profit']:
   m=LGBMClassifier(n_estimators=60,num_leaves=15,learning_rate=.05,min_child_samples=250,random_state=17,n_jobs=2,verbosity=-1)
   m.fit(tr[cols],tr[target])
   te[name+'_'+target]=m.predict_proba(te[cols])[:,1]
   if start==latest:
    m.booster_.save_model(name+'_'+target+'.txt')
 if start==latest:
  te=te.sort_values(['enhanced_profit','symbol'],ascending=[False,True])
  te['rank']=np.arange(len(te))+1
  te['qualified']=(te['rank']==1)&(te.enhanced_profit>=.8)
  te['frozen_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
  te['target']='next verified NSE cash session open to close'
  te['d symbol shares price_up enhanced_up price_profit enhanced_profit rank qualified frozen_utc target'.split()].to_csv(out/'forecast_EQ.csv',index=False)
  print('prospective',len(te),te.enhanced_profit.max(),te.qualified.sum())
 else:parts.append(te)
t=pd.concat(parts);v=t[t.ok]
print('coverage',len(v),len(t),t.d.nunique(),v.symbol.nunique())
for c in ['constant','price_up','enhanced_up','price_profit','enhanced_profit']:
 y=v.profit if 'profit' in c else v.up
 print(c,'accuracy balanced AUC Brier',np.mean((v[c]>=.5)==y),balanced_accuracy_score(y,v[c]>=.5),roc_auc_score(y,v[c]),brier_score_loss(y,v[c]))
logs=[]
for name in ['lakhs','price_profit','enhanced_profit','qualified']:
 c=name if name!='qualified' else 'enhanced_profit'
 picks=t.sort_values(['d',c,'symbol'],ascending=[True,False,True]).drop_duplicates('d')
 if name=='qualified':picks=picks[picks[c]>=.8]
 for mult in [1,2]:
  cash=peak=15000;dd=0;results=[]
  for r in picks.itertuples():
   pnl=np.nan
   if r.ok and r.next_o*r.shares+mult*(20+.001*r.next_o*r.shares)<=cash:
    pnl=r.gross-mult*r.cost;cash+=pnl;peak=max(cash,peak);dd=max(dd,1-cash/peak);results.append(pnl)
   logs.append([name,mult,r.d,r.symbol,r.shares,getattr(r,c),r.ok,pnl,cash])
  a=np.array(results)
  print(name,mult,len(picks),len(a),'win%,net,DD%,PF,mean',*(np.round([(a>0).mean()*100,a.sum(),100*dd,a[a>0].sum()/-a[a<0].sum() if (a<0).any() else np.nan,a.mean()],4) if len(a) else ['NA',0,0,'NA','NA']))
pd.DataFrame(logs,columns='rule multiplier signal_date symbol shares score matched pnl cash'.split()).to_csv(out/'simulations.csv',index=False)
# Paired circular block bootstrap. Use whole signal days to preserve cross-sectional dependence.
daily=pd.DataFrame({'d':v.d,'lift':((v.enhanced_up>=.5)==v.up).astype(int)-((v.price_up>=.5)==v.up).astype(int),
'brier_change':(v.enhanced_profit-v.profit.astype(int))**2-(v.price_profit-v.profit.astype(int))**2}).groupby('d').mean()
rng=np.random.default_rng(37)
n=len(daily)
idx=((rng.integers(0,n,(5000,(n+4)//5,1))+np.arange(5))%n).reshape(5000,-1)[:,:n]
for c in daily.columns:
 z=daily[c].to_numpy()
 print(c,'equal day mean, 95% five-day block interval',z.mean(),np.quantile(z[idx].mean(axis=1),[.025,.975]))
daily.to_csv('out/day_effects.csv')
