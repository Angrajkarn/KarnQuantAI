import subprocess,concurrent.futures,time,pathlib,pandas as pd
base='https://archives.nseindia.com/content/'
files=['cm/BhavCopy_NSE_CM_0_0_0_20261224_F_0000.csv.zip','fo/BhavCopy_NSE_FO_0_0_0_20261224_F_0000.csv.zip','equities/sec_bhavdata_full_24122026.csv']
days=pd.read_csv('v6calendar.csv').query("'2026-06-01'<=d<='2026-08-31'").d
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
