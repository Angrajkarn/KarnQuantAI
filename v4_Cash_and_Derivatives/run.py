"""Reproduce the frozen research comparison. Run from a new extracted folder."""
from pathlib import Path
import hashlib,os,subprocess,sys
os.chdir(Path(__file__).resolve().parent)
for file in ['NSE-cash.parquet','v3/results/selected.parquet']:
    with open(file,'rb') as f:s=hashlib.file_digest(f,'sha256').hexdigest()
    if s!=dict(line.strip().split() for line in open('hashes.txt'))[file]:raise ValueError('Unexpected input '+file)
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2')
for f in ['reference.py','train.py','assess.py','costs.py','challenger.py','test_v4.py']:
    print(f,flush=True)
    subprocess.run([sys.executable,'-u',f],check=True)
