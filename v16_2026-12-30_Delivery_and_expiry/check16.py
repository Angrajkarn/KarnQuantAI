from pathlib import Path
import pandas as pd,numpy as np,joblib
exec(Path('model16.py').read_text().split('tr=a[')[0])
models=joblib.load('v16/models.joblib')
te=a[a.outcome_date>='2025-06-01']
test=eligible[eligible.target>=te.target.min()].copy()
for k,m in models.items():test[k]=m.predict_proba(test[m.feature_names_in_])[:,1]
miss=test.merge(te[['target','symbol']],how='left',indicator=True)
for col in ['base_profit','flow_profit','lakhs']:
 top=miss.sort_values(['target',col,'symbol'],ascending=[True,False,True]).drop_duplicates('target')
 print(col,top[col].max(),top[top._merge!='both'][['symbol','d']])
test[['d','target','symbol',*models]].to_parquet('v16/all_candidates.parquet',index=False,compression='zstd')
# Freeze rank on all candidates before checking exit availability.
te=test.merge(te[['target','symbol','entry','exit','outcome_date','gross','cost']],how='left',validate='one_to_one')
log=[];stats=[]
for rule,col in [('turnover','lakhs'),('base','base_profit'),('flow','flow_profit'),('threshold','flow_profit')]:
 top=te.sort_values(['target',col,'symbol'],ascending=[True,False,True]).drop_duplicates('target')
 if rule=='threshold':top=top[top.flow_profit>=.80]
 for scale in [1,2]:
  cash=peak=15000;dd=0;net=[]
  for r in top.itertuples():
   if pd.isna(r.entry):continue
   if r.entry*r.qty+scale*r.cost>cash:continue
   pnl=r.gross-scale*r.cost;cash+=pnl;peak=max(cash,peak);dd=max(dd,1-cash/peak);net.append(pnl)
   log.append([rule,scale,r.outcome_date,r.symbol,r.qty,pnl,cash])
  z=np.array(net);stats.append([rule,scale,len(z),sum(z>0),(z>0).mean() if len(z) else None,z.sum(),dd,z.mean() if len(z) else None,z[z>0].sum()/-z[z<0].sum() if (z<0).any() else None])
s=pd.DataFrame(stats,columns='rule costs trades wins win_rate pnl drawdown expectancy profit_factor'.split());print(s.round(4).to_string(index=False));s.to_csv(out/'simulations.csv',index=False)
pd.DataFrame(log,columns='rule costs date symbol qty net balance'.split()).to_csv(out/'ledger.csv',index=False)
