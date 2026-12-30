from collect import *
from concurrent.futures import ThreadPoolExecutor
def one(t):
    collect(t,t)
with ThreadPoolExecutor(3) as ex:list(ex.map(one,pd.bdate_range('2026-08-06','2026-12-04')))
