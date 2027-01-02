"""Default offline research runner. Never connects to a broker."""
import os
import sys
import runpy

if __name__ == '__main__':
    os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2')
    module = "v22_ev.study"
    if sys.argv[1:2] == ["--ensemble"]:
        del sys.argv[1]
        module = "v26_ensemble.score"
    runpy.run_module(module, run_name="__main__")
