# KarnQuantAI v6 | Twenty-year daily study | 23 December 2026
**Decision: keep this model offline.** The top-ranked daily stock portfolio lost ₹8,464.68 against ₹7,013.61 lost by the turnover benchmark. No live trades, fees paid, or changes to frozen forward journals. Neither result qualifies for the 80% goal.

## Data boundary
23 December 2006 through 22 December 2026 inclusive. The first observed session is 26 December 2006. Excluded the in-progress 23 December 2026 session. The 4,953 candidate dates combine observed data and two index histories. This is daily coverage, not a full tick, depth, intraday, or corporate-action archive. Missing dates in all sources cannot be detected. See calendar.csv for each blank and years.csv for counts.
    
| Segment | Rows after merging | Sessions | Missing dates |
|---|---:|---:|---:|
| EQ | 7,611,979 | 4,952 | 1 |
| Stock and index futures | 2,286,796 | 4,945 | 8 |
| Stock and index options | 28,870,425 | 4,939 | 14 |

13,660,086 additional records comprise 3,435,701 equities, 4,943 futures, 10,161,610 options and 57,832 separate participant positions. The combined bar count is 38,769,200. Stored data increment 171,478,591 bytes. Prior subtotal 2,417,810,947 bytes, current 2,589,289,538 bytes, 0.02589% of 10 TB. Models, temporary files, audit bundles and predictions excluded.

## Independent-of-training historical period
Models used 1,251,384 selected training examples with outcomes through 2023. The 736 test signal days started January 2024. Dates overlap earlier research. Counts are correlated securities, not independent trades. No retuning. Constant baseline uses each training majority with balanced accuracy 50%. Flat grouped with down.

| Segment | Matched of 73,600 | Direction | Majority | Balanced | AUC |
|---|---:|---:|---:|---:|---:|
| EQ | 73,583 | 55.71% | 55.24% | 50.67% | 0.535 |
| Futures | 73,592 | 52.47% | 52.25% | 51.01% | 0.525 |
| Options | 73,524 | 62.82% | 62.83% | 50.03% | 0.546 |

## ₹15,000 historical simulations
Each scenario starts separately. Daily sizing at previous close may leave the portfolio unable to afford new positions after losses. Counts therefore depend on the cost scenario. A missing or unaffordable top selection is skipped without substitution. Same-day trades assume opening and closing print fills. No adjustment for locked markets, intra-day drawdown or symbol changes. Derivatives are evaluated on direction only. Historical lot and margin terms are insufficient for a consistent trading simulation.

| Rule | Trades | Net winners | Net P&L | Drawdown | Profit factor | Mean P&L |
|---|---:|---:|---:|---:|---:|---:|
| Top score | 170 | 47 (27.65%) | −₹8,464.68 | 56.94% | 0.303 | −₹49.79 |
| Turnover | 147 | 54 (36.73%) | −₹7,013.61 | 52.80% | 0.584 | −₹47.71 |
| Top score, double costs | 109 | 17 (15.60%) | −₹9,475.66 | 63.27% | 0.136 | −₹86.93 |
| Turnover, double costs | 77 | 20 (25.97%) | −₹7,728.33 | 55.52% | 0.405 | −₹100.37 |

The independent forward account remains ₹15,000. No qualifying trades added. No new forecast during the active session. The previous forecasts must be matched separately after official closing reports. No promotion or pause.
# Sources and reuse
Private, noncommercial Indian market research. Preserve attribution and the source terms. No raw paid feeds.
* 2006–2017 EQ partial endpoint years from Mayookh Lad's annual CC0-labelled Kaggle archives https://www.kaggle.com/datasets/mayookhlad/nsecashmarketbhavcopies2006 through the corresponding 2017 slug. Existing v4 and 22 December EQ supplied later dates.
* Early derivatives from https://code.google.com/archive/p/nsedump/downloads . Verify files.json checksums, then use the nested daily bhavcopies. Only dates inside the window before 2010 are kept. No source database execution.
* 2010–4 October 2019 options, derived from Rasi96's NSE F&O archive https://www.kaggle.com/datasets/rasi96/nse-f-and-o-bhavcopies-2010-2019 . The source labels this CC BY-NC-SA 3.0 IGO https://creativecommons.org/licenses/by-nc-sa/3.0/igo/ . The two derived Options ZIPs for this period retain that license. Converted CSV to typed Parquet and filtered invalid and inactive contracts.
* NSE direct daily CSV/ZIP reports for missing sessions are listed in patch.csv and gap.csv. Additional July 13 report https://archives.nseindia.com/content/historical/DERIVATIVES/2020/JUL/fo13JUL2020bhav.csv.zip . Existing v2 Futures-EOD and v3 monthly derivatives plus 22 December close supplied later and overlapping periods. Archive names for the original v2–v5 files in the scripts have a local version prefix.
* Participant positions https://www.kaggle.com/datasets/manish4348/fno-participants-wise-oi-10years-nse . Separate aggregate table. Only positive-total products with four reconciled participant classes. Drop exact duplicates and then exclude conflicting products. Dates are cross-checked with the session union. No assumed publication time. Not a model feature.
* Calendar cross-checks only https://www.kaggle.com/datasets/sudalairajkumar/nifty-indices-dataset and https://www.kaggle.com/datasets/pawanmali/nifty-banknifty-index-history-india-vix . Session union is a coverage diagnostic, not an authoritative exchange calendar. Unobserved dates across every source may be missing.
