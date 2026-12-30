import subprocess,concurrent.futures,time,pathlib,pandas as pd
base='https://archives.nseindia.com/content/'
files=[]
days=pd.read_csv('v6calendar.csv').query("'2026-09-01'<=d<='2026-12-22'").d
for d in days:
 for k in ['indices/ind_close_all']:
  files.append(k+'_'+pd.Timestamp(d).strftime('%d%m%Y')+'.csv')
def get(f):
 p=pathlib.Path('raw')/f.split('/')[-1]
 if p.exists() and p.stat().st_size:return
 time.sleep(.55)
 r=subprocess.run(['curl','-fsSL','--max-time','22',base+f,'-o',str(p)+'.tmp'])
 if not r.returncode:pathlib.Path(str(p)+'.tmp').rename(p)
 else:print(f,flush=True)
with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(get,files))
