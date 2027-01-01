"""Historical, virtual capital only. No broker client or order endpoint."""
import json
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.metrics import roc_auc_score,brier_score_loss,average_precision_score
OUT=Path('reports')
ML=['Logistic','Forest','XGBoost','LightGBM','CatBoost','Ensemble']
def replay(df,mask,cost=.002,delay=False):
    cash=15000.
    day=week=None
    journal=[]
    for t,r in df.loc[mask].iterrows():
        if t.date()!=day:day=t.date();count=losses=0;start=cash
        if week!=t.isocalendar()[:2]:week=t.isocalendar()[:2];monday=cash
        risk=min(cash*.01,cash-.97*start,cash-.94*monday)
        if count>=4 or losses>=2 or risk<=0:continue
        qty=int(min(cash/(r.entry*(1+cost)),risk/(r.entry*(r.stop_fraction+cost))))
        if qty<1:continue
        ret=r.delayed if delay else r.exit/r.entry-1
        gross=qty*r.entry*ret
        fee=qty*r.entry*cost
        net=gross-fee
        cash+=net
        losses=losses+1 if net<=0 else 0
        count+=1
        journal.append([str(t),r.entered,r.fold,r.regime,r.reason,qty,r.entry,r.exit,gross,fee,net,cash])
    return pd.DataFrame(journal,columns='bar entered fold regime reason qty entry exit gross costs net equity'.split())
def metrics(h,n):
    e=np.r_[15000,h.equity.to_numpy(float)]
    peak=np.maximum.accumulate(e)
    v=h.net.to_numpy(float)
    return dict(trades=len(v),win_pct=100*(v>0).mean() if len(v) else None,coverage=100*len(v)/n,
        net=v.sum(),drawdown=100*((peak-e)/peak).max(),costs=h.costs.sum(),avg=v.mean() if len(v) else None,
        profit_factor=v[v>0].sum()/abs(v[v<0].sum()) if (v<0).any() else None)
def evaluate():
    df=pd.read_csv(OUT/'scores.csv',parse_dates=['bar'],index_col='bar')
    rows=[];journals=[];folds=[];skill=[]
    for method in ML:
        s=df[method]
        skill.append(dict(model=method,auc=roc_auc_score(df.win,s),brier=brier_score_loss(df.win,s),
              average_precision=average_precision_score(df.win,s),max_score=s.max(),prevalence=df.win.mean()))
    masks={m:df[m]>=.55 for m in ML}
    masks.update({'Momentum':df.momentum==1,'Reversion':df.momentum==0,'High score research':df.Ensemble>=.30,'Always long':df.win>=0})
    for method,mask in masks.items():
        h=replay(df,mask)
        if len(h):
            h['model']=method
            journals.append(h)
        row=dict(model=method,signals=int(mask.sum()),**metrics(h,len(df)))
        row['double_cost']=replay(df,mask,.004).net.sum()
        row['delay_proxy']=replay(df,mask,delay=True).net.sum()
        rows.append(row)
        for k,g in df.groupby('fold'):
            part=h[h.fold==k].copy()
            part['equity']=15000+part.net.cumsum()
            folds.append(dict(model=method,fold=k,first=str(g.index.min().date()),last=str(g.index.max().date()),**metrics(part,len(g))))
    for name,data in [('metrics',rows),('skill',skill),('folds',folds)]:
        pd.DataFrame(data).to_csv(OUT/(name+'.csv'),index=False)
    ledger=pd.concat(journals,ignore_index=True)
    ledger.to_csv(OUT/'journal.csv',index=False)
    ledger.groupby(['model','regime']).net.agg(['size','mean','sum']).to_csv(OUT/'regime.csv')
    ledger.groupby(['model',ledger.bar.str[:7]]).net.sum().to_csv(OUT/'monthly.csv')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    print(pd.DataFrame(skill).round(4).to_string(index=False))
if __name__=='__main__':evaluate()
