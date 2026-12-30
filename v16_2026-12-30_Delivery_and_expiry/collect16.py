from pathlib import Path
import pandas as pd,subprocess,time,concurrent.futures as cf
days=pd.to_datetime(pd.read_csv('v3audit.csv').day,format='%Y%m%d')
days=sorted(days[(days>='2025-01-01')&(days<'2025-08-01')])
days=sorted(set(days)|{pd.Timestamp("2025-02-01")})
extra=list(pd.to_datetime(['2026-12-24','2026-12-28','2026-12-29']))
def url(d):return 'https://archives.nseindia.com/products/content/sec_bhavdata_full_'+d.strftime('%d%m%Y')+'.csv'
def get(d):
 p=Path('raw16/'+str(d.date())+'.csv')
 if p.exists() and p.stat().st_size>100000:return
 time.sleep(.5)
 r=subprocess.run(['curl','-fsSL','--max-time','28',url(d),'-o',str(p)+'.tmp'])
 if r.returncode:print(d,r.returncode,flush=True)
 else:Path(str(p)+'.tmp').rename(p)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(5) as ex:list(ex.map(get,extra+days))
