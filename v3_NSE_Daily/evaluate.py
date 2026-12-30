import pandas as pd,numpy as np
from pathlib import Path
out=Path('results')
d=pd.read_parquet(out/'heldout.parquet')
m=pd.read_csv(out/'metrics.csv')
assert not d.duplicated(['d','group','symbol','side']).any()
assert (d.nextday>d.d).all() and d.ensemble.between(0,1).all()
a=pd.read_csv('audit.csv')
assert a.day.is_unique
print(len(a),a.day.min(),a.day.max(),a.accepted.sum(),a.source_rows.sum())
print('direct days',(a.source.str.startswith('source/')).sum())
print(m[m.block=='2026-08-01'].round(5).to_string(index=False))
q=d[(d.group=='options')&(d.block=='2026-08-01')].copy()
# Maximum paid premium including an illustrative round-trip cost and friction.
q['fee']=60+.005*(q.entry+q.exit_price)*q.lot
q['risk']=60+1.01*q.entry*q.lot
q['pnl']=(q.exit_price-q.entry)*q.lot-q.fee
# Select only from signal-time data. No reselection after failed budget or missing price.
s=pd.read_parquet(out/'selected.parquet')
print('missing outcomes',s.entry.isna().sum())
for threshold in [.8,.55,.50]:
    candidates=q[q.ensemble>=threshold]
    eligible=candidates[(candidates.lot==candidates.next_lot)&(candidates.risk<=150)]
    print('Diagnostic only, threshold',threshold,'signals',len(candidates),'within full premium risk',len(eligible))
    if len(eligible):print('Eligible only, not portfolio',eligible.pnl.describe())
rng=np.random.default_rng(145)
for group,g in d[d.block=='2026-08-01'].groupby('group'):
    correct=((g.ensemble>=.5)==g.actual)
    stats=correct.groupby(g.d).agg(['sum','count']).values
    boot=stats[rng.integers(len(stats),size=(3000,len(stats)))].sum(axis=1)
    print(group,'test days',len(stats),'95pct day bootstrap',np.quantile(boot[:,0]/boot[:,1],[.025,.975]))
