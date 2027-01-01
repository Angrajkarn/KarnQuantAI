import unittest
import numpy as np
import pandas as pd
from types import SimpleNamespace
from .fit import split,filtered
from .evaluate import calibrate,optimize
from .flow import ofi


class Validation(unittest.TestCase):
    def test_purge(self):
        days=pd.Series(pd.bdate_range('2025-01-01',periods=100))
        tr,ca,te=split(days,days[80],days[99])
        self.assertEqual((len(tr),len(ca),len(te)),(58,20,20))
        self.assertEqual(set(days)-set(tr.union(ca).union(te)),{days[58],days[79]})

    def test_filter(self):
        m=SimpleNamespace(covars_=np.array([1.,9.]),means_=np.zeros(2),
            startprob_=np.array([.5,.5]),transmat_=np.array([[.8,.2],[.1,.9]]))
        self.assertEqual(filtered([0,1],m),filtered([0,1,10],m)[:2])
        self.assertGreater(filtered([4],m)[0],filtered([0],m)[0])

    def test_conformal(self):
        a=pd.DataFrame([dict(stage='cal' if i<20 else 'test',d=i,order=j,lo=-.01,
            mid=0.,hi=.01,gross=i*.001,stop=.04,target=.06) for i in range(21) for j in range(5)])
        x,s=calibrate(a)
        self.assertAlmostEqual(s['radius'],.006)
        a.loc[a.d==20,'gross']=.5
        y,t=calibrate(a)
        self.assertEqual(s,t)
        pd.testing.assert_series_equal(x.estimate,y.estimate)
        with self.assertRaises(ValueError):
            calibrate(a[a.d>10])

    def test_book(self):
        prev=(100,101,10,20)
        self.assertEqual(ofi(prev,prev),0)
        self.assertEqual(ofi(prev,(100,101,14,18)),6)
        self.assertEqual(ofi(prev,(101,102,15,20)),35)
        self.assertEqual(ofi(prev,(99,100,15,20)),-30)

    def test_portfolio(self):
        x=pd.DataFrame(dict(order=[1,2],symbol=['A','B'],spot=100.,lower=-.004,
                            stop=.004,stress=0.,estimate=.025))
        p=optimize(x,15000)
        self.assertEqual(len(p),2)
        self.assertLessEqual(sum(p.values())*100*1.002+20*len(p),15000)
        self.assertEqual(optimize(x.assign(estimate=.003),15000),{})
        self.assertEqual(optimize(x.assign(lower=-.1),15000),{})
        self.assertEqual(optimize(x.assign(gross=-1.),15000),p)
        self.assertLess(sum(optimize(x.assign(stress=1.),15000).values()),sum(p.values()))

    def test_no_leverage(self):
        x=pd.DataFrame(dict(order=[1],symbol=['A'],spot=100.,lower=-.004,
                            stop=.004,stress=0.,estimate=.025))
        self.assertEqual(optimize(x,1000),{})
        self.assertEqual(optimize(x,15000),optimize(x,30000))
