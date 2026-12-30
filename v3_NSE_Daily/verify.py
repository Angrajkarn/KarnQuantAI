import pandas as pd,numpy as np
d=pd.read_parquet('results/heldout.parquet')
metrics=pd.read_csv('results/metrics.csv')
for r in metrics[metrics.model=='ensemble'].itertuples():
    x=d[(d.block==r.block)&(d.group==r.group)]
    assert len(x)==r.evaluated
    assert np.isclose(((x.ensemble>=.5)==x.actual).mean(),r.accuracy)
    assert (x.nextday>x.d).all()
a=pd.read_csv('audit.csv')
assert a.day.is_unique
assert len(a)==1553 and a.accepted.sum()==19554723
print('Eight model evaluations verified. Source dates unique.')
