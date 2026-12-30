import datetime as dt,io,zipfile,subprocess,time,sys
from pathlib import Path
import pandas as pd
def daily(d):
    day=d.strftime('%Y%m%d')
    p=Path('source')/(day+'.zip')
    if p.exists():return
    url=f'https://archives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{day}_F_0000.csv.zip'
    a=subprocess.run(['curl','--max-time','25','-fsSL',url],capture_output=True)
    if a.returncode:print(day,'unavailable',a.returncode,flush=True);return
    z=zipfile.ZipFile(io.BytesIO(a.stdout))
    with z.open(z.namelist()[0]) as f:
        if b'TradDt' not in f.readline() or not f.readline().startswith(str(d).encode()):raise ValueError(day)
    p.write_bytes(a.stdout);print(day,len(a.stdout),flush=True)
if __name__=='__main__':
    Path('source').mkdir(exist_ok=True)
    for d in pd.bdate_range(sys.argv[1],sys.argv[2])[::-1]:
        daily(d.date());time.sleep(1)
