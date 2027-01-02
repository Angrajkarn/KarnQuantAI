import tempfile
import unittest
from itertools import product
from pathlib import Path

from .forward import TARGET, read_day, resolve, score, write
from .policy import plan, robust


class Tests(unittest.TestCase):
    def test_optimum(self):
        for a, b, beta, m in product(
            [751, 1400], [627, 1590], [0.42, 1.0, 1.43], [1, 2]
        ):
            possible = []
            for q, u in product(range(1, 25), repeat=2):
                worst = (q * a + u * b) * 1.01
                if worst + m * (40 + 0.002 * worst) > 15000:
                    continue
                if all(
                    abs(u * b * y / (q * a * x * beta) - 1) <= 0.05
                    for x, y in product([0.99, 1.01], repeat=2)
                ):
                    possible.append(
                        (q * a + u * b, -abs(u * b / (q * a * beta) - 1), q, u)
                    )
            self.assertEqual(
                robust(a, b, beta, 15000, m), max(possible)[2:] if possible else None
            )

    def test_cap(self):
        self.assertIsNone(robust(7500, 7500, 1, 15000, 1))

    def test_bad(self):
        with self.assertRaises(ValueError):
            robust(float("nan"), 11, 1, 15000, 1)

    def test_no_candidate(self):
        self.assertEqual(plan([], "cost", 15000, 1)["status"], "cash")

    def test_veto(self):
        r = {
            "pair": "A/B",
            "method": "kalman",
            "z": -3,
            "beta": 1,
            "delta": 0.001,
            "a": 1000,
            "b": 1000,
        }
        self.assertEqual(plan([r], "cost", 15000, 1)["status"], "cost_veto")
        self.assertEqual(
            plan([{**r, "delta": 0.02}], "cost", 15000, 1)["status"], "planned"
        )

    def test_exclusive(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "record"
            write(f, {})
            with self.assertRaises(FileExistsError):
                write(f, {})
            with self.assertRaises(ValueError):
                resolve(f, f, f)

    def test_day(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "sample.csv"
            s = "SYMBOL,SERIES,DATE1,OPEN_PRICE,HIGH_PRICE,LOW_PRICE,CLOSE_PRICE,PREV_CLOSE,TTL_TRD_QNTY\n"
            s += "".join(
                f"{n},EQ,04-Jan-2027,100,102,99,101,100,1000\n"
                for n in ["HDFCBANK", "ICICIBANK", "INFY", "TCS"]
            )
            f.write_text(s)
            x = read_day(f, TARGET)
            r = {
                "pair": "TCS/INFY",
                "a": 100,
                "b": 100,
                "beta": 1,
                "delta": 0.01,
                "z": -3,
            }
            rec = {
                "target": "2027-01-04",
                "signals": [r],
                "plans": {
                    "primary": {"status": "cash"},
                    "baseline": {
                        "status": "planned",
                        "pair": "TCS/INFY",
                        "qty": [1, 1],
                    },
                },
            }
            out = score(rec, x)
            self.assertEqual(out["primary"]["net"], 0)
            self.assertLess(out["baseline"]["net"], 0)
            r["a"] = 99
            with self.assertRaises(ValueError):
                score(rec, x)
            for bad in [
                s.replace("04-Jan", "05-Jan"),
                s.replace("102", "98"),
                s + s.splitlines()[-1],
            ]:
                f.write_text(bad)
                with self.assertRaises(ValueError):
                    read_day(f, TARGET)
