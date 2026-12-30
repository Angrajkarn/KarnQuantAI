import pandas as pd,subprocess,concurrent.futures as cf,time,zipfile
from pathlib import Path
a=pd.read_parquet('../v4NSE-cash.parquet',columns=['d'])
def get(d):
 f=pd.Timestamp(d).strftime('%d%b%Y').upper()
 url='https://archives.nseindia.com/content/historical/DERIVATIVES/'+f[5:]+'/'+f[2:5]+'/fo'+f+'bhav.csv.zip'
 p=Path('gap/'+f+'.zip')
 if not p.exists():
  time.sleep(.7)
  subprocess.run(['curl','-fsSL','--max-time','18',url,'-o',str(p)])
 return [d,url,p.name,zipfile.is_zipfile(p)]
with cf.ThreadPoolExecutor(4) as ex:r=list(ex.map(get,sorted(a.d[a.d.between('2019-10-01','2020-08-31')].unique())))
pd.DataFrame(r,columns=['date','url','file','zip']).to_csv('out/gap.csv',index=False)
