import unittest
from train import *
import duckdb
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.x=prepare()
 def test_nonleaking_inputs(self):
    for g in ['futures','options']:
        self.assertFalse(set(features(g)) & {'up','nextday','entry','exit_price','next_lot','valid'})
 def test_equity_join(self):
    d=self.x
    self.assertEqual(len(d),len(pd.read_parquet('v3/results/selected.parquet',columns=['d'])))
    self.assertFalse(d.duplicated(['symbol','d','type','side']).any())
    self.assertTrue(d[d.type.isin(['STO','STF'])].spot.notna().all())
 def test_unique_cash(self):
    self.assertEqual(duckdb.sql("SELECT count(*)-count(distinct (symbol,d)) from 'NSE-cash.parquet'").fetchall()[0][0],0)
 def test_reload(self):
    from lightgbm import Booster
    for g in ['options','futures']:
        m=Booster(model_file=str(OUT/(g+'.txt')))
        self.assertEqual(m.feature_name(),features(g))
 def test_valid_dates(self):
    d=self.x[self.x.valid]
    self.assertTrue(d.nextday.gt(d.d).all())
 def test_cost(self):
    c=pd.read_csv(OUT/'costs.csv')
    self.assertTrue((c.fills<=c.signals).all())
 def test_history(self):
    d=self.x[self.x.symbol=='INFY'].drop_duplicates('d').sort_values('d').tail(40)
    c=duckdb.sql("select d,c from 'NSE-cash.parquet' where symbol='INFY' order by d").df().set_index('d').c
    for n in [1,5,20]:
        np.testing.assert_allclose(d['r'+str(n)],c.pct_change(n).loc[d.d])
if __name__=='__main__':unittest.main()
