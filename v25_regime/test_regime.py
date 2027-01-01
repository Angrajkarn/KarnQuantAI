import unittest
import pandas as pd
import numpy as np
from .core import FACTORS,fit,score,choose,settle
from .forward import reconcile


class Checks(unittest.TestCase):
    def setUp(self):
        self.a=pd.DataFrame(dict(signal=pd.Timestamp('2025-02-01'),symbol=['AAA','BBB'],
            spot=[100.,500.],stop=.01,target=.015,pooled=[.001,.004],regime=[.012,.001]))
        self.days=pd.bdate_range('2026-01-01',periods=22)
        self.hashes={str(i):str(i) for i in range(42)}
        self.j=dict(model_sha256='ok',sources=self.hashes,sessions=self.days[:-1].strftime('%Y-%m-%d').tolist(),
            recorded_at=str(self.days[-2].date())+'T20:00:00+05:30',tracks={'ev':dict(plan=None,cash=15000,mult=1)})
        self.next={str(i):str(i) for i in range(2,44)}

    def test_costs(self):
        self.assertEqual(choose(self.a,'ev')['symbol'],'AAA')
        self.assertIsNone(choose(self.a.assign(regime=.003),'ev'))
        self.assertIsNone(choose(self.a,'ev',1900))

    def test_missing(self):
        p=choose(self.a,'regime')
        self.assertEqual(settle(p,None,15000)['status'],'unresolved')
        self.assertIsNone(settle(p,dict(prev=99),15000)['net'])

    def test_tie(self):
        p=choose(self.a,'regime')
        b=dict(o=100,h=102,l=98,c=101,prev=100)
        a=settle(p,b,15000)
        self.assertTrue(a['ambiguous'])
        self.assertAlmostEqual(a['net']+a['fees'],-p['qty'])
        self.assertAlmostEqual(settle(p,b,15000,2)['net'],a['net']-a['fees'])

    def test_chain(self):
        r=reconcile(self.j,self.days[1:],self.next,'ok',{})
        self.assertEqual(r['ev']['status'],'cash')
        for hashes,key in [(self.next,'new'),(dict(self.next,**{'6':'changed'}),'ok')]:
            with self.assertRaises(ValueError):
                reconcile(self.j,self.days[1:],hashes,key,{})
        with self.assertRaises(ValueError):
            reconcile(self.j,self.days[:-1],self.next,'ok',{})

    def test_late(self):
        self.j['recorded_at']=str(self.days[-1].date())+'T12:00:00+05:30'
        with self.assertRaises(ValueError):
            reconcile(self.j,self.days[1:],self.next,'ok',{})

    def test_model_cutoff(self):
        a=pd.DataFrame(dict(day=pd.bdate_range('2025-01-01',periods=35),state='mixed',o=100,c=101,gross=.01))
        a[FACTORS]=.5
        m=fit(a)
        self.assertEqual(m['weights']['pooled'],m['weights']['stress'])
        with self.assertRaises(ValueError):
            score(self.a.assign(state='mixed'),m)

    def test_selection_is_causal(self):
        self.assertEqual(choose(self.a,'ev'),choose(self.a.assign(c=0,gross=np.nan),'ev'))
