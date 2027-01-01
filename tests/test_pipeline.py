import unittest
from market import *
from replay import replay
class Checks(unittest.TestCase):
    def setUp(self):
        self.b=pd.read_parquet('reports/bars.parquet').iloc[:150]
    def test_causality(self):
        a=features(self.b)
        self.b.iloc[51:,:4]*=2
        pd.testing.assert_frame_equal(a.iloc[:51],features(self.b).iloc[:51])
    def test_split(self):
        a=pd.read_csv('reports/scores.csv',parse_dates=['bar','train_end'])
        self.assertTrue(a.bar.is_unique and a.bar.is_monotonic_increasing)
        self.assertTrue((a.bar.dt.normalize()>a.train_end).all())
        self.assertEqual(a.fold.nunique(),4)
        self.assertTrue((a.groupby(a.bar.dt.date).size()==15).all())
        self.assertTrue(((pd.to_datetime(a.entered)-a.bar)==pd.Timedelta(minutes=6)).all())
    def test_risk(self):
        d=pd.read_csv('reports/journal.csv')
        for _,g in d.groupby('model'):
            np.testing.assert_allclose(g.equity,15000+g.net.cumsum())
            self.assertTrue((g.qty*g.entry*1.002<=g.equity-g.net+.0001).all())
            for _,day in g.groupby(g.bar.str[:10]):
                self.assertLessEqual(len(day),4)
                for i in range(2,len(day)):self.assertTrue((day.net.iloc[i-2:i]>0).any())
    def test_reject_bad_day(self):
        self.assertEqual(len(clean(self.b)[0]),0)
        with self.assertRaises(ValueError):clean(pd.concat([self.b,self.b]))
    def test_stop_first(self):
        m=pd.DataFrame(dict(open=100,high=102,low=98,close=101),index=pd.date_range('2025-01-02 09:15',periods=40,freq='min'))
        self.assertEqual(outcomes(m,m.index[:1],sigma=.002).reason.iloc[0],'stop')
    def test_source(self):
        self.assertEqual(digest('reliance.csv'),HASH)
