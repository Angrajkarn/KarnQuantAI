import pandas as pd,subprocess,concurrent.futures as cf,pathlib,time
c=pd.read_csv('cal.csv',parse_dates=['d'])
o=pd.read_csv('out/options_audit.csv',parse_dates=['day'])
jobs=[]
for d in c[c.E.isna()].d:
 f=d.strftime('%d%b%Y').upper()
 u='https://archives.nseindia.com/content/'
 jobs.append((d,u+'historical/EQUITIES/'+f[5:]+'/'+f[2:5]+'/cm'+f+'bhav.csv.zip' if d.year<2025 else 'https://archives.nseindia.com/products/content/sec_bhavdata_full_01022025.csv','eq'+f))
for d in c[c.F.isna()|((c.d<'2019-10-01')&(c.d>='2010-01-01')&~c.d.isin(o.day))].d:
 f=d.strftime('%d%b%Y').upper()
 u='https://archives.nseindia.com/content/'
 jobs.append((d,u+('historical/DERIVATIVES/'+f[5:]+'/'+f[2:5]+'/fo'+f+'bhav.csv.zip' if d.year<2025 else 'fo/BhavCopy_NSE_FO_0_0_0_'+d.strftime('%Y%m%d')+'_F_0000.csv.zip'),'fo'+f))
def fetch(j):
 d,u,f=j;time.sleep(.8)
 r=subprocess.run(['curl','-fsSL','--max-time','25',u,'-o',f],capture_output=True)
 return [d,u,f,r.returncode]
with cf.ThreadPoolExecutor(2) as pool:pd.DataFrame(pool.map(fetch,jobs),columns=['d','url','file','code']).to_csv('out/patch.csv',index=False)
