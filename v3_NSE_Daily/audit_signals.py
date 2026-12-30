import pandas as pd,numpy as np
d=pd.read_parquet('results/heldout.parquet')
d=d[d.group=='options'].copy()
s=d[(d.ensemble<=.2)|(d.ensemble>=.8)].copy()
s['correct']=(s.ensemble>=.5)==s.actual
s['expiry_session']=s.expiry==s.nextday
s['flat']=s.entry==s.exit_price
s['down']=s.exit_price<s.entry
s.to_csv('results/high_confidence_audit.csv',index=False)
for name,g in [('pooled',s),('last',s[s.block=='2026-08-01']),('nonexpiry',s[~s.expiry_session]),('premium >= 5',s[s.entry>=5])]:
 print(name,len(g),g.d.nunique(),g.correct.sum(),g.expiry_session.sum(),g.flat.sum(),g.down.sum(),(g.ensemble>=.8).sum())
print('Most concentrated dates',s.d.value_counts().head())
print('Expiry control',d.loc[d.expiry==d.nextday,'actual'].eq(False).mean())
print('Coverage',len(s)/len(d))
