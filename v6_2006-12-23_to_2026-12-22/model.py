from pathlib import Path
import duckdb,glob,pandas as pd,numpy as np,datetime as dt
from sklearn.metrics import balanced_accuracy_score,roc_auc_score
from lightgbm import LGBMClassifier
db=duckdb.connect()
db.execute("set threads=2; set memory_limit='3GB';set preserve_insertion_order=false")
db.execute("create table cal as select d::date d,lead(d::date) over(order by d) nd from read_csv_auto('out/calendar.csv')")
results=[];journal=[];scores=[]
for k in 'EFO':
 paths={'E':sorted(glob.glob('equity*.parquet'))+['../v4NSE-cash.parquet','../preveq_20261222.parquet'],'F':['oldf.parquet'],'O':sorted(glob.glob('options*.parquet'))}[k]+glob.glob('latest'+k+'*.parquet')+glob.glob('out/add'+k+'.parquet')
 spec="'EQ' typ,d::date expiry,0 strike,'' opt" if k=='E' else "type typ,expiry::date expiry,0 strike,'' opt" if k=='F' else 'type typ,expiry::date expiry,strike,side opt'
 db.execute(f"create or replace view bars as select symbol,d::date d,o,h,l,c,vol,{spec} from read_parquet({paths},union_by_name=true)")
 size='vol*c' if k=='E' else 'vol'
 filt="true" if k=='E' else 'expiry-d between 3 and 45'
 db.execute(f"""create or replace table picks as select *,row_number() over(partition by d order by liq desc,symbol,opt,expiry,strike) rk from
 (select *,{size} liq from bars where {filt} qualify row_number() over(partition by d,symbol,opt order by vol desc,expiry,strike)=1) qualify rk<=100""")
 t=db.execute("""select p.*,cal.nd,b.o entry,b.c exit_price from picks p join cal on p.d=cal.d left join bars b on b.d=cal.nd and cal.nd-p.d<=4 and p.symbol=b.symbol and p.typ=b.typ and p.opt=b.opt and p.strike=b.strike and (p.typ='EQ' or p.expiry=b.expiry) order by p.d,p.rk""").df()
 assert not t.duplicated(['d','rk']).any()
 t['r']=t.c/t.o-1;t['amp']=t.h/t.l-1;t['loc']=(t.c-t.l)/(t.h-t.l+.01);t['activity']=np.log1p(t.vol)
 t['breadth']=(t.r>0).groupby(t.d).transform('mean')
 t['market']=t.groupby('d').r.transform('median')
 t['days']=(t.expiry-t.d).dt.days;t['put']=t.opt.str.startswith('P').astype(int)
 t['up']=t.exit_price>t.entry
 cols='r amp loc activity rk breadth market days put'.split()
 tr=t[(t.nd<'2024-01-01')&t.entry.notna()]
 te=t[(t.d>='2024-01-01')&(t.d<'2026-12-22')].copy()
 assert tr.nd.max()<te.d.min()
 m=LGBMClassifier(n_estimators=70,num_leaves=15,learning_rate=.05,random_state=19,n_jobs=2,verbosity=-1)
 m.fit(tr[cols],tr.up);m.booster_.save_model('model'+k+'.txt')
 te['score']=m.predict_proba(te[cols])[:,1]
 v=te[te.entry.notna()];y=v.up
 results.append(dict(group=k,start=tr.d.min(),train=len(tr),eligible=len(te),matched=len(v),days=v.d.nunique(),majority=((tr.up.mean()>=.5)==y).mean(),accuracy=((v.score>=.5)==y).mean(),balanced=balanced_accuracy_score(y,v.score>=.5),auc=roc_auc_score(y,v.score)))
 print(results[-1],flush=True)
 if k=='E':
  for rule in ['liq','score']:
   top=te.sort_values(['d',rule,'symbol'],ascending=[True,False,True]).drop_duplicates('d')
   for mult in [1,2]:
    cash=peak=15000.;dd=0;pnls=[]
    for r in top.itertuples():
     q=int(10000/r.c);pnl=np.nan
     if q>0 and r.entry*q+mult*(20+.001*r.entry*q)<=cash:
      pnl=q*(r.exit_price-r.entry)-mult*(20+.001*q*(r.exit_price+r.entry));cash+=pnl;peak=max(peak,cash);dd=max(dd,1-cash/peak);pnls.append(pnl)
     journal.append([rule,mult,r.d,r.nd,r.symbol,r.entry,r.exit_price,q,pnl,cash])
    a=np.array(pnls);print(rule,mult,len(a),(a>0).mean(),a.sum(),dd,a.mean(),a[a>0].sum()/-a[a<0].sum(),flush=True)
pd.DataFrame(results).to_csv('out/metrics.csv',index=False)
pd.DataFrame(journal,columns='rule multiplier signal outcome symbol entry exit shares pnl cash'.split()).to_csv('out/paper.csv',index=False)
