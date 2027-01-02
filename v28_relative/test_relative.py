import tempfile
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from .__main__ import publish
from .paper import select, settle, size
from .signals import analyze, break_p, holm, posterior
from .study import validate
from .value import Quote, basket, carry, parity


class SignalTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(28)
        x = rng.normal(0, 0.01, 81).cumsum()
        self.p = 100 * np.exp(np.column_stack([x + rng.normal(0, 0.004, 81), x]))

    def test_fit_before_signal(self):
        a = analyze(self.p)
        self.p[-1, 0] *= 1.1
        b = analyze(self.p)
        for k in a:
            for col in ["beta", "eg", "rank", "phi", "break_p"]:
                self.assertEqual(a[k][col], b[k][col])
            self.assertNotEqual(a[k]["z"], b[k]["z"])

    def test_invalid_history(self):
        self.p[5, 0] = np.nan
        with self.assertRaises(ValueError):
            analyze(self.p)
        with self.assertRaises(ValueError):
            analyze(self.p[:-1])

    def test_holm(self):
        np.testing.assert_allclose(holm([0.08, 0.02]), [0.08, 0.04])
        np.testing.assert_allclose(holm([0.02, 0.025]), [0.04, 0.04])

    def test_stationary(self):
        s = np.zeros(80)
        for i, z in enumerate(np.random.default_rng(8).normal(size=79)):
            s[i + 1] = s[i] * 0.7 + z
        r = posterior(s, 5)
        self.assertTrue(r["half_life"] > 0 and r["low"] < r["delta"] < r["high"])
        self.assertLess(r["prob_up"], 0.5)
        self.assertIsNone(posterior(np.arange(80.0) ** 2, 80)["half_life"])

    def test_shift(self):
        y, x = self.p.T
        y[40:] += 25
        self.assertLess(break_p(x[:80], y[:80]), 0.05)

    def test_veto(self):
        r = {
            "method": "static",
            "z": 2,
            "delta": -1,
            "break_p": 0.9,
            "adjusted": 0.01,
            "rank": 1,
            "half_life": 5,
        }
        self.assertEqual(select([r], "static", True), r)
        for k, v in [
            ("adjusted", 0.06),
            ("rank", 0),
            ("break_p", 0.001),
            ("half_life", None),
            ("delta", 1),
        ]:
            self.assertIsNone(select([dict(r, **{k: v})], "static", True))

    def test_calendar(self):
        days = pd.date_range("2025-01-01", periods=146)
        a = pd.concat(
            [
                pd.DataFrame(
                    {
                        "symbol": s,
                        "d": days,
                        "session": range(146),
                        "o": 1,
                        "h": 1,
                        "l": 1,
                        "c": 1,
                        "prev": 1,
                        "vol": 1,
                    }
                )
                for s in ["ICICIBANK", "HDFCBANK", "INFY", "TCS"]
            ],
            ignore_index=True,
        )
        validate(a)
        for b in [pd.concat([a, a]), a.drop(5)]:
            with self.assertRaises(ValueError):
                validate(b)
        a.loc[2, "prev"] = 5
        with self.assertRaises(ValueError):
            validate(a)


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        d = pd.Timestamp("2025-06-10")
        self.r = {"pair": "A/B", "a": 100, "b": 100, "outcome": d, "hedge": 1, "z": -2}
        self.bars = [
            SimpleNamespace(symbol=s, d=d, prev=100, o=100, c=c)
            for s, c in [("A", 103), ("B", 99)]
        ]

    def test_reserve(self):
        self.assertIsNone(size(8000, 8000, 1, 15000, 1))
        self.assertIsNone(size(100, 100, -1, 15000, 1))
        q, u = size(100, 100, 1, 50000, 2)
        self.assertLessEqual((q + u) * 100 * 1.004 + 80, 15000)

    def test_open(self):
        self.assertEqual(
            settle(self.r, (90, 90), self.bars, 15000, 1)["status"], "opening_cash"
        )
        self.assertEqual(
            settle(self.r, (10, 12), self.bars, 15000, 1)["status"], "opening_mismatch"
        )
        with self.assertRaises(ValueError):
            settle(self.r, (2, 2), self.bars[::-1], 15000, 1)

    def test_invalid_lots(self):
        for qty in [(0, 1), (-1, -1), (1.2, 1)]:
            with self.assertRaises(ValueError):
                settle(self.r, qty, self.bars, 15000, 1)

    def test_two_legs(self):
        x = settle(self.r, (10, 10), self.bars, 15000, 1)
        y = settle(dict(self.r, z=2), (10, 10), self.bars, 15000, 2)
        self.assertEqual(x["gross"], 40)
        self.assertEqual(y["gross"], -40)
        self.assertAlmostEqual(x["fees"], 44.02)
        self.assertAlmostEqual(y["fees"], 2 * x["fees"])


class FairValueTests(unittest.TestCase):
    def setUp(self):
        t = self.t = datetime(2026, 1, 1, 10, tzinfo=UTC)
        self.spot = Quote("A", "spot", 99, 101, t, t)
        self.f = replace(self.spot, kind="future", expiry=t + timedelta(days=30))
        self.call = replace(self.f, kind="call", strike=100, bid=4, ask=5)
        self.put = replace(self.call, kind="put")
        self.etf = replace(self.spot, symbol="ETF", kind="etf")

    def test_parity(self):
        self.assertEqual(
            parity(self.call, self.put, self.f, self.t, 0)["discrepancy"], 0
        )
        rich = replace(self.call, bid=9, ask=10)
        self.assertEqual(
            parity(rich, self.put, self.f, self.t, 0, cost=1)["discrepancy"], 2
        )

    def test_terms(self):
        for change in [
            {"strike": 110},
            {"lot": 2},
            {"symbol": "X"},
            {"expiry": self.t},
        ]:
            with self.assertRaises(ValueError):
                parity(self.call, replace(self.put, **change), self.f, self.t, 0.05)

    def test_stale(self):
        for q in [
            replace(self.spot, bid=120),
            replace(self.spot, observed=self.t - timedelta(seconds=5)),
            replace(self.spot, known=self.t + timedelta(seconds=1)),
        ]:
            with self.assertRaises(ValueError):
                carry(q, self.f, self.t, 0.05, 0)

    def test_basket(self):
        r = basket(self.etf, {"A": 2}, {"A": self.spot}, 2, 4, 2, self.t, self.t)
        self.assertEqual((r["nav_bid"], r["nav_ask"]), (100, 102))
        with self.assertRaises(ValueError):
            basket(self.etf, {"A": 2}, {}, 2, 0, 0, self.t, self.t)

    def test_carry(self):
        self.assertEqual(carry(self.spot, self.f, self.t, 0.05, 0.05)["discrepancy"], 0)


class Publishing(unittest.TestCase):
    def test_existing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / "old"
            out.mkdir()
            with self.assertRaises(ValueError):
                publish(root, out)
            self.assertTrue(out.exists())

    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(FileNotFoundError):
                publish(root, root / "out")
            self.assertFalse(list(root.iterdir()))
