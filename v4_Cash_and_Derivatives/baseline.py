import time,os,sys
from pathlib import Path
os.chdir('v3');sys.path.insert(0,str(Path.cwd()))
import fit
orig=fit.build
def wrap():
 start=time.perf_counter();x=orig();print('build',time.perf_counter()-start,flush=True);return x
fit.build=wrap
start=time.perf_counter()
fit.main()
print('total',time.perf_counter()-start)
