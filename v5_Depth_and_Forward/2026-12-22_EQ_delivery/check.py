import pandas as pd,numpy as np
from pathlib import Path
out=Path('out')
a=pd.read_csv(out/'sessions.csv');print(a.status.value_counts());print('exclusions',a['eq'].sum()-a.accepted.sum())
p=pd.read_parquet(out/'delivery.parquet');assert not p.duplicated(['d','symbol']).any()
assert len(p)==a.accepted.sum()
f=pd.read_csv(out/'forecast_EQ.csv');assert f.symbol.is_unique and f.d.eq('2026-12-22').all()
t=pd.read_csv(out/'simulations.csv')
for (rule,m),g in t.groupby(['rule','multiplier']):
 assert g.signal_date.is_unique and np.allclose(g.pnl.fillna(0).cumsum()+15000,g.cash)
 print(rule,m,round(g.pnl.sum(),2),g.pnl.count())
print('total storage',2398787767+sum(i.stat().st_size for i in out.glob('*.parquet')))
