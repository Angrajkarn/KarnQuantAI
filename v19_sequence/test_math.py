import unittest
import numpy as np
import pandas as pd
from .stats import hac, blocks, holm, paper
from .data import windows


class Tests(unittest.TestCase):
    def setUp(self):
        self.x = pd.DataFrame(dict(o=[100.]*40,c=[100.]*40,qty=[100]*40),
                              index=pd.date_range('2025-01-01',periods=40))

    def test_cutoff(self):
        a, _ = windows(self.x)
        self.x.iloc[32,1] = 110
        b, f = windows(self.x)
        np.testing.assert_equal(a[0],b[0])
        self.assertGreater(f.y.iloc[0],0)
        self.assertEqual(f.qty.iloc[0],100)
        self.assertEqual(f.qty.iloc[1],90)

    def test_gap(self):
        self.x.iloc[2,1] = np.nan
        self.assertEqual(len(windows(self.x)[0]),5)

    def test_hac(self):
        x = np.arange(10)
        self.assertAlmostEqual(hac(x,0)['se'],np.std(x)/np.sqrt(10))
        self.assertGreater(hac(x,1)['se'],hac(x,0)['se'])
        self.assertIsNone(hac(np.zeros(10))['p_two_sided'])

    def test_adjustment(self):
        np.testing.assert_allclose(holm([.04,.01,.03]),[.06,.03,.06])

    def test_blocks(self):
        self.assertEqual(blocks(np.ones(50)),[1.,1.])
        self.assertEqual(blocks(np.arange(15)),blocks(np.arange(15)))

    def test_idle(self):
        r = paper(self.x,[False]*40)
        self.assertIsNone(r['win_rate'])
        self.assertEqual(r['net'],0)
        self.assertEqual(r['drawdown'],0)

    def test_fees_and_stress(self):
        take = [True]+[False]*39
        r = paper(self.x,take)
        self.assertEqual(r['net'],-40)
        self.assertAlmostEqual(r['drawdown'],40/15000)
        self.assertAlmostEqual(r['es95_loss'],20/15000)
        self.assertEqual(paper(self.x,take,2)['net'],-80)
        self.x.iloc[0,0] = 150
        self.assertEqual(paper(self.x,take)['trades'],0)
