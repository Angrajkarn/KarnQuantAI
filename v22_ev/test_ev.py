import unittest
import numpy as np
import pandas as pd
from market import widths, outcomes
from .engine import decide, label, Stack, pick


class Barriers(unittest.TestCase):
    def setUp(self):
        self.m=pd.DataFrame(dict(open=100.,high=100.,low=100.,close=100.),
                            index=pd.date_range('2025-01-02 09:15',periods=40,freq='min'))

    def event(self,**kw):
        return outcomes(self.m,self.m.index[:1],horizon=4,sigma=.005,**kw).iloc[0]

    def test_scaling(self):
        np.testing.assert_allclose(widths(.005,4),[.015,.01])
        with self.assertRaises(ValueError):
            widths(0,4)

    def test_time(self):
        self.assertEqual((self.event().reason,self.event().minutes),('time',4))

    def test_stop_first(self):
        self.m.iloc[6]=[100,102,98,100]
        for side in [-1,1]:
            r=self.event(side=side)
            self.assertEqual(r.reason,'stop')
            self.assertAlmostEqual(r.gross_return,-.01)

    def test_target_and_gap(self):
        self.m.iloc[7]=[100,102,100,101]
        self.assertEqual(self.event().reason,'target')
        self.m.iloc[7]=[97,102,97,101]
        self.assertEqual(self.event().exit,97)

    def test_gap_in_minutes(self):
        self.m=self.m.drop(self.m.index[7])
        with self.assertRaises(ValueError):
            self.event()

    def test_no_lookahead(self):
        self.m.iloc[:5,3]=[99,100,101,100,99]
        self.m.iloc[:5,1:3]=[101,99]
        before=outcomes(self.m,self.m.index[:1])
        self.m.iloc[5:]=[101,102,97,98]
        after=outcomes(self.m,self.m.index[:1])
        pd.testing.assert_series_equal(before.stop_fraction,after.stop_fraction)

    def test_net_label(self):
        x=pd.DataFrame(dict(o=[100],l=[100],h=[100.3],c=[100.3],stop=[.01],
                            target=[.015],reference_qty=[100]))
        self.assertTrue(label(x).up.iloc[0])
        self.assertFalse(label(x).profit.iloc[0])


class Gate(unittest.TestCase):
    def test_probability_alone(self):
        a=decide(.55,.08,-.01,-.012,.012,100)
        self.assertGreater(a['qty'],0)
        self.assertAlmostEqual(a['edge'],.0386-a['est_cost']-.0005)
        self.assertEqual(decide(.95,.002,-.02,-.04,.02,100)['qty'],0)

    def test_tail(self):
        self.assertGreater(decide(.6,.04,-.01,-.01,.01,100)['qty'],0)
        self.assertEqual(decide(.6,.04,-.01,-.08,.01,100)['qty'],0)

    def test_size(self):
        a,b=[decide(p,.025,-.005,-.006,.02,100) for p in [.6,.9]]
        self.assertGreater(b['qty'],a['qty'])
        self.assertGreater(a['est_cost'],b['est_cost'])
        self.assertLessEqual(b['qty']*100*(.02+.00202)+20,150)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            decide(np.nan,.01,0,0,.01,100)
        with self.assertRaises(ValueError):
            decide(.8,.01,0,0,.01,100,15001)

    def test_overlap(self):
        a=pd.DataFrame({'day':[1,2]})
        with self.assertRaises(ValueError):
            Stack().fit(a,a,a)

    def test_no_proposal(self):
        self.assertIsNone(pick(pd.DataFrame({'proposed':[False]}),15000))
