import unittest
import numpy as np
import pandas as pd
from .store import state,iv,zscore,residual,check,IST
from .intraday import clock,attach,latest


class Tests(unittest.TestCase):
    def setUp(self):
        self.h=pd.DataFrame(dict(symbol=[str(i) for i in range(50)],isin=[str(i) for i in range(50)],
            series='EQ',session=pd.Timestamp('2027-01-01'),known_at=pd.Timestamp('2027-01-01 21:40',tz=IST),
            vintage='first',nifty50=True))
        end=pd.date_range('2027-01-04 09:16',periods=6,freq='min',tz=IST)
        self.b=pd.DataFrame(dict(symbol='0',series='EQ',isin='0',end=end,available_at=end,
            open=99.,high=110.,low=98.,close=np.arange(100.,106.),volume=60.,signed_volume=[60,-60,60,60,60,60]))
        self.cut=end[4]

    def test_vintage(self):
        later=self.h.assign(vintage='later',known_at=self.cut+pd.Timedelta('1min'))
        self.assertEqual(latest(pd.concat([self.h,later]),self.cut,50).vintage.unique().tolist(),['first'])
        with self.assertRaises(ValueError):
            check({'known_at':'2027-01-01T19:00:00+05:30'},'2027-01-01T15:30:00+05:30')

    def test_complete_bucket(self):
        self.assertAlmostEqual(clock(self.b[:2],100)['volume_imbalance'],.2)
        self.assertTrue(np.isnan(clock(self.b[:1],100)['volume_imbalance']))

    def test_future_bar(self):
        a=attach(self.h,self.b,self.cut,{'0':100},50)
        self.b.loc[5,'volume']=50000
        pd.testing.assert_frame_equal(a,attach(self.h,self.b,self.cut,{'0':100},50))
        self.assertEqual(a.completed_buckets.sum(),3)
        self.assertGreater(a.vwap_slope_bp_per_min.iloc[0],0)
        self.assertEqual(a.tod_open.sum(),50)

    def test_unavailable(self):
        self.b.loc[1,'available_at']=self.cut+pd.Timedelta('5min')
        self.assertTrue(attach(self.h,self.b,self.cut,{'0':100},50).completed_buckets.isna().all())

    def test_residual(self):
        rng=np.random.default_rng(4)
        m=pd.Series(rng.normal(size=61))
        peer=pd.Series(rng.normal(size=61))
        r=pd.DataFrame(dict(a=2*m+3*(peer-m),b=peer))
        r.loc[60,'a']+=.25
        x=residual(r,m,pd.Series(dict(a='tech',b='tech')))
        np.testing.assert_allclose(x.loc['a'],[.25,2.,3.])

    def test_history(self):
        x=pd.DataFrame({'a':list(range(20))+[100]})
        self.assertAlmostEqual(zscore(x).a,(100-9.5)/np.std(range(20),ddof=1))

    def test_oi(self):
        self.assertEqual(state(1,-1),'short_covering')
        self.assertEqual(state(-1,1),'short_buildup')
        self.assertIsNone(state(np.nan,1))

    def test_option(self):
        self.assertAlmostEqual(iv(100,100,1,7.9655674554,'CE'),.2)
        self.assertTrue(np.isnan(iv(120,100,1,15,'CE')))

    def test_market_adapter(self):
        from .intraday import from_market
        x=self.b.set_index((self.b.end-pd.Timedelta(minutes=1)).dt.tz_localize(None))
        result=from_market(x,'0','EQ','0',self.b.available_at)
        self.assertEqual(result.end.tolist(),self.b.end.tolist())
