# KarnQuantAI v2 • Indian equities and derivatives
22 December 2026 · Private research · Historical validation only

## Decision
Keep the models offline. Neither transformer beat the constant-direction baseline. The option transformer had higher validation log loss after the first epoch. The first checkpoint was retained. The 13-stock ensemble exceeded the majority baseline by just 0.03 percentage points on pooled direction accuracy. Shared time periods and related strikes make these observations correlated. These small differences are not evidence of a tradable edge.

## Held-out direction results
| Research group | Test dates | Observations | Constant | LightGBM | Transformer | Mean of models |
|---|---|---:|---:|---:|---:|---:|
| 13 NSE stocks | 5 Aug 2024 – 8 Apr 2026 | 16,135 | 52.31% | 52.38% | 51.56% | 52.34% |
| NIFTY and BANKNIFTY calls and puts | 13 Apr – 20 Jul 2026 | 14,461 | 53.25% | 52.43% | 50.67% | 51.72% |
| NIFTY and BANKNIFTY futures | 1 Jan 2018 – 28 Aug 2020 | 1,312 | 49.62% | 50.53% | — | — |

Constant predicts the training majority. The primary metric above counts unchanged prices as down or flat. The ensemble balanced accuracies were 50.43% for equities and 48.98% for options. Futures balanced accuracy was 50.48%. A score of 0.80 is a model output, not a guarantee of 80% precision. No model was promoted. Re-reading this test period for further tuning invalidates it as a fresh test.

## Virtual capital replay
The equity-only diagnostic takes at most one long per time slot, ranking by average model score and then ticker, with 25% of current equity per position, a 15-minute maximum hold and 20 basis points estimated round trip. The 10% account drawdown guard is checked before entries, so the last trade can overshoot. This is a sensitivity analysis with different position sizing from the separate forward simulator. No derivatives fills or account claims.

| Cutoff | Virtual entries | Net winners | Ending INR from 15,000 |
|---|---:|---:|---:|
| 0.80 | 0 | 0 | 15,000.00 |
| 0.55 | 45 | 13 | 14,666.31 |
| 0.50 | 279 | 65 | 13,498.77 |

The 0.55 run lost ₹333.69. Even ignoring whether one could fill all indicated sizes, these entries were unprofitable. The primary threshold has no observed win rate. The earlier RELIANCE study is separate and labels a different outcome.

## Data inventory
23 Parquet files, stored as 37 objects totaling 2,029,981,820 bytes. This is 2.030 decimal GB, 0.0203% of 10 decimal TB. No synthetic padding or duplicates counted for archive size. Row counts describe input records, not verified independent trades.

- Equities • 13,437,931 one-minute records. AXISBANK, BHARTIARTL, HCLTECH, HDFCBANK, ICICIBANK, INFY, ITC, LT, MARUTI, SBIN, SUNPHARMA, TCS, WIPRO. Source https://huggingface.co/datasets/BharathPESU/nifty50-1min-data
- Options • 182,307,387 input records, NIFTY and BANKNIFTY. Source https://huggingface.co/datasets/rissin/nse-options-intraday . Treat this as third-party research data. The source's intraday open interest and settlement fields are unreliable or unavailable. Some files contain stale or zero-volume quotes. The earliest eligible window was 1 Oct 2024. File years do not imply complete coverage.
- Futures • 2,249,311 daily rows after extraction and key filtering, 12 Jun 2000 through 31 Aug 2020. Source https://www.kaggle.com/datasets/tanay001/nseindia-futures-options-daily . This is a legacy sample. A separate attempt to fetch a recent NSE derivatives report returned HTTP 503. No claim of fresh futures observations.
- The archives are for personal research. Check underlying provider terms before redistribution. NSE's historical order and trade products have published charges. No product was purchased. https://nsearchives.nseindia.com/web/mediaattachment/2026-04/Download_Pricing_file_-_Domestic_clients_20260424122229.pdf

## Experiment design
Each eligible equity or option window has 60 one-minute observations, starting at 09:15, 11:15 or 13:15 IST. The target compares the open one minute after that hour with the close of the fifteenth held minute. Contracts are keyed by underlying, expiry, strike and side, with 1–14 calendar days until expiry and premium ₹20–500 at signal time. A complete 76-minute window with valid positive-volume rows is required. This includes future observations and therefore conditions evaluation on subsequent liquidity. The model inputs use only the first 60 minutes. Missing windows, unverified adjustments, hand-selected equities, correlated contracts and absence of bid/ask and lot histories prevent live performance conclusions.

Five normalized candle channels are grouped into twelve patches. The PyTorch encoder uses two layers, four attention heads, width 32, AdamW and three epochs. The best validation checkpoint is retained. LightGBM uses channel summaries. Splits are chronological by whole trading dates, 70% training, 15% validation and 15% test. Equity counts are 74,615 / 16,099 / 16,135 and option counts are 69,437 / 17,039 / 14,461. This is one chronological holdout per group. It is not a full walk-forward test. The futures model predicts next observed session open-to-close direction within a dated contract, taking the nearest eligible expiry and leaving a gap across the split.

## What remains
A current licensed futures source, point-in-time membership and corporate-action reconciliation, exchange-level quote and lot history, walk-forward replication and prospective paper results are still needed. No continuously hosted process, authenticated live session or real order was started. A new holdout with execution and liquidity assumptions fixed beforehand is necessary before reconsideration.
