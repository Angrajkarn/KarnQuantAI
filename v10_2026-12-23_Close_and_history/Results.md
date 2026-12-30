# KarnQuantAI v10 | 23 December 2026 close
**No qualifying trades.** Forward cash ₹15,000. Net ₹0, drawdown 0%, double-cost ₹0. Win rate, expectancy and profit factor are undefined. Zero new independent trades toward 1,000. Keep offline. No purchase or real order.

## First outcome check
All signals below were frozen on 22 December before today's opening. No threshold adjustments. Exact symbol and series matches only. A close above open is positive. Balanced accuracy averages the two class recalls. Constant non-up has 50% balanced accuracy.
 
| Forecast | Matched | Directional | Balanced | Always non-up |
|---|---:|---:|---:|---:|
| EQ price | 750 of 751 | 40.67% | 50.22% | 40.40% |
| EQ enhanced | 750 of 751 | 40.53% | 50.06% | 40.40% |
| Additional series | 310 of 314 | 56.77% | 50.00% | 56.77% |

MANAKSIA, ARCOTECH and MONOMARK changed series. IPSL and MAYASHEEL had no matching report rows. Preserve the unmatched records. One day's correlated forecasts do not establish performance. Among matched EQ candidates, enhanced after-cost score AUC was 0.5881 versus 0.5909 for price only. No qualifying fills. Keep all 439 options scores pending for 23 December only. Never substitute another day. The NSE derivatives close, participant open interest and volume URLs returned 404 during this run. No fresh option forecast.

## Next verified cash session
705 EQ scores frozen at 19:18 IST and 298 additional-series scores at 19:19 IST on 23 December. Target next verified regular session open to close, expected 24 December. Only rank 1 with enhanced net score at least 0.80 would qualify. Maximum 0.437006. Additional series are diagnostic only. No selections. Compare next_EQ.csv and next_series.csv by exact date, symbol and series in a new outcome file. Never overwrite original forecasts.

## Historical research
Frozen v9 direction model transferred to 302 newly covered symbol labels. It matched 58,903 of 75,768 candidate observations over 952 dates from January 2023 through 13 November 2026. Directional accuracy 54.26%, balanced 50.31%, always non-up 54.47% and 50% balanced.
A separate 50-tree LightGBM trained on 34,372 complete 2022–2024 cases to rank positive after-cost outcomes. Test 2025 through 13 November 2026, 28,801 complete of 37,169 candidates on 461 days. AUC 0.5836, best score 45.90%. At 80% no selections. The table forces the daily top pick without that threshold as a diagnostic. 
   
| Rule | Trades | Net win rate | Net P&L | Closed drawdown | Profit factor | Mean | Double-cost P&L |
|---|---:|---:|---:|---:|---:|---:|---:|
| Net model | 127 | 29.92% | −₹6,610.50 | 44.42% | 0.356 | −₹52.05 | −₹6,621.47 |
| Turnover | 147 | 17.01% | −₹8,074.59 | 53.94% | 0.135 | −₹54.93 | −₹8,278.97 |

Each scenario starts with ₹15,000. Rank by first 30 minutes, price ₹50–5,000, size up to ₹10,000 at 09:44 close, assume 09:45 open to 10:14 close, ₹20 plus 0.1% per leg. Skip incomplete or unaffordable picks. Doubling costs changed affordable fills to 68 and 96 respectively. Full-day archive validation, future bar availability, corporate actions, survivorship bias, overlapping historical periods and idealized fills limit the study. It is retrospective and cannot count as forward evidence.

## Data lineage and coverage
[Cash](https://archives.nseindia.com/products/content/sec_bhavdata_full_23122026.csv) and [indices](https://archives.nseindia.com/content/indices/ind_close_all_23122026.csv). 3,473 of 3,477 requested stock rows passed dates, unique keys, OHLC and activity checks. 3,278 had validated delivery values. 133 of 164 index rows passed date, name, positive close and range checks. No imputation.
[Historical dataset](https://huggingface.co/datasets/xxparthparekhxx/indian-stock-market-minute-data) shard 1, 100 million rows before exclusions. SHA-256 checked against the pinned manifest. Converted UTC to IST, required unique regular-session timestamps, positive volume, valid OHLC and agreement with stored daily ranges and volume ceilings. Excluded previously covered symbols wholesale to avoid cross-shard duplicates. 50,623,938 rows retained, 302 symbols, 1,202 dates from 3 January 2022 to 13 November 2026. Of 204,783 reference symbol-days within observed ranges, 1,341 lacked accepted bars. Only 34,122 of 203,442 retained symbol-days had all 375 minutes. Do not treat the histories as continuous. Coverage and gaps in Research.zip.
 
Data increment 640,047,495 bytes. Tracked project total 5,014,909,914 bytes, 0.05015% of decimal 10 TB. Excludes derivatives of these records, raw scratch files, research bundles and pending downloads. Queue.csv retains eight unprocessed shards (10,929,383,636 source bytes). For the next shard exclude prior v9 and v10 symbols or deduplicate at exact minute level. Supplement ZIP names repeat across versioned folders. Extract this version separately.
