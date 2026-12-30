from forward import *
from validate import check_feed
check_feed()
s=Scorer()
q=pd.read_csv('results/equity.csv')
r=q[q.symbol=='INFY'].iloc[0]
t=pd.Timestamp(r.d)+pd.Timedelta(minutes=616+120*int(r.slot))
bars=pd.read_parquet('data/INFY.parquet').set_index('date')
assert abs(s(bars,t)-r['mean'])<1e-5
try:s(bars.iloc[:1],t)
except ValueError:pass
else:raise AssertionError()
print('Scorer matched historical held-out INFY row and rejected incomplete bars.')
from unittest.mock import patch
import httpx
rows=bars.loc[t-pd.Timedelta(minutes=61):t-pd.Timedelta(minutes=2)]
data=[[i.isoformat(),*r.tolist()] for i,r in rows.iterrows()]
class Mock:
    def raise_for_status(self):pass
    def json(self):return dict(status='SUCCESS',payload={'candles':data,'interval_in_minutes':1})
with patch.object(httpx,'get',return_value=Mock()) as api:
    assert abs(s(history('INFY',t,'test'),t)-r['mean'])<1e-5
    assert api.call_args.args[0].endswith('/historical/candles')
print('Mock Groww OHLCV adapter passed.')
