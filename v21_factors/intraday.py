"""Attach point-in-time regular-session bars to the most recent known vintage."""
import numpy as np
import pandas as pd
from .store import IST, KEY, require


def times(s):
    require(all(pd.Timestamp(v).tz is not None for v in s),'naive timestamp')
    return pd.to_datetime(s,utc=True).dt.tz_convert(IST)


def latest(history,cutoff,universe=500):
    t=pd.Timestamp(cutoff)
    require(t.tz is not None and universe in (50,100,500),'cutoff or universe')
    a=history.copy()
    a['known_at']=times(a.known_at)
    a=a[a.known_at<=t]
    require(not a.empty,'no available vintage')
    a=a[a.session==a.session.max()]
    a=a[a.known_at==a.known_at.max()]
    require(a.vintage.nunique()==1 and not a.duplicated(KEY).any(),'ambiguous vintage')
    a=a[a[f'nifty{universe}']].copy()
    require(len(a)==universe,'incomplete snapshot')
    return a


def clock(b,bucket):
    require(bucket>0 and np.isfinite(bucket),'volume bucket')
    vol=b.volume.to_numpy(float)
    require(np.isfinite(vol).all() and (vol>0).all(),'volume')
    price=b.vwap if 'vwap' in b else (b.high+b.low+b.close)/3
    require(price.gt(0).all() and price.between(b.low,b.high).all() and
            b.open.between(b.low,b.high).all() and b.close.between(b.low,b.high).all(),'invalid bar')
    vw=(price*vol).cumsum()/vol.cumsum()
    slope=np.nan
    if len(vw)>=5:
        slope=np.polyfit(np.arange(5),np.log(vw.iloc[-5:]),1)[0]*10000
    if 'signed_volume' in b:
        signed=b.signed_volume.to_numpy(float)
        require((abs(signed)<=vol).all(),'signed flow')
    else:
        signed=np.sign((b.close-b.open).to_numpy())*vol
    end=vol.cumsum()
    count=int(end[-1]//bucket)
    # Constant signed fraction inside a bar. Carry overflow, discard partial tail.
    overlap=np.maximum(0,np.minimum(end,count*bucket)-np.maximum(end-vol,(count-1)*bucket))
    imbalance=float((overlap*signed/vol).sum()/bucket) if count else np.nan
    return dict(vwap_slope_bp_per_min=slope,volume_imbalance=imbalance,completed_buckets=count,
                vwap_proxy='vwap' not in b,flow_proxy='signed_volume' not in b)


def attach(history,bars,cutoff,buckets,universe=500):
    """buckets is an ISIN -> fixed shares mapping frozen before the session."""
    t=pd.Timestamp(cutoff)
    a=latest(history,t,universe)
    t=t.tz_convert(IST)
    start=t.normalize()+pd.Timedelta(hours=9,minutes=15)
    require(start<=t<=start+pd.Timedelta(minutes=375),'regular session only')
    b=bars.copy()
    for k in ['end','available_at']:
        b[k]=times(b[k])
    b=b[(b.end>start)&(b.end<=t)&(b.available_at<=t)]
    require((b.end<=b.available_at).all() and not b.duplicated(KEY+['end','available_at']).any(),'timestamp')
    b=b.sort_values('available_at').drop_duplicates(KEY+['end'],keep='last').sort_values('end')
    b=b.merge(a[KEY],on=KEY,validate='many_to_one').sort_values('end')
    metrics=[]
    for isin,g in b.groupby('isin'):
        expected=pd.date_range(start+pd.Timedelta(minutes=1),t.floor('min'),freq='min')
        if isin not in buckets or not pd.DatetimeIndex(g.end).equals(expected):
            continue
        metrics.append(dict(isin=isin,**clock(g,buckets[isin])))
    cols=['isin','vwap_slope_bp_per_min','volume_imbalance','completed_buckets','vwap_proxy','flow_proxy']
    a=a.merge(pd.DataFrame(metrics,columns=cols),on='isin',how='left',validate='one_to_one')
    a['asof']=t
    minute=(t-start).total_seconds()/60
    a['tod_open']=int(minute<60)
    a['tod_middle']=int(60<=minute<315)
    a['tod_close']=int(minute>=315)
    return a


def from_market(minutes,symbol,series,isin,received):
    """Adapt raw market.py minute starts without its full-session selection."""
    x=minutes.reset_index(drop=True).copy()
    starts=pd.DatetimeIndex(minutes.index)
    starts=starts.tz_localize(IST) if starts.tz is None else starts.tz_convert(IST)
    x['end']=starts+pd.Timedelta(minutes=1)
    x['available_at']=list(received)
    return x.assign(symbol=symbol,series=series,isin=isin)
