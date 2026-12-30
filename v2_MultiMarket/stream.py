"""Read-only quote polling and strictly virtual cash-equity forward tests."""
import httpx,os,json,sqlite3,time,math,sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
IST=ZoneInfo('Asia/Kolkata')
def quote(segment,symbol,token):
    r=httpx.get('https://api.groww.in/v1/live-data/quote',params={'exchange':'NSE','segment':segment,'trading_symbol':symbol},headers={'X-API-VERSION':'1.0','Authorization':'Bearer '+token,'Accept':'application/json'},timeout=5,follow_redirects=False)
    r.raise_for_status()
    if r.json().get('status')!='SUCCESS':raise ValueError('Feed rejected')
    return r.json()['payload']
def init(db):
    db.executescript("""CREATE TABLE IF NOT EXISTS quotes(symbol,stamp,bid,ask,ltp,volume,primary key(symbol,stamp));
    CREATE TABLE IF NOT EXISTS signals(symbol,stamp,score,primary key(symbol,stamp));
    CREATE TABLE IF NOT EXISTS paper(id integer primary key,symbol,stamp unique,entry,qty,closed,exit,net);""")
def step(db,symbol,p,now,score=None):
    stamp=int(p['last_trade_time'])
    bid,ask,ltp,vol=[float(p[k]) for k in ['bid_price','offer_price','last_price','volume']]
    if not all(map(math.isfinite,[bid,ask,ltp,vol])) or not 0<bid<=ask or ltp<=0 or vol<0 or not 0<=now-stamp<=15000:return 'INVALID_OR_STALE'
    dt=datetime.fromtimestamp(stamp/1000,IST)
    minute=dt.hour*60+dt.minute
    if dt.weekday()>4 or not 555<=minute<930:return 'CLOSED'
    last=db.execute('select max(stamp) from quotes where symbol=?',(symbol,)).fetchone()[0]
    if last and stamp<=last:return 'DUPLICATE'
    db.execute('insert into quotes values(?,?,?,?,?,?)',(symbol,stamp,bid,ask,ltp,vol))
    active=db.execute('select id,symbol,stamp,entry,qty from paper where closed is null').fetchone()
    if active:
        i,s,t,e,q=active
        if s!=symbol:return 'OCCUPIED'
        if stamp-t>960000:return 'GAP_HALT'
        if bid<=e*.9935 or bid>=e*1.015 or stamp-t>=900000 or minute>=915:
            db.execute('update paper set closed=?,exit=?,net=? where id=?',(stamp,bid,(bid-e*1.002)*q,i))
            return 'VIRTUAL_EXIT'
        return 'HOLD'
    if score is None or not symbol.startswith('CASH:'):return 'OBSERVE'
    if not math.isfinite(score) or not 0<=score<=1:return 'INVALID'
    db.execute('insert into signals values(?,?,?)',(symbol,stamp,score))
    if score<.8 or minute>=900 or ask/bid>1.001:return 'WAIT'
    closed=db.execute('select closed,net from paper where closed is not null order by closed').fetchall()
    start=int(dt.replace(hour=0,minute=0,second=0,microsecond=0).timestamp()*1000)
    today=[n for t,n in closed if t>=start]
    week=sum(n for t,n in closed if t>=start-dt.weekday()*86400000)
    cash=15000+sum(n for t,n in closed)
    if len(today)>=4 or (len(today)>=2 and max(today[-2:])<=0) or cash<=13500:return 'RISK_HALT'
    qty=int(min(cash/1.002,min(150,450+sum(today),900+week)/.0085)/ask)
    if qty<1:return 'RISK_HALT'
    db.execute('insert into paper(symbol,stamp,entry,qty) values(?,?,?,?)',(symbol,stamp,ask,qty))
    return 'VIRTUAL_ENTRY'
def poll(symbol):
    token=os.getenv('GROWW_ACCESS_TOKEN')
    if not token:raise SystemExit('No access token. Stopped without connecting.')
    seg,name=symbol.split(':')
    if seg not in ['CASH','FNO']:raise ValueError('Unknown segment')
    db=sqlite3.connect('observation.db');init(db)
    errors=0
    while not Path('HALT').exists():
        dt=datetime.now(IST)
        if dt.weekday()>4 or not 555<=dt.hour*60+dt.minute<930:
            time.sleep(60);continue
        try:
            p=quote(seg,name,token)
            with db:state=step(db,symbol,p,int(time.time()*1000))
            print(dt,state,flush=True);errors=0
        except (httpx.HTTPError,KeyError,TypeError,ValueError):
            errors+=1
            if errors>=3:raise SystemExit('Feed unavailable. Stopped.')
        time.sleep(5)
if __name__=='__main__':poll(sys.argv[1])
