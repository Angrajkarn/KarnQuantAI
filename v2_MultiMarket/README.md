# KarnQuantAI v2
Use a separate directory from v1. Read Research-v2.md first. The supplied results are offline and can be inspected without a broker account.

## Restore and reproduce
Download the v2_MultiMarket directory and extract KarnQuantAI-v2.zip to a new folder. From the extracted folder, use a Python 3.12 virtual environment. The CPU tests used Linux. Run these commands one at a time. Replace DRIVE_DIRECTORY with the directory containing the 37 Drive objects.

    python -m pip install -r requirements.txt
    python restore.py DRIVE_DIRECTORY
    python sample.py
    python learn.py equity
    python learn.py options
    python future_model.py
    python validate.py
    python smoke.py

Restore verifies each part and the reconstructed files against manifest.json. Only use checkpoints from sources you trust. The local tests verified every whole-file hash and matched Drive object sizes. Uploaded parts were not separately downloaded to repeat hash checks. The results directory includes saved checkpoints, predictions and virtual trades. Training replaces local generated results, so use a new copy. Runtime versions and parallelism can affect scores.

collect.py and futures.py are optional fresh-source importers. They are not required for restoration. Running futures.py downloads a large compressed snapshot. The online collections may change. Use a new workspace for a new snapshot. shards.py creates new storage parts and replaces the manifest for that snapshot. sample.py caches finished windows. Never combine cached windows with revised sources.

## Continuous local operation
The network client only calls Groww GET endpoints /v1/live-data/quote and /v1/historical/candles. It requires an existing authorized token in GROWW_ACCESS_TOKEN, entered locally outside the project. Never share tokens, place them in Drive, or activate paid services for this test. If existing access is unavailable, use offline replay. No broker call was made during verification. See https://groww.in/trade-api/docs/curl/live-data and https://groww.in/trade-api/docs/curl/backtesting .

    python stream.py CASH:INFY
    python forward.py INFY

Use one command at a time. The first records snapshots only (CASH or FNO with the exact trading symbol). The second runs a single-equity forward simulation. Choose a ticker in results/equity.json. At 10:16, 12:16 and 14:16 IST it requests the 60 closed minutes ending one minute before the decision and scores them if available. No warmed-up token, missing history, stale data or low scores may mean no entries. Both use weekday market-hour polling, not a holiday calendar. A closed exchange should have stale timestamps. They use local SQLite files and stop after three consecutive feed errors or a local HALT file. Delete the HALT marker only when intentionally restarting. Run one process per working directory. Monitor session expiration. No scheduler or paid host is included.

The simulator uses virtual whole shares at observed ask and exits at bid with an additional approximate cost. It limits exposure by ₹15,000 starting equity and risk budgets, has a 0.65% stop, 1.5% target and 15-minute time exit. Stale or missing quotes may leave a position unresolved. Inspect virtual.db before any restart. No real orders exist. An interrupt or HALT does not invent a virtual fill. It is a prototype and not equivalent to the historical size sensitivity study.

## Checks
validate.log contains classifier reproduction and cash simulation results. smoke.log confirms the inference window using a held-out INFY sample, mock candles and synthetic quotes. Results on real historical bars are distinct from API tests. Dependencies are installed inside the current Python environment. Network access for packages is necessary on a new environment.
