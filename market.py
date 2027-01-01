"""RELIANCE research. Local IST timestamps denote bar starts."""
import hashlib, urllib.request
from pathlib import Path
import numpy as np
import pandas as pd
URL='https://huggingface.co/datasets/BharathPESU/nifty50-1min-data/resolve/fdad5c0686232eb49cf3f0036c575f67630bf744/RELIANCE_minute.csv'
HASH='bf8b10fecfe63cd21ae658fb97536a7c2ab82076c9bebfc0e9af112132500578'
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def acquire():
    p=Path('reliance.csv')
    if not p.exists():
        tmp=p.with_suffix('.part')
        urllib.request.urlretrieve(URL,tmp)
        if digest(tmp)!=HASH: raise ValueError('Snapshot changed')
        tmp.rename(p)
    if digest(p)!=HASH: raise ValueError('Incorrect snapshot')
    return pd.read_csv(p,parse_dates=['date']).set_index('date').sort_index()
def clean(a):
    if not a.index.is_unique or not a.index.is_monotonic_increasing: raise ValueError('Duplicate or unordered data')
    d=a.index.normalize()
    good=(np.isfinite(a).all(axis=1)&(a.volume>0)&(a.low>0)&(a.low<=a[['open','close']].min(axis=1))&(a.high>=a[['open','close']].max(axis=1))&
          (a.index==d+pd.Timedelta(minutes=555)+pd.to_timedelta(a.groupby(d).cumcount(),unit='min')))
    take=good.groupby(d).transform('all')&(a.volume.groupby(d).transform('size')==375)
    b=a[take]
    bars=b.groupby(b.index.floor('5min')).agg(dict(open='first',high='max',low='min',close='last',volume='sum'))
    return b,bars,sorted(set(d)-set(b.index.normalize()))
def features(b):
    day=b.index.normalize()
    c=b.close
    def lag(x,n):return x.groupby(day).shift(n)
    def roll(x,n,op):
        return getattr(x.groupby(day).rolling(n,min_periods=n),op)().droplevel(0)
    r=c/lag(c,1)-1
    z={'body':c/b.open-1,'range':(b.high-b.low)/c,'upper':(b.high-np.maximum(c,b.open))/c,
       'lower':(np.minimum(c,b.open)-b.low)/c,'clock':b.groupby(day).cumcount()/75,
       'vwap':c/(((b.high+b.low+c)/3*b.volume).groupby(day).cumsum()/b.volume.groupby(day).cumsum())-1,
       'session':c/b.open.groupby(day).transform('first')-1}
    for n in [2,3,4,5,6,7,8,9,10,11,12]:
        avg=roll(c,n,'mean')
        hi=roll(b.high,n,'max')
        lo=roll(b.low,n,'min')
        for key,v in dict(ret=c/lag(c,n)-1,vol=roll(r,n,'std'),sma=c/avg-1,
           rvol=b.volume/roll(b.volume,n,'mean'),width=(hi-lo)/c,dist=c/hi-1,
           pos=(c-lo)/(hi-lo+1e-9),up=roll((r>0).astype(float),n,'mean'),
           atr=roll(z['range'],n,'mean'),flow=roll(np.sign(r)*b.volume,n,'sum')/roll(b.volume,n,'sum'),
           strength=roll(r,n,'sum')/(roll(r.abs(),n,'sum')+1e-9),body=roll(z['body'],n,'mean'),
           wk=roll(z['upper']-z['lower'],n,'mean'),weighted=c/(roll(c*b.volume,n,'sum')/roll(b.volume,n,'sum'))-1).items():
            z[key+str(n)]=v
    return pd.DataFrame(z,index=b.index)


def widths(sigma,horizon=15,k1=1.5,k2=1.):
    """Volatility per bar in fractional units. Horizon in matching bars."""
    s=np.asarray(sigma,dtype=float)
    if (not isinstance(horizon,(int,np.integer)) or horizon<1 or
            not np.isfinite([k1,k2]).all() or min(k1,k2)<=0 or
            not np.isfinite(s).all() or (s<=0).any()):
        raise ValueError('Invalid volatility, horizon or multiplier')
    scale=s*np.sqrt(horizon)
    if (scale*max(k1,k2)>=1).any():
        raise ValueError('Barrier outside price domain')
    return k1*scale,k2*scale


def outcomes(m,idx,delay=1,horizon=15,k1=1.5,k2=1.,side=1,sigma=None):
    """Five-minute signals. Completed minute returns only. Adverse touch first."""
    if not m.index.is_unique or not m.index.is_monotonic_increasing or not idx.is_unique:
        raise ValueError('Ambiguous time index')
    pos=m.index.get_indexer(idx)
    k=pos+5+delay
    if (not isinstance(delay,int) or delay<0 or not isinstance(horizon,int) or horizon<1 or
            (pos<0).any() or (k+horizon>len(m)).any()):
        raise ValueError('Invalid horizon')
    end=m.index[k+horizon-1]
    if not ((end-idx==pd.Timedelta(minutes=4+delay+horizon)) &
            (end.normalize()==idx.normalize())).all():
        raise ValueError('Gap or overnight horizon')
    if sigma is None:
        r=np.log(m.close/m.open)
        sigma=r.groupby(m.index.normalize()).transform(
            lambda z:z.ewm(span=30,min_periods=5,adjust=False).std()).values[pos+4]
    if isinstance(sigma,pd.Series):
        sigma=sigma.reindex(idx).values
    if isinstance(side,pd.Series):
        side=side.reindex(idx).values
    sign=np.broadcast_to(side,len(idx))
    if not np.isin(sign,[-1,1]).all():
        raise ValueError('Invalid direction')
    up,dn=widths(np.broadcast_to(sigma,len(idx)),horizon,k1,k2)
    entry=m.open.values[k].astype(float)
    price=m.close.values[k+horizon-1].astype(float)
    age=np.full(len(k),horizon)
    reason=np.full(len(k),'time',dtype='U8')
    stop=entry*(1-sign*dn)
    target=entry*(1+sign*up)
    for j in range(horizon):
        o,h,l,c=[m[col].values[k+j] for col in ('open','high','low','close')]
        if not ((l>0)&(l<=np.minimum(o,c))&(h>=np.maximum(o,c))&np.isfinite(h)).all():
            raise ValueError('Invalid execution bar')
        # Opening gaps resolve before ambiguous intrabar highs/lows.
        hit=(sign*(o-stop)<=0)&(reason=='time')
        price[hit]=o[hit]
        reason[hit]='stop'
        win=(sign*(o-target)>=0)&(reason=='time')
        price[win]=target[win]
        reason[win]='target'
        loss=(np.where(sign==1,l<=stop,h>=stop))&(reason=='time')
        price[loss]=stop[loss]
        reason[loss]='stop'
        gain=np.where(sign==1,h>=target,l<=target)&(reason=='time')
        price[gain]=target[gain]
        reason[gain]='target'
        age[hit|win|loss|gain]=j+1
    return pd.DataFrame(dict(entry=entry,exit=price,reason=reason,minutes=age,
        entered=m.index[k],stop_fraction=dn,target_fraction=up,side=sign,
        gross_return=sign*(price/entry-1)),index=idx)
