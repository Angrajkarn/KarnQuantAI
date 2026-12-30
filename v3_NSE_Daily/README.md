# Reproduce v3
Use Python 3.12 and a separate local directory. Download the four NSE-months ZIP files alongside this extracted project. For a fresh private working copy run:

    python -m pip install -r requirements.txt
    python check.py .
    python fit.py
    python evaluate.py
    python audit_signals.py
    python net.py
    python verify.py

check.py restores 76 monthly partitions with hash validation. If the ZIPs are elsewhere, supply their parent directory. Model weights and evaluation records are already provided. The larger intermediate selected.parquet is rebuilt by fit.py. Do not load untrusted joblib files. The program uses no broker API.

For one local refresh after 19:00 IST, run python refresh.py after restoring the files. For a foreground loop use python daily.py on a persistent computer. It checks once after 19:00 IST when awake. Stop with Ctrl+C or create HALT in this folder. No hosted scheduler is active. The script does not sync files to Drive automatically. It writes incremental research runs under runs and retains the previous snapshots. On systems lacking hard links, snapshots take extra disk space. Run a single instance. No subscriptions or payments are needed. curl must be available.

The refresh script checks up to 20 newer weekdays per cycle, logs unavailable reports, and rebuilds models when data arrives. Missing early dates can be skipped if a later file is available. Audit the gaps before prospective conclusions. Previous forecast checks describe the next available archive only. No historic backfill should be counted as prospective. The current test block uses fixed pre-block training dates. The included verify.py checks the original snapshot only. The network collector and no-new-data path were exercised. Unattended operation and future NSE formats remain unverified.

For source reproduction, retrieve the pinned mirror ZIP from GitHub, save it as mirror.zip, place the direct reports listed in audit.csv under source/YYYYMMDD.zip and run python ingest.py from a clean folder. pack.py is a release tool for generating new bundles. Keep independent versions separate.
