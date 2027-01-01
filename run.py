"""Default offline research runner. Never connects to a broker."""
import os
import runpy

if __name__ == '__main__':
    os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2')
    runpy.run_module('v22_ev.study', run_name='__main__')
