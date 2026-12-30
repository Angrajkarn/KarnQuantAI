"""One incremental, offline-safe run. Run after NSE close in a persistent local copy."""
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import pandas as pd,os,subprocess,sys,time,json,hashlib,shutil
from recent import daily
from ingest import parse
def run():
    now=datetime.now(ZoneInfo('Asia/Kolkata'))
    last=now.date()-timedelta(days=int(now.hour<19))
    root=Path('runs');root.mkdir(exist_ok=True)
    snapshots=sorted(f for f in root.glob('*/READY'))
    base=snapshots[-1].parent if snapshots else Path('.')
    old=pd.read_csv(base/'audit.csv',dtype={'day':str})
    days=set(old.day)
    start=pd.Timestamp(max(days))+pd.Timedelta(days=1)
    new=[]
    Path('source').mkdir(exist_ok=True)
    for t in pd.bdate_range(start,last)[:20]:
        day=t.strftime('%Y%m%d'); p=Path('source')/(day+'.zip')
        daily(t.date())
        time.sleep(1)
        if not p.exists():continue
        buf=p.read_bytes()
        df,n=parse(buf,day)
        if len(df)<100:raise ValueError(day)
        new.append((day,df,[day,str(p),hashlib.sha256(buf).hexdigest(),n,len(df)]))
    if not new:
        print('No new usable reports');return
    dest=root/now.strftime('%Y%m%d-%H%M%S');dest.mkdir()
    sub=dest/'months';sub.mkdir()
    for f in (base/'months').glob('*.parquet'):
        try:os.link(f,sub/f.name)
        except OSError:shutil.copyfile(f,sub/f.name)
    for day,df,row in new:
        f=sub/(day[:6]+'.parquet')
        if f.exists():
            df=pd.concat([pd.read_parquet(f),df],ignore_index=True)
            f.unlink()
        assert not df.duplicated(['d','type','symbol','expiry','side','strike']).any()
        df.to_parquet(f,index=False,compression='zstd')
        old.loc[len(old)]=row
    old.to_csv(dest/'audit.csv',index=False)
    subprocess.run([sys.executable,str(Path('fit.py').resolve())],cwd=dest,check=True)
    prior=base/'results'/'retrospective_unscored.csv'
    if prior.exists():
        past=pd.read_csv(prior,keep_default_na=False,parse_dates=['d','expiry'])
        data=new[0][1]
        signed=past.merge(data,on=['symbol','type','expiry','strike','side'],suffixes=['_signal','_outcome'],how='left')
        signed['up']=signed.close.gt(signed.open).where(signed.close.notna())
        signed.to_csv(dest/'previous_forecast_check.csv',index=False)
    for program in ['net.py','audit_signals.py']:
        with (dest/(program+'.log')).open('w') as report:subprocess.run([sys.executable,str(Path(program).resolve())],cwd=dest,stdout=report,check=True)
    (dest/'READY').write_text(now.isoformat())
    print('Completed',dest)
if __name__=='__main__':run()
