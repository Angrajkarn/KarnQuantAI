"""Fetch missing research inputs into a staging directory only."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,time,json,sys
import pandas as pd

def paths(d):
    yield 'indices',f'ind_close_all_{d:%d%m%Y}.csv'
    yield 'fo',f'BhavCopy_NSE_FO_0_0_0_{d:%Y%m%d}_F_0000.csv.zip'

def fetch(job):
    folder,name=job
    if any((root/name).exists() for root in [Path('work21'),Path('raw23')]):
        return
    tmp=Path('raw23',name+'.tmp')
    time.sleep(.65)
    r=subprocess.run(['curl','-fsS','--max-time','35','https://archives.nseindia.com/content/'+folder+'/'+name,'-o',str(tmp)])
    if not r.returncode:
        tmp.rename(Path('raw23',name))
    else:
        print('missing',name,flush=True)

if __name__=='__main__':
    Path('raw23').mkdir(exist_ok=True)
    dates=list(pd.read_parquet('local_panel16.parquet',columns=['d']).d.unique())+list(pd.to_datetime(json.load(open('snap21/manifest.json'))['sessions']))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch,[job for d in dates for job in paths(pd.Timestamp(d))]))
