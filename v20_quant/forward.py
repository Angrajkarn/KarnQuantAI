"""Local append-only paper journal for the predeclared ordinary-session rule."""
from pathlib import Path
import json
import hashlib
import sys
import pandas as pd
import numpy as np

RULE = Path(__file__).with_name('protocol.json')
DIGEST = '97969422f9cef62456ebefd7a16819eda5993a7b9673576473c8e827f7599ec5'
IST = 'Asia/Kolkata'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decision(bars,calendar,target,now):
    if digest(RULE.read_bytes())!=DIGEST:
        raise ValueError('protocol changed')
    config = json.loads(RULE.read_text())
    day = pd.Timestamp(target)
    if day != day.normalize() or day < pd.Timestamp(config['start']) or day not in calendar:
        raise ValueError('unregistered session')
    if not calendar.is_unique or not calendar.is_monotonic_increasing:
        raise ValueError('invalid calendar')
    past = calendar[calendar<day][-21:]
    if len(past)!=21 or not bars.index.equals(past) or not bars.symbol.eq('INFY').all():
        raise ValueError('expected 21 consecutive prior INFY bars')
    prices = bars[['o','c']].to_numpy()
    if not np.isfinite(prices).all() or prices.min()<=0:
        raise ValueError('invalid prices')
    now = now.tz_convert(IST)
    if not past[-1].tz_localize(IST)+pd.Timedelta(hours=16) <= now < day.tz_localize(IST):
        raise ValueError('outside pre-session window')
    q = np.floor(10000/bars.c.shift())
    score = int((q*(bars.c-bars.o)>20+.001*q*(bars.c+bars.o)).sum())
    qty = int(10000//bars.c.iloc[-1]) if score>=16 else 0
    return dict(target=str(day.date()),recorded=now.isoformat(),symbol='INFY',qty=qty,
                profitable=score,protocol=DIGEST,source=digest(bars.to_csv().encode()),
                calendar=digest(str(calendar.tolist()).encode()),
                code=digest(Path(__file__).read_bytes()))


def save(path,record):
    with path.open('x') as f:
        json.dump(record,f,sort_keys=True,indent=2)


def settle(signal,evidence,cash,now):
    if signal['protocol']!=DIGEST or evidence['target']!=signal['target'] or evidence['symbol']!='INFY':
        raise ValueError('identity mismatch')
    day = pd.Timestamp(signal['target'],tz=IST)
    if pd.Timestamp(signal['recorded'])>=day or now<day+pd.Timedelta(hours=16):
        raise ValueError('timing')
    q = signal['qty']
    if not q:
        return dict(status='abstain',net=0.,independent=False)
    if not 0<cash<=15000:
        raise ValueError('capital limit')
    if not evidence.get('entry_verified') or not evidence.get('exit_verified') or not evidence.get('source'):
        return dict(status='unverified',net=None,independent=False)
    a,b = evidence['entry'],evidence['exit']
    if not np.isfinite([a,b]).all() or min(a,b)<=0:
        raise ValueError('price')
    if q*a+20+.002*q*a>cash:
        return dict(status='unaffordable',net=0.,independent=False)
    cost = 20+.001*q*(a+b)
    return dict(status='pending_review',net=q*(b-a)-cost,stress=q*(b-a)-2*cost,
                evidence=digest(json.dumps(evidence,sort_keys=True).encode()),independent=False)


if __name__=='__main__':
    folder = Path(sys.argv[1])
    if sys.argv[2]=='record':
        bars = pd.read_csv(folder/'bars.csv',parse_dates=['d'],index_col='d')
        cal = pd.DatetimeIndex(pd.read_csv(folder/'calendar.csv',parse_dates=['d']).d)
        result = decision(bars,cal,sys.argv[3],pd.Timestamp.now(tz=IST))
        save(folder/(result['target']+'.signal.json'),result)
    elif sys.argv[2]=='settle':
        date = str(pd.Timestamp(sys.argv[3]).date())
        signal = json.loads((folder/(date+'.signal.json')).read_text())
        evidence = json.loads((folder/(date+'.evidence.json')).read_text())
        if signal['target']!=date:
            raise ValueError('filename mismatch')
        result = settle(signal,evidence,float(sys.argv[4]),pd.Timestamp.now(tz=IST))
        save(folder/(date+'.review.json'),result)
    else:
        raise ValueError('expected record or settle')
