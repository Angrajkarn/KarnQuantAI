# KarnQuantAI v3 • NSE daily derivatives
Research cut-off 21 December 2026 | Simulation only

## Decision
Keep the system offline. There is no verified 80% net trading win rate. A new after-cost model generated zero qualifying opportunities at the three tested thresholds. No order or paid feed was used.

## Data
1,553 distinct daily reports from 1 September 2020 to 21 December 2026 contained 73,430,749 rows. The import kept 19,554,723 active futures and options rows after filtering volume, invalid prices, expired and ambiguous duplicate keys. The 76 monthly Parquet partitions occupy 309,384,909 bytes before ZIP packaging. We excluded older dates covered by v2 futures. Daily options bars and prior one-minute history overlap in calendar time. They are different resolutions of related observations, not independent evidence.

Twenty recent reports were retrieved from the official NSE archives. For earlier dates and gaps we used a public mirror pinned to revision 0e793a9aa7c0c6e0925cebfa90305ec9729ad11d. Direct NSE files took precedence for shared dates. See audit.csv for each date, source, SHA-256 and retained row count. The source file names and trade dates were checked. The entire exchange calendar and corporate actions were not independently reconciled. The next available report within four days is used as the outcome, so gaps can change the effective horizon.

- https://archives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_20261221_F_0000.csv.zip
- https://github.com/SantoshSrinivas79/NSE-FNO-Data-bank
- https://www.nseindia.com/all-reports-derivatives

## Test design
Select by signal-day volume of at least 100 and 3–45 calendar days to expiry. For each date, symbol, instrument type and call or put side, rank by volume and break ties by expiry then strike. Predict whether the next observed session closes above its open for the same contract. An unchanged price is a negative label. Features include current intraday return, range, relative position of the close, volume, open interest and its change, days to expiry, weekday, instrument flags and cross-sectional statistics. No next-day observation is used to rank contracts or train features.

Four expanding tests cover 2024, 2025, January–July 2026 and August–December 2026. The logistic regression and LightGBM models were trained only on outcomes before each test block. The ensemble averages their uncalibrated scores. Results describe 444,877 matched contract observations with shared market exposures. Missing labels, excessive gaps, boundaries and pending dates are excluded from accuracy and counted in results/metrics.csv. Direction is distinct from net P&L.

## Latest test
Signal dates begin 3 August 2026. Last available outcome is 21 December. Baseline always chooses the historical majority class.

| Group | Evaluated | Unscored | Ensemble accuracy | Baseline | Balanced accuracy | ROC AUC |
|---|---:|---:|---:|---:|---:|---:|
| Futures | 19,976 | 222 | 49.65% | 54.66% | 48.87% | 0.505 |
| Options | 39,484 | 475 | 60.77% | 60.79% | 49.98% | 0.552 |

Approximate day-resampling 95% intervals for direction accuracy are 46.48–53.01% for futures and 59.52–62.03% for options. This preserves within-day clustering but ignores serial dependence between days.

## Why the apparent 88.89% is misleading
Across all four periods, only 108 of 294,232 options observations had a score below or equal to 0.20 or above or equal to 0.80. All 108 predicted flat or down. 96 labels matched, including seven flat outcomes. The calls covered just 21 dates. 78 contracts ended on expiry day. 39 calls came from 23 January 2026 alone. In the last period, 26 of 34 matched across just four dates. That is 76.47%, with no evidence for profitable long entries. A short options trade would require separate margin, execution and tail-risk analysis and was never simulated.

## Separate cost-aware test
For one-lot long options the exploratory label deducts an illustrative ₹60 plus 0.5% of entry and exit premium turnover. This is not a verified tariff. Only matched lots and observed next sessions were scored. 211,334 training observations and 39,470 later tests, 51 unresolved. Of the tests 37.18% were profitable after these assumptions. ROC AUC was 0.572. The maximum predicted positive score was 0.4877. No simulated entries at 0.50, 0.55 or 0.80. The risk screen allows a maximum ₹150 full premium plus cost exposure on ₹15,000. There is no realized sample from which to estimate win rate. The test reused the latest period for exploratory research. Reserve new dates for prospective validation.
