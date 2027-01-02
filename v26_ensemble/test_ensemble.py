import unittest
import numpy as np
import pandas as pd
from .bolt import windows,Q
from .model import join,adapter


class Check(unittest.TestCase):
    def setUp(self):
        self.x=pd.DataFrame(dict(symbol='A',session=np.arange(23),o=100.,c=np.arange(100.,123.)))
        self.a=pd.DataFrame(dict(signal=['2025-01-31'],symbol='A',session=20,ret=.20))

    def test_future(self):
        before=windows(self.x,self.a)
        self.x.loc[self.x.session>20,'c']=999
        np.testing.assert_allclose(windows(self.x,self.a),before)
        np.testing.assert_allclose(before[0],np.arange(21)/100,atol=1e-12)

    def test_missing(self):
        with self.assertRaises(ValueError):
            windows(self.x.drop(3),self.a)

    def test_date_key(self):
        q=self.a[['symbol','signal']].copy()
        q[Q]=.001
        self.assertEqual(join(self.a,q).q10.iloc[0],.001)
        with self.assertRaises(ValueError):
            join(self.a,q.assign(signal='2025-02-01'))
        with self.assertRaises(ValueError):
            join(self.a,pd.concat([q,q]))

    def test_adapter(self):
        x=self.a.assign(blend=.03,blend_direction=.04,ridge25=.01,ridge25_direction=-.01)
        self.assertEqual(adapter(x,'blend').regime.iloc[0],.03)
        with self.assertRaises(ValueError):
            adapter(x,'unknown')
