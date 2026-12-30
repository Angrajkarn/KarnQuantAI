import zipfile,glob,os,time,shutil
import pyarrow.parquet as pq
from pathlib import Path
files=[];num=0
def write():
 global files,num
 if not files:return
 num+=1
 with zipfile.ZipFile('tmpHF.zip','w') as z:
  for p in files:z.write(p,arcname=p.name)
 os.replace('tmpHF.zip','saved/Supplement_%02d.zip'%num)
 files=[]
for i in range(20):
 p=Path(f'hfstage/p1_{i}.parquet')
 while str(i) not in Path('extract.log').read_text().splitlines():
  if 'Traceback' in Path('extract.log').read_text():raise RuntimeError('check transform')
  time.sleep(2)
 assert pq.read_metadata(p).num_rows>0
 if p.stat().st_size>85000000:
  import pyarrow as pa
  for j,b in enumerate(pq.ParquetFile(p).iter_batches(3000000)):
   q=Path(f'split{i}_{j}.parquet');pq.write_table(pa.Table.from_batches([b]),q,compression='zstd')
   if sum(f.stat().st_size for f in files)+q.stat().st_size>85000000:write()
   files.append(q)
 else:
  if sum(f.stat().st_size for f in files)+p.stat().st_size>85000000:write()
  files.append(p)
write()
