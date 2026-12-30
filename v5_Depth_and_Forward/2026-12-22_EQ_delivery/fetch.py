import pandas as pd,subprocess,concurrent.futures as cf,time,pathlib
def url(d):return 'https://archives.nseindia.com/products/content/sec_bhavdata_full_'+d.strftime('%d%m%Y')+'.csv'
def get(d):
 p=pathlib.Path('raw/'+str(d.date())+'.csv')
 if p.exists() and p.stat().st_size>100000:return
 time.sleep(.65)
 r=subprocess.run(['curl','-fsSL','--max-time','22',url(d),'-o',str(p)])
 if r.returncode:print(d,r.returncode,flush=True)
if __name__=='__main__':
 ds=pd.to_datetime(pd.read_csv('v3audit.csv').day,format='%Y%m%d')
 with cf.ThreadPoolExecutor(3) as ex:list(ex.map(get,ds[(ds>='2025-08-01')&(ds<'2026-08-06')].sort_values(ascending=False)))
