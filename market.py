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
def outcomes(m,idx,delay=1):
    # Signals indexed by bar start. Enter one minute after bar completes.
    k=m.index.get_indexer(idx)+5+delay
    if delay<0 or (k<5).any() or not (m.index[k+14].normalize()==idx.normalize()).all():raise ValueError('Invalid horizon')
    entry=m.open.values[k]
    price=m.close.values[k+14].copy()
    age=np.full(len(k),15)
    reason=np.full(len(k),'time',dtype='U8')
    stop=entry*.9935
    target=entry*1.015
    for j in range(15):
        hit=(m.low.values[k+j]<=stop)&(reason=='time')
        price[hit]=np.minimum(stop,m.open.values[k+j])[hit]
        reason[hit]='stop'
        win=(m.high.values[k+j]>=target)&(reason=='time')
        price[win]=target[win]
        reason[win]='target'
        age[hit|win]=j+1
    return pd.DataFrame(dict(entry=entry,exit=price,reason=reason,minutes=age,entered=m.index[k]),index=idx)
