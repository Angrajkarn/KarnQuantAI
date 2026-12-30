from pathlib import Path
import zipfile,subprocess,pandas as pd, numpy as np
if not Path('daily.zip').exists():subprocess.run(['curl','-fsSL','https://www.kaggle.com/api/v1/datasets/download/tanay001/nseindia-futures-options-daily','-o','daily.zip'],check=True)
with zipfile.ZipFile('daily.zip').open('fobhav.csv') as src,open('fut.csv','wb') as dst:
    dst.write(src.readline())
    for row in src:
        if row.startswith(b'FUT'):dst.write(row)
a=pd.read_csv('fut.csv',low_memory=False)
for k in ['TIMESTAMP','EXPIRY_DT']:a[k]=pd.to_datetime(a[k],format='%d-%b-%Y',errors='coerce')
for k in ['CLOSE','OPEN','HIGH','LOW','CONTRACTS','OPEN_INT']:a[k]=pd.to_numeric(a[k],errors='coerce')
a=a.dropna(subset=['TIMESTAMP','EXPIRY_DT','CLOSE','OPEN','CONTRACTS']).drop_duplicates(['SYMBOL','EXPIRY_DT','TIMESTAMP'],keep=False)
print(a.shape,a.TIMESTAMP.min(),a.TIMESTAMP.max(),flush=True)
a.to_parquet('Futures-EOD.parquet',index=False,compression='zstd')
