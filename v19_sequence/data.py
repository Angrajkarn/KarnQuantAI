import hashlib
import numpy as np
import pandas as pd


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected checksum for {path.name}")


def load(root):
    cash, extra, calendar = [root / k for k in ('v4NSE-cash.parquet','v6addE.parquet','calendar.csv')]
    verify(cash,'67c9ded4b0d257c422a5e978cb6df3836c8df025d15da1aed8dea8b0620e63c6')
    verify(extra,'991de845dcb7933524027d7687672b78306650bdfafc2fa7092ba4fc2f9cd193')
    verify(calendar,'48c2a44bbf20fae26b7e2fc82b09b819adcb562c9520c75a0bb30cd0c2e31d2e')
    def read(p):
        return pd.read_parquet(p, filters=[('symbol','==','RELIANCE')])
    a = pd.concat([read(cash),read(extra).loc[lambda z: z.d.eq(pd.Timestamp('2025-02-01'))]]).sort_values('d')
    days = pd.read_csv(calendar,parse_dates=['d']).d
    days = days[days.between(a.d.min(),a.d.max())]
    if not a.d.is_unique or not days.is_monotonic_increasing or not days.is_unique or not a.d.isin(days).all():
        raise ValueError("invalid session index")
    if not ((a.vol>0)&(a.l>0)&(a.l<=a[['o','c']].min(axis=1))&(a.h>=a[['o','c']].max(axis=1))).all():
        raise ValueError("bad bar")
    return a.set_index('d').reindex(days)


def windows(a, n=32):
    r = np.log(a.c/a.o).to_numpy()
    w = np.lib.stride_tricks.sliding_window_view(r,n+1)
    ok = np.isfinite(w).all(axis=1)
    # Previous close sizes the position before next open.
    frame = a.iloc[n:][['o','c']].copy()
    frame['qty'] = np.floor(10000/a.c.shift().iloc[n:])
    frame['y'] = r[n:]
    return w[ok,:-1].astype('float32')*100, frame.loc[ok].copy()
