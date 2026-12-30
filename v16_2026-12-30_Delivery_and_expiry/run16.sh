set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
python validate16.py
python model16.py
python check16.py
