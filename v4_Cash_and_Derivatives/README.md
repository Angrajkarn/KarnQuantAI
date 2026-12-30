# KarnQuantAI v4 • cash and derivatives research
This release is separate from v3. See Findings.md for performance and limits. There is no network feed or order path in the training runner.

## Reproduction
Place NSE-cash.parquet in the root of a fresh extracted copy, next to run.py. Use Python 3.12 in a clean virtual environment on Linux with libgomp1 available.

    python -m pip install -r requirements.txt
    python run.py

The runner verifies the cash and derivatives snapshots, retrains the v3 reference on its frozen selection, builds the new feature table, runs four chronological test periods for each asset group, measures batch prediction time, and runs cost diagnostics and tests. Do not mix in new outcomes while comparing these results. The runner regenerates output, including model files, so use a fresh copy. A second run reuses a feature cache keyed to the source code and both input hashes. The Colab launcher uses a temporary runtime folder. Mounting Drive requires user authentication. No Colab run has been verified.

## Inputs
NSE-cash.parquet consolidates a community daily dataset and EQ rows from 93 later direct NSE reports. sources.csv lists each accepted direct URL, hash and original EQ row count. cash.log records rejected dates. The static historical source was retrieved from https://huggingface.co/datasets/Abhishek9045/nse-bhavcopy-data/resolve/3cb5a453795354313ded2275726c6994a19c7d44/Master_EQ_Bhavcopy_Till_July.parquet . The source is a third-party snapshot. Verify provider terms before redistribution. The original NSE EQ report pattern is https://archives.nseindia.com/products/content/sec_bhavdata_full_DDMMYYYY.csv . Optional archival scripts collect.py and cash.py can be used in a separate working copy with the source parquet named cash.parquet. Never replace the frozen input hashes to force a match.

v3/results/selected.parquet is the previously selected derivatives panel. It is bundled for offline replication and not counted as new data. v3/fit.py contains the original selection and reference code. End-of-day prices are research observations rather than guaranteed fills. Prices were not independently adjusted for corporate actions. Matching uses symbol and date, with no backfilling of missing values. Earlier v2 minute bars overlap some dates and instruments at a different frequency.

## Inspect
- output/comparison.csv compares v3 and v4 side by side. The alternative threshold maximizes sensitivity plus specificity minus one using earlier out-of-sample blocks. It is diagnostic only.
- output/metrics.csv records fixed 0.50 directional results. output/predictions.parquet holds the matched historical scores.
- output/options.txt and output/futures.txt are portable LightGBM models for the final chronological split. Their input order is in train.py. No models have been promoted to live execution.
- output/costs.csv, output/cost_comparison.csv, costs.log and challenger.log show cost checks. v3-style cost features were refit from this panel for a like-for-like comparison. Tiny differences from the previous release can arise from feature scaling and clipping.
- assess.log contains paired error bootstrap intervals and timings. tests.log covers cached inputs, lag features, schemas and joins. Fold cutoffs and score reproduction are also checked while running.
