"""Run in a new working copy. Local files only, no broker calls."""
import os,subprocess,sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
os.environ.update(PYTHONPATH=str(Path.cwd())+os.pathsep+os.environ.get('PYTHONPATH',''),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2')
for args in [['train.py'],['replay.py'],['research.py'],['horizons.py'],['dashboard.py'],['scripts/verify.py'],['-m','unittest','discover','-s','tests','-v']]:
    print('Running',args,flush=True)
    subprocess.run([sys.executable,*args],check=True)
