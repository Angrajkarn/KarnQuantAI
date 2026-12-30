# KarnQuantAI v16 | 30 December 2026
Keep the delivery model offline. This run uses completed public reports through 29 December only. The v15 forecast journal remains unchanged and pending. No orders, payments or new verified independent trades. ₹15,000 independent paper account unchanged. Previous hypothetical GCSL loss remains in v15.

## Ingestion
Added 331,636 records. Sources and SHA-256 checksums in sessions.csv, manifest.csv and participant_audit.csv. Compressed new data 6,372,560 bytes. Tracked subtotal 5,708,634,163 of 10 trillion bytes excluding research artifacts. No full quota recount.

* 308,223 new delivery and activity rows across 3,060 symbols. All 146 dates in the January–July 2025 reference calendar plus 24, 28 and 29 December 2026. Matched by date, symbol and EQ prices and volume. Excluded 49 records failing checks. The 1 February 2025 session is in v6 addE, absent in v4 cash and v3 audit. Rebuilt with its verified 2,007 matches before reporting results. No duplicate OHLCV saved.
* 667 futures and 22,694 options for 29 December passed activity, instrument ID, unique contract, expiry, price and open-interest lot checks. Full report volume matches all six participant products. Excluding expiring contracts brings open interest within 0.385 contract of participant totals. Excluded both index-option OI groups from participant data because participant sums failed. Retained 40 participant rows.
* 12 additional complete index bars. The revised report preserved the previous rows and added 16, of which four lacked valid OHLC. The repeated cash report matched v15 and was skipped.

## Historical test
Trained four histogram gradient boosting classifiers on 61,921 examples across 96 outcome dates through May 2025. Price and turnover features versus additional delivery share, average trade size, VWAP and five-session changes. June 2 through July 31 covered 30,444 of 30,473 candidates across 44 dates. Require consecutive history and next session, screen price basis changes, no imputation. Prior day availability assumed. Scores across stocks are correlated. The test dates are historical and have appeared in earlier project research. No threshold tuning. A preliminary run lacked the 1 February supplement. The corrected rerun used identical settings.

|Rule|Directional|Balanced|After-cost label AUC|
|---|---:|---:|---:|
|Always non-up / constant net score|56.69%|50.00%|0.5000|
|Price and turnover|56.60%|50.52%|0.5448|
|With delivery|56.77%|50.68%|0.5497|

Each diagnostic starts separately at ₹15,000. Size whole shares from ₹10,000 divided by prior close, skip unaffordable fills, enter next open and exit close. Assumed ₹20 plus 0.1% on both legs. Drawdown uses session-close equity. Top daily picks are hypothetical. No qualified trades at the 0.80 threshold. Net and double-cost P&L ₹0, drawdown 0%, win rate, expectancy and profit factor undefined. No claim of executable fills or success.

The independent ranking check scored all candidates before matching outcomes. ONEPOINT switched from EQ on 16 June to BE on 17 June. Both classifiers ranked it first. It was skipped without substitution. Final ledger supersedes provisional matched-only rankings. The maximum delivery net score was 59.53% overall and 57.61% on matched rows. Scores are uncalibrated.

|Diagnostic|Trades|After-cost wins|Net INR|Drawdown|Expectancy INR|Profit factor|Double-cost net INR|
|---|---:|---:|---:|---:|---:|---:|---:|
|Turnover|44|14 (31.82%)|-3131.65|25.85%|-71.17|0.476|-4829.01|
|Price|43|13 (30.23%)|-3482.47|25.17%|-80.99|0.419|-5337.91|
|Delivery|26|5 (19.23%)|-5704.25|38.03%|-219.39|0.160|-6232.58|

Double-cost counts were 44, 41 and 25. Different capital paths limit comparisons. The small increase in balanced accuracy did not translate into better net results. Do not use this test window for further tuning.
