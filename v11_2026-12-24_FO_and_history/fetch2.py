from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv,subprocess,hashlib,shutil
r=list(csv.DictReader(open('v10Queue.csv')))[2]
size=int(r['bytes_remote']);step=100000000
def fetch(i):
 end=min(i+step,size)
 p=Path('chunk'+str(i))
 if not p.exists() or p.stat().st_size!=end-i:
  subprocess.run(['curl','-fsSL','--retry','2','--max-time','130','--max-filesize',str(end-i),'-r',f'{i}-{end-1}',r['source'],'-o',str(p)],check=True)
 assert p.stat().st_size==end-i
 return p
with ThreadPoolExecutor(4) as pool,open('shard.parquet','wb') as f:
 for p in pool.map(fetch,range(0,size,step)): 
  with p.open('rb') as s:shutil.copyfileobj(s,f)
assert hashlib.file_digest(open('shard.parquet','rb'),'sha256').hexdigest()==r['sha256']
print('verified',size)
