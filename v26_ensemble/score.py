"""Offline opt-in scoring. Uses a private, authorized 21-session window."""
from pathlib import Path
import sys,json
import pandas as pd
from v25_regime.forward import raw
from v25_regime.core import features
from .model import restore,predict,join,diagnostic
from .bolt import attach,load


def compute(checkpoint,trained,reports,calendar):
    days,b,idx,hashes=raw(reports,calendar)
    a,_=features(b,idx)
    a=a[a.day.isna()].copy()
    q=attach(load(checkpoint),b,a)
    out=predict(restore(trained),join(a,q))
    return out,dict(as_of=str(days[-1].date()),eligible=len(out),status='research only',
                    recorded=pd.Timestamp.now(tz='Asia/Kolkata').isoformat(),
                    sources=hashes,choices=diagnostic(out))


if __name__=='__main__':
    out,record=compute(*map(Path,sys.argv[1:5]))
    with Path(sys.argv[5]).open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)
