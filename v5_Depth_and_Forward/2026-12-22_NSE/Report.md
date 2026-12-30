# KarnQuantAI | 22 December 2026 | NSE close
**Decision – abstain.** ₹15,000 virtual cash, zero orders, zero spending. No qualifying independent forward trades in this run (0/1,000). Net ₹0, drawdown 0%, double-cost result ₹0. After-cost win rate, profit factor and expectancy are undefined. No success or pause.

## Prospective record
At 19:21:33 IST the frozen v4 challenger using v3 features (training outcomes before 1 August 2026, hash in close.log) scored 439 options for the next verified NSE session, expected 23 December. Scores estimate positive net outcomes and are not calibrated guarantees. Maximum 0.428812. Zero of 439 reached 0.80. No fallback. Preserve the original CSV and timestamp. Match by symbol, type, strike, side, expiry and unchanged lot. Record missing outcomes separately. Evaluate all matched scores as diagnostics only. Never convert a rejected score into a trade after seeing prices.

Screen by volume at least 100 and 3–45 days to expiry, highest volume per underlying/type/side. Only the top score can qualify. Simulation assumes one lot from next open to close with ₹60 plus 0.5% of both premiums times lot, doubled for stress. Limit full premium plus entry allowance (1.01 times premium plus ₹60) to ₹150. No substitutions. A future implementation must verify affordability before any simulated entry. Require 1,000 independent out-of-sample trades, 80% net winners, positive expectancy, profit factor above 1.5, drawdown below 10% and positive stress P&L.

## Historical research only
Class = price increased, flat grouped with down. Directional accuracy uses a 0.5 cutoff. Balanced accuracy averages recalls.
    
| Sample | Coverage | Directional | Balanced | Constant directional / balanced |
|---|---:|---:|---:|---:|
| 22 Dec futures, open to close |221/221|78.73%|49.15%|19.91% / 50% always up|
| 22 Dec options, open to close |438/438|68.95%|50.00%|68.95% / 50% always non-up|
| 17 Dec depth, next five-second midpoint |532,574/540,000 nominal slots|52.48%|51.87%|51.53% / 50% always non-up|

The 659 v3 predictions were reconstructed after the opening and do not qualify as forward evidence. Always non-up also scored 80.09% on futures. No simulated fills from these rows.

Depth hypothesis – five levels of imbalance, spread, size and recent changes improve on top-level imbalance. LightGBM trained 8 Oct (527,818 rows), selected 75 vs 25 trees by 19 Nov log loss (533,812), then evaluated on 17 Dec 2026. Top imbalance scored 51.14% directional and 51.43% balanced. Depth AUC 0.5343. Of 160,103 positive predictions, only 20.17% had next bid above original ask even before costs. None reached 0.80. No execution inference. One test day, correlated observations, unknown contract mapping, assumed UTC for naive exchange times and conditioning on next quote availability limit interpretation. Do not reuse this holdout to tune.

[Public sample](https://www.kaggle.com/datasets/vaibhav9401/nifty-raw-ticks-2026-10-08) and corresponding 2026-11-19 and 2026-12-17 date slugs. Sampled dates only, no continuous history claimed. Source redistribution rights unclear, no tick files retained in Drive. One JSONL per date, latest valid observation per token per five seconds, lag 0–3 seconds, age at most two seconds, uncrossed sorted ladders, consecutive bins required. 120 tokens per day. No claim of authenticated market access.

## Increment and audit
[Official reports](https://www.nseindia.com/all-reports). Original names and SHA-256 in close.log. Prefix https://archives.nseindia.com/ with content/fo/ for derivatives, products/content/ for cash and content/indices/ for indices. Prior cash and FO manifests ended 21 Dec, no duplicate dates or missing weekdays from 1–22 Dec including this increment. Earlier history gaps remain outside this check. Exchange dates checked, not publication times. Unique contract keys and IDs, expiry, lot, strike, side, OHLC and volume checks in close.py. Kept 20,712 of 42,696 FO rows (662 futures and 20,050 options), 2,819 EQ and 152 of 153 index rows. Index checks cover unique names, date, positive close and ordered high/low only.

Tracked Drive data bytes, excluding models, notebooks, research archives and temporary extracts. v2 parquet parts 2,029,981,820 + v3 monthly archives 309,393,965 + v4 cash 58,807,662 + today's three data files 604,320 = 2,398,787,767 bytes (0.02399% of decimal 10 TB). This is a file-size subtotal, not unique economic observations across different frequencies.

Audit.zip includes source checksums, model, metrics, retrospective comparison and scripts. Reproduction requires original inputs, prior v3 audit/results under prior/, v4 sources and output under old/, and matching v3-cost.txt under rerun/. Use a clean scratch directory with out/ created. Run book.py with each ISO date then without arguments. close.py regenerates the timestamp, so never overwrite the frozen journal. Dependencies include Python, pandas, numpy, pyarrow, orjson, lightgbm and scikit-learn.
