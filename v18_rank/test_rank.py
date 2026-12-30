import unittest
import pandas as pd
from v18_rank.run import choose, features, relevance, split, settle


class RankTests(unittest.TestCase):
    def test_group_labels(self):
        x = pd.DataFrame(dict(day=[1,1,2,2], net=[3,5,-70,-5]))
        y, sizes = relevance(x)
        self.assertEqual(sizes, [2,2])
        self.assertEqual(y.tolist(), [2,4,2,4])
        with self.assertRaises(ValueError):
            relevance(x.iloc[::-1])

    def test_time_split(self):
        x = pd.DataFrame(dict(day=pd.date_range("2025-01-01","2025-07-31")))
        for m in (5,6,7):
            tr, cal, test = split(x,m)
            self.assertEqual(tr.day.max().month,m-2)
            self.assertEqual(set(cal.day.dt.month), {m-1})
            self.assertEqual(set(test.day.dt.month), {m})

    def test_screen_and_ties(self):
        x = pd.DataFrame(dict(day=[1,1,2,3], symbol=list("BACD"), rank_score=[9,9,9,9],
                              prob=[.8,.8,.79,.9], value=[1,1,1,0], q10=[-150,-151,1,1]))
        self.assertEqual(choose(x,"rank_score",True).symbol.tolist(), ["B"])
        self.assertEqual(choose(x,"rank_score").symbol.tolist(), ["A","C","D"])

    def test_future_and_missing(self):
        a = pd.DataFrame(dict(d=pd.date_range("2025-01-01", periods=7), session=range(7),
            symbol="A", c=100., prev=100., o=100., h=101., l=99., delivered=10.,
            vol=100., lakhs=1500., trades=1000, vwap=100.))
        panel = pd.concat([a, a.assign(symbol="B")],ignore_index=True)
        x = features(panel)
        panel.loc[6, "c"] = 110
        pd.testing.assert_frame_equal(x,features(panel))
        picks = choose(x,"turnover")
        self.assertEqual(settle(picks, panel.drop(6), 1)["trades"],0)
