from learn import *
from stream import init,step,IST
from datetime import datetime
import sqlite3
def check_feed():
    db=sqlite3.connect(':memory:');init(db)
    stamp=int(datetime(2026,2,2,10,16,tzinfo=IST).timestamp()*1000)
    p=dict(last_trade_time=stamp,bid_price=99.95,offer_price=100.,last_price=100.,volume=10000)
    s='CASH:INFY'
    with db:
        assert step(db,s,p,stamp+16000,.9)=='INVALID_OR_STALE'
        assert step(db,'FNO:DEMO',p,stamp,.9)=='OBSERVE'
        assert step(db,s,p,stamp,.9)=='VIRTUAL_ENTRY'
        assert step(db,s,p,stamp,.9)=='DUPLICATE'
        p.update(last_trade_time=stamp+900000,bid_price=101.,offer_price=101.05)
        assert step(db,s,p,stamp+900000)=='VIRTUAL_EXIT'
        assert db.execute('select count(*) from paper where closed is not null').fetchone()[0]==1
    print('Synthetic quotes: stale, derivative exclusion, entry, duplicate and exit checks passed')
def replay():
    z=pd.read_csv('results/equity.csv')
    z['ist']=pd.to_datetime(z.d)+pd.to_timedelta(616+120*z.slot,unit='m')
    for threshold in [.80,.55,.50]:
        top=z[z['mean']>=threshold].sort_values(['ist','mean','symbol'],ascending=[True,False,True]).drop_duplicates('ist')
        cash=15000;ledger=[];day=week=None
        for r in top.itertuples():
            t=r.ist
            if t.date()!=day:day=t.date();loss=0;op=cash
            if t.isocalendar()[:2]!=week:week=t.isocalendar()[:2];wk=cash
            if cash<=13500 or loss>=2 or cash<=op*.97 or cash<=wk*.94:continue
            qty=int(cash*.25/r.entry)
            if qty==0:continue
            gross=qty*(r.exit_price-r.entry)
            cost=qty*r.entry*.002
            net=gross-cost;cash+=net;loss=loss+1 if net<=0 else 0
            ledger.append(dict(t=t,symbol=r.symbol,qty=qty,gross=gross,cost=cost,net=net,cash=cash))
        if ledger:pd.DataFrame(ledger).to_csv('results/virtual_'+str(threshold)+'.csv',index=False)
        print('virtual only',threshold,len(ledger),sum(t['net']>0 for t in ledger),round(cash,2))
def verify(kind):
    X,m=load(kind=='options')
    s=json.load(open(out/(kind+'.json')))
    test=np.flatnonzero(m.d>=pd.Timestamp(s['test_from']))
    ck=torch.load(out/(kind+'.pt'),weights_only=True)
    net=PatchEncoder();net.load_state_dict(ck['state']);net.eval()
    x=((torch.tensor(X[test])-ck['mean'])/ck['std']).clip(-8,8)
    with torch.no_grad():p=torch.cat([net(b).sigmoid() for b in x.split(384)]).numpy()
    t=m.iloc[test].copy();t['pred']=p
    old=pd.read_csv(out/(kind+'.csv'),keep_default_na=False,dtype={'expiry':str},parse_dates=['d'])
    join=t.merge(old,on=['symbol','expiry','strike','side','d','slot'],validate='one_to_one')
    assert len(join)==len(old)==len(test)
    np.testing.assert_allclose(join.pred,join.patch,atol=1e-6)
    print(kind,len(test),'scores reproduced')
if __name__=='__main__':
    check_feed();replay()
    for name in ['equity','options']:verify(name)
