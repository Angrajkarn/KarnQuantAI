from pathlib import Path
import pandas as pd,subprocess,time
p=Path('raw');p.mkdir(exist_ok=True)
def collect(start,end):
 for dt in pd.bdate_range(start,end)[::-1]:
    s=dt.strftime('%d%m%Y');f=p/(s+'.csv')
    if f.exists():continue
    url=f'https://archives.nseindia.com/products/content/sec_bhavdata_full_{s}.csv'
    r=subprocess.run(['curl','--max-time','12','-fsSL',url],capture_output=True)
    if r.stdout.startswith(b'SYMBOL,') and r.returncode==0 and len(r.stdout)>30000:f.write_bytes(r.stdout)
    print(s,len(r.stdout),flush=True)
    time.sleep(.45)
if __name__=='__main__':collect('2026-08-01','2026-12-21')
