# KarnQuantAI v8 | 23 December 2026
## Decision
Keep offline. The randomly initialized PyTorch transformer did not demonstrate a reliable advantage over a constant forecast. No ChatGPT model parameters, private corpus or generated labels were used. No money spent or orders placed.

## Data added
22,917,488 one-minute OHLC records across 24 Indian market indices including INDIA VIX. Earliest 9 January 2015 and latest 15 May 2026. Index dates and session coverage vary. The 24 files are in six ZIPs containing Parquet tables under panels/. Use index name and IST timestamp together. 389,311,588 new compressed data bytes bring the tracked subtotal to 3,134,222,809 bytes (0.03134% of decimal 10 TB). Daily and minute prices are related observations.
Source https://www.kaggle.com/datasets/debashis74017/nifty-50-minute-data (CC0 label). Archived source SHA-256 in hashes8.txt. The second dataset https://www.kaggle.com/datasets/sumansarkar24/nifty-bank-1-minute-data-from-10-years was used for checks only. All 988,305 matched bank index closes agreed within 0.051 points. Related upstream sources are possible. This check does not independently authenticate every observation.
 
Checks excluded 237,450 source rows overall. Kept only positive, finite, ordered prices with unique minute labels on v6 calendar dates from 09:15 to 15:29 IST, assuming start labels. No interpolation. sources.csv reports dates, member hashes and missing reference sessions within each index's observed range. coverage.csv lists counts by date. For example NIFTY 50 has 2,798 dates including 2,673 full sessions. CPSE and NIFTY 500 each lack 905 reference dates. Some dates were special sessions. The last model day is partial.

## Five-minute experiment
Only NIFTY 50, NIFTY BANK and INDIA VIX were model inputs. Each example contains 60 consecutive minutes summarized as 12 bars. Target is a rise from open to close of the next five-minute NIFTY 50 bar. Sample sizes were 100,109 for training through 2021, 30,925 for validation in 2022–2023 and 36,685 on 583 test days in 2024–2026. The third epoch minimized validation loss. No threshold optimization.
 
| Method | Directional accuracy | Balanced accuracy | AUC | Log loss |
|---|---:|---:|---:|---:|
| Training majority | 50.52% | 50.00% | 0.5000 | 0.693093 |
| Logistic regression | 51.24% | 51.22% | 0.5147 | 0.693121 |
| Transformer | 50.90% | 50.83% | 0.5150 | 0.692889 |

The estimated 95% interval for the transformer's directional accuracy difference from majority was −0.30 to +1.00 percentage points using resampling by day. Observations overlap and dates were used in other experiments. Index direction does not provide fill prices. No trading simulation was inferred from these scores. Zero new forward trades, virtual balance ₹15,000 unchanged. No measured win rate or profit factor.

## Reproduction
Extract all six data ZIPs and Research.zip into a fresh directory. Run transformer8.py for replication only. index.pt holds the CPU checkpoint, column names and training normalization. holdout.csv includes the realized class and three scores. To recreate ingestion, use the source ZIPs as minute50.zip and bindex.zip, v6 calendar under out/, and empty panels/ and v8/ directories. Run import8.py. The project retains no duplicate copy of the validation-only bank data.
