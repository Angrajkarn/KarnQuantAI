from pathlib import Path
import pandas as pd,sys,os
os.chdir('v3')
sys.path.insert(0,str(Path.cwd()))
import fit
# Start at the same archived contract panel as the new model.
fit.build=lambda: pd.read_parquet('results/selected.parquet')
import time
t0=time.perf_counter()
fit.main()
print('reference with panel',time.perf_counter()-t0)
