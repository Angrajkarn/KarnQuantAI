# KarnQuantAI | 22 December 2026 | Delivery and trading activity
**Keep the model offline.** No qualifying trades. The 751 predictions frozen at 22:31 IST target the next verified NSE cash session. The largest estimated probability of a profitable trade after assumed costs was 42.78%. Preserve this forecast, match next-session open and close by symbol with any corporate actions reviewed separately, report missing outcomes and never replace a skipped trade. No forward fills, ₹15,000 virtual cash, ₹0 P&L, 0% drawdown, undefined win rate, profit factor and expectancy. Double-cost P&L ₹0. Zero new independent trades toward 1,000.

## Historical experiment
Four monthly expanding-window tests covered 47,357 of 48,173 eligible symbol-days (98.31%) from 1 September through the 22 December outcome. 1,562 symbols over 62 signal days. Flat belongs to non-up. The training majority baseline scored 56.55% directional and 50.00% balanced. Price and volume scored 56.52% and 50.05%. Adding delivery and activity scored 56.54% and 50.06%. Equal-day directional improvement of 0.016 percentage points had a 95% block interval of −0.052 to +0.090 points. No clear directional gain. After-cost probability error (Brier) improved from 0.22455 to 0.22428. This small improvement did not translate into profits.

| Daily ranking without threshold | Trades | Net win rate | Net P&L | Max closed drawdown | Profit factor | Mean P&L | Double-cost P&L |
|---|---:|---:|---:|---:|---:|---:|---:|
| Turnover | 60 | 38.33% | −₹5,119.92 | 34.13% | 0.320 | −₹85.33 | −₹6,218.52 |
| Price and volume | 61 | 40.98% | −₹4,408.62 | 33.96% | 0.561 | −₹72.27 | −₹5,675.48 |
| Delivery and activity | 59 | 40.68% | −₹3,570.81 | 34.22% | 0.589 | −₹60.52 | −₹5,465.12 |

Double costs reduced affordable fills to 51, 48 and 39 respectively. The separate 80% rule selected zero trades historically. No threshold changes after testing.

## Data increment
339 of 339 reference dates from 1 August 2025 through 22 December 2026. Added five fields to 824,672 matched rows across 3,091 symbols, no duplicate OHLCV. Excluded 3,374 EQ rows. On 11 September 2026 only 50 of 2,637 passed, so consecutive-session requirements also reduced later coverage. 816 test outcomes unmatched overall. Treat sparse periods cautiously. No imputation. Added 14,002,619 compressed data bytes including participant positions, raising the tracked subtotal to 2,412,790,386 bytes (~0.02413% of decimal 10 TB). Research artifacts excluded.
## Verification and scope
The daily equity files cover NSE EQ securities, which can include ETFs. The calendar proxy is the v3 derivatives audit plus the 22 December close. This cannot rule out sessions missing from both sources. The two session manifests give official URLs, hashes and rejected dates. Dates are exchange session labels, not publication timestamps. Cash checks cover embedded dates, SHA-256 uniqueness, existing source hashes where available, unique symbol keys, OHLC, volume, trade counts, delivery percentage and VWAP. Only new delivery and activity attributes are stored for existing prices. Join by symbol and date. Changes in ticker and corporate actions may disrupt histories.

Open interest was collected from 2 November through 22 December. Per product, four participant counts must add to the published total separately for long and short and those totals must agree. Eight of 33 reports passed for every product. We retained 163 of 198 product groups, or 652 participant records. Excluded 35 index-option groups. This is a separate dataset for future research, not an input to the cash test.

## Interpretation
Models train on fully observed prior outcomes, with consecutive ten-session signal histories. September to December forecasts were simulated historically. Missing next-session observations remain unmatched. Availability of a valid delivery report on the outcome date can affect measured coverage. The test dates overlap earlier project research. Several predictions on one day share market risk. Five-session block resampling is exploratory. Neither these predictions nor historical simulations count toward 1,000 independent forward trades.
The alternative portfolios each start from the same ₹15,000 for comparison and cannot be added. One long per day maximum. The cost assumptions in Protocol.md are illustrative. Exact opening and closing fills are optimistic, especially in illiquid markets. No live orders, paid services or broker connections. Preserve the option journal from the other 22 December folder.

## Reproduce
Extract the research ZIP into a fresh directory. Use the pinned Python packages, v4 NSE-cash.parquet renamed v4NSE-cash.parquet and the earlier 22 December eq file renamed preveq_20261222.parquet. Place the saved data and session manifests in out/. Run restore.py then train.py in a separate scratch copy. Never overwrite the original frozen forecast. To re-fetch instead, supply v3audit.csv and v4sources.csv from the prior versions, create raw/, flows/ and out/, run fetch.py, recent.py and flowfetch.py, then build.py and validate_flow.py. Compare hashes before reuse. Re-running predictions changes the timestamp.
