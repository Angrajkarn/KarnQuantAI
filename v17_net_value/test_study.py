import unittest
from unittest.mock import patch
import json
import pandas as pd
import study
import explain


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.x = pd.DataFrame(dict(d=pd.date_range("2025-01-01", periods=8), session=range(8),
            symbol="A", c=100., prev=100., o=100., h=101., l=99., delivered=10.,
            vol=100., lakhs=1500., trades=1000, vwap=100.))
        self.pick = study.candidates(self.x).iloc[:1]

    def test_future(self):
        self.x.loc[6, ["c", "delivered"]] = [110, 40]
        pd.testing.assert_frame_equal(self.pick, study.candidates(self.x).iloc[:1])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            study.candidates(pd.concat([self.x, self.x.iloc[:1]]))

    def test_gap(self):
        with self.assertRaises(ValueError):
            study.candidates(self.x.drop(3))

    def test_missing_and_basis(self):
        self.assertEqual(study.settle(self.pick, self.x.drop(6), 1)["trades"], 0)
        self.x.loc[6, "prev"] = 90
        self.assertEqual(study.settle(self.pick, self.x, 1)["trades"], 0)

    def test_cost_cash(self):
        self.assertEqual(study.settle(self.pick, self.x, 2)["net"], -80)
        self.x.loc[6, "o"] = 150
        self.assertEqual(study.settle(self.pick, self.x, 1)["trades"], 0)

    @patch("explain.http.client.HTTPConnection")
    def test_topic_only(self, client):
        reply = client.return_value.getresponse.return_value
        reply.status = 200
        for topic in ["screen", "order"]:
            reply.read.return_value = json.dumps({"message":{"content":json.dumps({"topic":topic})}})
            if topic == "screen":
                self.assertEqual(explain.route("eligible?", "local"), topic)
            else:
                with self.assertRaises(ValueError):
                    explain.route("eligible?", "local")
