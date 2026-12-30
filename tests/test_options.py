from options import inspect_chain
import unittest,io
def fixture():
    return io.StringIO("""time,expiry,underlying,strike,side,lot,bid,ask,oi,iv
2025-01-01 10:00:00,2025-01-09,TEST,100,CE,10,5,6,40,0.2
2025-01-01 10:00:00,2025-01-09,TEST,100,PE,10,3,4,60,0.3
2025-01-01 10:00:10,2025-01-09,TEST,100,PE,10,3,4,100,0.3""")
class Chain(unittest.TestCase):
    def test_time(self):
        q,t=inspect_chain(fixture(),'2025-01-01 10:00:01')
        self.assertEqual(t.pcr.iloc[0],1.5)
        with self.assertRaises(ValueError):inspect_chain(fixture(),'2025-01-01 10:01:01')
