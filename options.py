"""Historical contract quote research only. Never infer premiums from underlying candles."""
import pandas as pd
import numpy as np
def inspect_chain(file,as_of):
    q=pd.read_csv(file,parse_dates=['time','expiry'])
    cols=['strike','lot','bid','ask','oi','iv']
    if not np.isfinite(q[cols]).all().all() or (q[cols]<0).any().any():raise ValueError('Invalid quote')
    if not q.side.isin(['CE','PE']).all() or (q.ask<q.bid).any() or (q.lot<1).any() or (q.strike<=0).any():raise ValueError('Invalid contract')
    keys=['underlying','expiry','strike','side']
    if q.duplicated(keys+['time']).any():raise ValueError('Ambiguous quote')
    t=pd.Timestamp(as_of)
    q=q[(q.time<=t)&(q.time>=t-pd.Timedelta(seconds=30))&(q.expiry>=t.normalize())].sort_values('time').drop_duplicates(keys,keep='last')
    if q.empty:raise ValueError('No fresh quotes for this historical timestamp')
    q['spread']=q.ask-q.bid
    q['lot_premium']=q.ask*q.lot
    q['put_oi']=q.oi.where(q.side=='PE',0)
    q['call_oi']=q.oi.where(q.side=='CE',0)
    total=q.groupby(['underlying','expiry'])[['put_oi','call_oi']].sum()
    total['pcr']=total.put_oi/total.call_oi.replace(0,np.nan)
    return q,total
