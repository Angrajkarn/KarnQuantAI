import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
import pandas as pd
from .risk import kalman,filter_states,pair_cost
from .options import black,implied,margins,GRID
from .equity import optimize
from .forward import decision,save,settle,IST


class QuantTests(unittest.TestCase):
    def test_filter(self):
        args = (np.array([0.,0.]),np.array([.1,4]),np.array([[.9,.1],[.2,.8]]),np.array([.6,.4]))
        a,b = [filter_states(x,*args) for x in [[1,1,2],[1,8,2]]]
        np.testing.assert_allclose(a[:2],b[:2])
        np.testing.assert_allclose(a.sum(1),1)
        self.assertFalse(np.allclose(a[2],b[2]))

    def test_beta(self):
        a,b = [kalman([1,1,1],x) for x in [[0,2,0],[0,4,0]]]
        np.testing.assert_allclose(a[:2],b[:2])
        self.assertNotEqual(a[2],b[2])

    def test_borrow(self):
        self.assertAlmostEqual(pair_cost([1,2],[100,100],365,.1),60.6)

    def test_limits(self):
        w = optimize(np.random.default_rng(0).normal(size=(120,3))*.01,np.ones(3)/3)
        self.assertAlmostEqual(sum(w),1)
        self.assertLessEqual(max(w),.450001)

    def test_iv(self):
        self.assertAlmostEqual(implied(101,100,.5,black(101,100,.5,.3)),.3)
        with self.assertRaises(ValueError):
            implied(101,100,.5,.5)

    def test_surface(self):
        z = np.stack([black(1,GRID,t,.2) for t in [.1,.2]])
        self.assertGreaterEqual(margins(z).min(),-1e-8)
        self.assertLess(margins(z[::-1]).min(),0)

    def setUp(self):
        self.days = pd.bdate_range(end='2027-01-08',periods=22)
        self.x = pd.DataFrame(dict(symbol='INFY',o=100.,c=102.),index=self.days[:-1])
        self.now = pd.Timestamp('2027-01-07 19:00',tz=IST)
        self.s = decision(self.x,self.days,'2027-01-08',self.now)

    def test_duplicate(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'paper.json'
            save(p,self.s)
            with self.assertRaises(FileExistsError):
                save(p,self.s)

    def test_late_or_gap(self):
        for bars,t in [(self.x.iloc[1:],self.now),(self.x,self.now+pd.Timedelta(days=1))]:
            with self.assertRaises(ValueError):
                decision(bars,self.days,'2027-01-08',t)

    def test_review(self):
        t = self.now+pd.Timedelta(days=1)
        e = dict(target='2027-01-08',symbol='INFY')
        self.assertIsNone(settle(self.s,e,15000,t)['net'])
        e.update(entry_verified=True,exit_verified=True,source='fixture',entry=100,exit=101)
        self.assertEqual(settle(self.s,e,100,t)['status'],'unaffordable')
        r = settle(self.s,e,15000,t)
        self.assertAlmostEqual(r['net'],98-20-.001*98*201)
        self.assertFalse(r['independent'])
