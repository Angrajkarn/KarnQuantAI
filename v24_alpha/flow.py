"""Private quote-feature extraction only. Never infer stock symbols from numeric tokens."""
import sys,json,zipfile,hashlib,math
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
try:
    from orjson import loads
except ImportError:
    from json import loads


def ofi(prev,now):
    b,a,q,s=now
    ob,oa,oq,os=prev
    return q*(b>=ob)-oq*(b<=ob)-s*(a<=oa)+os*(a>=oa)


def extract(job):
    path,expected=job
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=expected:
            raise ValueError('source changed')
    day=path.stem
    last={}
    # Event sums by token and UTC minute, known only at minute end.
    bins=defaultdict(lambda:[0,0,0.,0.,0.,0.])
    count=Counter()
    with zipfile.ZipFile(path) as z:
        if z.namelist().count(day+'.jsonl')!=1:
            raise ValueError('member')
        with z.open(day+'.jsonl') as src:
            for line in src:
                count['read']+=1
                r=loads(line)
                if not r.get('exchange_timestamp') or not r.get('depth'):
                    continue
                t=datetime.fromisoformat(r['received_at'])
                if t.tzinfo is None:
                    continue
                t=t.astimezone(timezone.utc)
                if t.date().isoformat()!=day or not 225<=t.hour*60+t.minute<600:
                    continue
                e=datetime.fromisoformat(r['exchange_timestamp'])
                if e.tzinfo is None:
                    e=e.replace(tzinfo=timezone.utc)
                if not 0<=(t-e).total_seconds()<=3:
                    continue
                bid,ask=r['depth']['buy'],r['depth']['sell']
                if len(bid)!=5 or len(ask)!=5:
                    continue
                bp=[v['price'] for v in bid]
                ap=[v['price'] for v in ask]
                if not (bp[0]<ap[0] and all(bp[i]>bp[i+1] and ap[i]<ap[i+1] for i in range(4))):
                    continue
                if any(not math.isfinite(v[k]) or v[k]<=0 for v in bid+ask for k in ['price','quantity']):
                    continue
                token=int(r['instrument_token'])
                prior=last.get(token)
                if prior and (prior[0]>=t or prior[1]>e):
                    continue
                b,a=bp[0],ap[0]
                q,s=bid[0]['quantity'],ask[0]['quantity']
                book=(b,a,q,s)
                k=bins[token,int(t.timestamp())//60]
                k[0]+=1
                if prior and (t-prior[0]).total_seconds()<=3:
                    k[1]+=1
                    k[2]+=ofi(prior[2],book)
                    count['transitions']+=1
                last[token]=(t,e,book)
                qb=sum(v['quantity'] for v in bid)
                qa=sum(v['quantity'] for v in ask)
                k[3]+=(qb-qa)/(qb+qa)
                k[4]+=20000*(a-b)/(a+b)
                k[5]+=10000*((a*q+b*s)/(q+s)*2/(a+b)-1)
                count['accepted']+=1
    df=pd.DataFrame([(i,(m+1)*60,n,p,f if p else None,h/n,w/n,v/n)
        for (i,m),(n,p,f,h,w,v) in bins.items()],columns='token known_utc messages transitions ofi imbalance5 spread_bp microprice_offset_bp'.split())
    if df.empty or not count['transitions']:
        raise ValueError('no reliable books')
    df['known_utc']=pd.to_datetime(df.known_utc,unit='s',utc=True)
    df.to_parquet(path.with_suffix('.parquet'),index=False)
    return dict(day=day,sha256=expected,tokens=df.token.nunique(),minutes_by_token=len(df),**count)


if __name__=='__main__':
    jobs=[(Path(sys.argv[1])/name,h) for h,name in (line.split() for line in
          Path(__file__).with_name('tick_hashes.txt').read_text().splitlines())]
    with ProcessPoolExecutor(3) as pool:
        print(json.dumps(list(pool.map(extract,jobs)),indent=2))
