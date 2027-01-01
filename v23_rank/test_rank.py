import unittest
import numpy as np
import pandas as pd
from .model import enhance,residuals,INPUT,RankStack
from .data import BENCH


class Checks(unittest.TestCase):
    def setUp(self):
        days=pd.bdate_range('2025-01-01',periods=25)
        rng=np.random.default_rng(23)
        self.b=pd.DataFrame(rng.normal(0,.01,(25,len(BENCH))),columns=BENCH)
        self.b['d']=days
        self.b['vix']=15.
        self.x=pd.DataFrame([dict(symbol=s,d=d,session=i,o=100.,h=105.,l=95.,prev=100.,
            c=100+rng.normal(),delivered=i+1,vol=100,vwap=100.,trades=20,lakhs=1500+i)
            for s in ['AAA','BBB','CCC'] for i,d in enumerate(days)])
        self.fo=pd.DataFrame(dict(d=days,symbol='AAA',expiry=pd.Timestamp('2025-03-27'),
            contract=[1]*22+[2]*3,pcr=np.arange(25.),dte=20,oi_frac=.1,oi_price=1,basis=.01))

    def calculate(self):
        return enhance(self.x,self.b,self.fo)[0]

    def test_no_future(self):
        left=self.calculate()
        self.x.loc[self.x.session>=22,'c']+=1
        self.b.loc[22:,BENCH]=0.
        self.fo.loc[22:,'pcr']=1000
        right=self.calculate()
        pd.testing.assert_frame_equal(left[left.session<22],right[right.session<22])

    def test_no_return_leak(self):
        r=self.x.pivot(index='session',columns='symbol',values='c')/100-1
        first=residuals(r,self.b)
        r.iloc[20,0]+=.03
        self.assertAlmostEqual(residuals(r,self.b).iloc[20,0]-first.iloc[20,0],.03)

    def test_rollover(self):
        a=self.calculate().query("symbol=='AAA'").set_index('session')
        self.assertTrue(pd.isna(a.loc[22,'pcr_change']))
        self.assertEqual(a.loc[23,'pcr_change'],1)

    def test_missing_fo(self):
        self.fo=self.fo.drop(22)
        a=self.calculate()
        self.assertTrue(a[a.symbol!='AAA'].basis.isna().all())
        self.assertTrue(a[a.session==23].pcr_change.isna().all())

    def test_pending_session(self):
        a=self.calculate()
        self.assertEqual(len(a[a.day.isna()]),3)
        self.assertEqual(a.session.max(),24)
        self.assertTrue(set(INPUT).isdisjoint({'o','h','l','c','day','symbol','gross','up','profit'}))

    def test_calendar(self):
        self.x=self.x[self.x.session!=11]
        with self.assertRaises(ValueError):
            self.calculate()

    def test_split(self):
        a=self.calculate().dropna(subset=['day'])
        with self.assertRaises(ValueError):
            RankStack().fit(a,a,a)

    def test_ranks(self):
        a=self.calculate()
        np.testing.assert_allclose(a.groupby('session').ret_xs.mean(),2/3)
