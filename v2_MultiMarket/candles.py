import httpx,pandas as pd
def history(symbol,t,token):
    cut=t.replace(second=0,microsecond=0)-pd.Timedelta(minutes=1)
    params=dict(exchange='NSE',segment='CASH',groww_symbol='NSE-'+symbol,candle_interval='1minute',start_time=(cut-pd.Timedelta(minutes=60)).strftime('%F %T'),end_time=cut.strftime('%F %T'))
    r=httpx.get('https://api.groww.in/v1/historical/candles',params=params,headers={'Authorization':'Bearer '+token,'X-API-VERSION':'1.0','Accept':'application/json'},timeout=5,follow_redirects=False)
    r.raise_for_status()
    p=r.json()
    if p['status']!='SUCCESS' or int(p['payload']['interval_in_minutes'])!=1:raise ValueError('Feed error')
    rows=[row[:6] for row in p['payload']['candles']]
    b=pd.DataFrame(rows,columns='date open high low close volume'.split())
    b.date=pd.to_datetime(b.date)
    if b.date.dt.tz is not None:b.date=b.date.dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    return b.set_index('date')
