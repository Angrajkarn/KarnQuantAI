import json
import tempfile
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path

from .__main__ import publish, verify
from .book import IST, Book, Instrument, sweep
from .engine import SCENARIOS, Bar, Fees, Plan, daily, pretrade, tariff
from .replay import PIN, sha

DAY = date(2026, 10, 22)
F = Fees(DAY, DAY)
S = {s.name: s for s in SCENARIOS}
P = Plan("CHOICEIN", 12, 713.9, 0.01263536674108278, 0.01895305011162417)
B = Bar("CHOICEIN", 713.9, 710.25, 723.80, 703.50, 714, 1076748)


class Bars(unittest.TestCase):
    def test_ledger(self):
        for name, net in [
            ("reference", 124.33),
            ("through_2bp", 7.91),
            ("combined", -37.73),
            ("double", 87.12),
            ("no_target", 7.91),
            ("friction_5bp", 115.73),
        ]:
            with self.subTest(name=name):
                self.assertAlmostEqual(
                    daily(P, B, 15000, F, S[name]).net, net, places=2
                )

    def test_risk(self):
        self.assertEqual(daily(P, B, 15000, F, S["strict_risk"]).reason, "risk_limit")
        self.assertEqual(daily(P, B, 8000, F, S["reference"]).status, "unaffordable")

    def test_screen(self):
        self.assertTrue(
            pretrade(P, 0.005555425253209088, 15000, F, S["reference"])["accepted"]
        )
        self.assertFalse(
            pretrade(P, 0.005555425253209088, 15000, F, S["combined"])["accepted"]
        )

    def test_roundoff(self):
        self.assertFalse(
            pretrade(P, -P.stop - 1e-16, 15000, F, S["reference"])["accepted"]
        )
        with self.assertRaises(ValueError):
            pretrade(P, -P.stop - 1e-7, 15000, F, S["reference"])

    def test_mismatch(self):
        for b in [
            None,
            replace(B, symbol="OTHER"),
            replace(B, prev=1),
            replace(B, h=700),
            replace(B, l=float("nan")),
            replace(B, vol=0),
        ]:
            with self.assertRaises(ValueError):
                daily(P, b, 15000, F, S["reference"])

    def test_tie(self):
        bar = replace(B, l=680)
        self.assertEqual(daily(P, bar, 15000, F, S["reference"]).reason, "stop")
        self.assertEqual(daily(P, bar, 15000, F, S["target_first"]).reason, "target")

    def test_fee_dates(self):
        for table in [[], [F, F]]:
            with self.assertRaises(ValueError):
                tariff(table, DAY)
        self.assertEqual(tariff([F], DAY).charge(1000, 1000, 1), 22)
        with self.assertRaises(ValueError):
            replace(F, sell_bp=-1).charge(1000, 1000, 1)

    def test_cash(self):
        self.assertEqual(daily(None, None, 15000, F, S["reference"]).net, 0)
        for qty in [True, 1.2, -1, 0]:
            with self.assertRaises(ValueError):
                replace(P, qty=qty)


class Quotes(unittest.TestCase):
    def setUp(self):
        t = datetime(2026, 10, 22, 10, tzinfo=IST)
        self.i = Instrument(
            DAY,
            "IN0000000001",
            "SYNTH",
            1,
            2,
            D(".05"),
            D(90),
            D(110),
            True,
            t - timedelta(minutes=45),
            t + timedelta(hours=5),
        )
        self.b = Book(
            1,
            t,
            t + timedelta(milliseconds=2),
            ((D(99), 6), (D(98), 4)),
            ((D(100), 4), (D(101), 6)),
        )
        self.kw = {
            "isin": self.i.isin,
            "symbol": "SYNTH",
            "side": "buy",
            "qty": 12,
            "decision": t,
            "latency_ms": 5,
            "max_age_ms": 50,
            "limit": D(102),
            "cash": D(15000),
            "inventory": 0,
            "fees": F,
        }

    def sim(self, **kw):
        return sweep(self.i, self.b, **(self.kw | kw))

    def test_walk(self):
        r = self.sim()
        self.assertEqual((r["status"], r["filled"], r["cancelled"]), ("partial", 10, 2))
        self.assertEqual(D(r["vwap"]), D("100.6"))
        self.assertEqual(D(r["walk_per_share"]), D(".6"))

    def test_size(self):
        self.assertEqual(self.sim(limit=D(100))["filled"], 4)
        self.assertEqual(self.sim(cash=D(250))["filled"], 2)
        self.assertEqual(self.sim(limit=D(98))["filled"], 0)
        self.assertEqual(self.sim(qty=8)["status"], "filled")

    def test_timing(self):
        for changes in [
            {"latency_ms": 1},
            {"latency_ms": 80},
            {"decision": self.b.exchange.replace(tzinfo=None)},
        ]:
            with self.assertRaises(ValueError):
                self.sim(**changes)

    def test_identity(self):
        for changes in [
            {"token": 2},
            {"tradable": False},
            {"series": "BE"},
            {"day": DAY + timedelta(days=1)},
        ]:
            with self.assertRaises(ValueError):
                sweep(replace(self.i, **changes), self.b, **self.kw)

    def test_sell(self):
        with self.assertRaises(ValueError):
            self.sim(side="sell")
        self.assertEqual(self.sim(side="sell", inventory=12, limit=D(99))["filled"], 6)

    def test_ladder(self):
        for asks in [
            (),
            ((D(99), 2),),
            ((D(100), 1),),
            ((D("100.01"), 2),),
            ((D(112), 2),),
            ((D(102), 2), (D(101), 4)),
        ]:
            with self.assertRaises(ValueError):
                sweep(self.i, replace(self.b, asks=asks), **self.kw)

    def test_order(self):
        for change in [
            {"limit": D("101.01")},
            {"limit": D(111)},
            {"qty": 3},
            {"symbol": "X"},
        ]:
            with self.assertRaises(ValueError):
                self.sim(**change)


class Publication(unittest.TestCase):
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "saved"
            d.mkdir()
            with self.assertRaises(ValueError):
                publish(Path(t), d)
            self.assertTrue(d.exists())
            self.assertFalse(d.with_name("saved.lock").exists())

    def test_missing_input(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "saved"
            with self.assertRaises(FileNotFoundError):
                publish(Path(t), d)
            self.assertEqual(list(Path(t).iterdir()), [])

    def test_lock(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "run"
            lock = Path(t) / "run.lock"
            lock.mkdir()
            with self.assertRaises(FileExistsError):
                publish(Path(t), d)
            self.assertTrue(lock.exists())

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            names = ["results.json", "events.csv", "pretrade.json"]
            for name in names:
                (d / name).write_text("initial")
            m = {
                "version": 27,
                "sources": PIN,
                "reconciled": 1232,
                "outputs": {name: sha(d / name) for name in names},
            }
            (d / "manifest.json").write_text(json.dumps(m))
            (d / "events.csv").write_text("modified")
            with self.assertRaisesRegex(ValueError, "integrity"):
                verify(d)
