import concurrent.futures as cf, json, subprocess, hashlib
from pathlib import Path
import pandas as pd,pyarrow.parquet as pq
D=Path('data');D.mkdir(exist_ok=True)
eq='BharathPESU/nifty50-1min-data'
fo='rissin/nse-options-intraday'
def fetch(task):
    repo,remote,name=task
    p=D/name
    try:
        if not p.exists():
            tmp=p.with_suffix('.part')
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','300','https://huggingface.co/datasets/'+repo+'/resolve/main/'+remote,'-o',str(tmp)],check=True)
            if repo==eq:
                frame=pd.read_csv(tmp,parse_dates=['date'])
                assert frame.date.is_unique and len(frame)>10000
                frame.to_parquet(tmp,index=False,compression='zstd')
            pq.ParquetFile(tmp).metadata
            tmp.rename(p)
        print(name,p.stat().st_size,pq.ParquetFile(p).metadata.num_rows,flush=True)
    except Exception as e:print('ERROR',name,str(e)[:150],flush=True)
if __name__=='__main__':
    tasks=[(fo,f'upstox_intraday/{s}/{s}_{y}.parquet',f'{s}_{y}.parquet') for y in [2025,2024,2026,2023,2022] for s in ['NIFTY','BANKNIFTY'] if not(y==2022 and s=='BANKNIFTY')]
    stocks='HDFCBANK INFY TCS ICICIBANK SBIN ITC AXISBANK LT MARUTI SUNPHARMA HCLTECH WIPRO BHARTIARTL'.split()
    tasks[1:1]=[(eq,s+'_minute.csv',s+'.parquet') for s in stocks[:5]]
    tasks+=[(eq,s+'_minute.csv',s+'.parquet') for s in stocks[5:]]
    with cf.ThreadPoolExecutor(4) as pool:list(pool.map(fetch,tasks))
