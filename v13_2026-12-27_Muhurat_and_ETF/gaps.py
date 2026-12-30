import subprocess,concurrent.futures,time,pathlib,pandas as pd
base='https://archives.nseindia.com/content/'
files=[]
days=['2026-10-30','2026-11-08','2026-11-16','2026-11-19']
for d in days:
 for k in ['nsccl/fao_participant_oi','nsccl/fao_participant_vol','indices/ind_close_all']:
  files.append(k+'_'+pd.Timestamp(d).strftime('%d%m%Y')+'.csv')
def get(f):
 p=pathlib.Path('raw')/f.split('/')[-1]
 if p.exists() and p.stat().st_size:return
 time.sleep(.55)
 r=subprocess.run(['curl','-fsSL','--max-time','22',base+f,'-o',str(p)+'.tmp'])
 if not r.returncode:pathlib.Path(str(p)+'.tmp').rename(p)
 else:print(f,flush=True)
with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(get,files))
