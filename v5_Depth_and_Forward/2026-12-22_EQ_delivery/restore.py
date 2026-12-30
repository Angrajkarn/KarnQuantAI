"""Rebuild verified feature panel from Drive data without network."""
from pathlib import Path
import pandas as pd
out=Path('out')
k=['symbol','d']
src=['v4NSE-cash.parquet','preveq_20261222.parquet']
if (out/'missing_EQ.parquet').exists():src.append(out/'missing_EQ.parquet')
bars=pd.concat([pd.read_parquet(f) for f in src],ignore_index=True)
f=pd.read_parquet(out/'delivery.parquet')
s=pd.read_csv(out/'sessions.csv',parse_dates=['date'])
assert s.date.is_monotonic_increasing and s.date.is_unique
j=f.merge(bars,on=k,validate='one_to_one')
assert len(j)==len(f)
j['session']=j.d.map(dict(zip(s.date,s.index)))
assert j.session.notna().all()
j.to_parquet('panel.parquet',index=False)
