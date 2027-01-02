# v29 · Can a funded hedge survive the open?

**Keep the strategy in research.** Across 65 historical sessions from 2 May through 31 July 2025, the new sizing rule lost ₹103.50 less than the previous rule. It also traded once less. Neither version had a gross profit. These dates were seen in v28. They cannot establish independent improvement.

[Study specification](PROMPT.md) · [Metrics](results.json) · [Input hashes](inputs.json) · [Forward commitment](commitment.sha256)

| Paper rule | Baskets | Net wins | Net | Net at twice fees | Max drawdown |
|---|---:|---:|---:|---:|---:|
| v28 Kalman | 8 | 1 | −₹605.77 | −₹1,110.45 | 4.17% |
| Shock-resistant sizing | 7 | 1 | −₹502.27 | −₹943.54 | 3.48% |
| Sizing plus cost veto | 0 | 0 | ₹0 | ₹0 | 0% |
| Primary with statistical checks | 0 | 0 | ₹0 | ₹0 | 0% |
| Cash | 0 | 0 | ₹0 | ₹0 | 0% |

The seven baskets lost ₹61 before ₹441.27 modeled fees. Net expectancy was −₹71.75 and profit factor 0.039. Win rate is undefined when a rule stays in cash. Close-to-close spread direction and balanced accuracy were 56.92% and 56.39% for HDFCBANK/ICICIBANK and 49.23% and 49.39% for TCS/INFY. These predictions include non-trading days of the strategy.

## Decision sequence

1. Refit the [v28](../v28_relative/) Kalman hedge on 80 earlier closes. Select the largest absolute spread z-score at or above two using the completed signal close. No substitutions. For the primary track require all v28 statistical checks first. These rejected all 24 triggers.
2. For each possible integer first leg find the largest funded second leg with at most 5% deviation from beta-weighted exposure at both adverse corners of independent ±1% shocks. Maximize total gross then minimize mismatch. Both legs plus a fee reserve must fit the lower of current cash and ₹15,000. This eliminated 17 triggers on the sizing-only track.
3. Compare the signed predicted log spread change times first-leg value with ₹40 plus 20 bp of gross and a further 10 bp safety margin. Stress doubles modeled fees and recomputes sizing. All seven feasible setups failed this screen. The forecast includes overnight movement so it can overstate intraday opportunity. The margin is a decision threshold, not an extra realized charge.
4. Recheck actual opening funding and hedge tolerance. Simulate open to close and charge ₹20 per instrument plus 10 bp per side on actual turnover. These are assumptions. Borrow, simultaneous fills and broker tariffs are unverified. No order routing.

## Independent check

The first prospective record uses 84 hash-pinned project NSE EQ reports from 1 September 2026 through 1 January 2027, including the [special session](https://archives.nseindia.com/content/circulars/CMTR76941.pdf). The last 81 observations supply the rolling window. The [2027 calendar](https://archives.nseindia.com/content/circulars/CMTR78111.pdf) supports 4 January as the target. The primary stays in cash. Only the unfiltered control has a paper plan. Do not count abstentions as wins or controls as independent primary trades.

A private, timestamped JSON record is bound to this release by SHA-256. Resolve only with the verified official 4 January full security report after publication. Report authenticity must be checked separately. Use the committed sources with LF line endings. A changed file, session, previous close or premature attempt blocks settlement. This is a single prospective session. No continuous collector is included.

## Liquidity and reproduction

[Three archived v24 samples](../v24_alpha/) supply 134,959 token-minutes representing 7,849,752 accepted messages. Median minute-average spreads were 35.14, 32.77 and 33.65 bp. These describe anonymous instruments. Never assign them to equity pairs without dated token mappings. No new raw ticks were acquired.

Use Python 3.12 and the repository root. Private replay inputs are local_panel16.parquet and ticks24 with the three pinned v24 Parquet extracts. Freeze additionally required the work21 reports in inputs.json. The freeze window closes at 09:00 IST on 4 January. Recreating a timestamp cannot replace the committed record.

~~~sh
python -m pip install -r v28_relative/requirements.txt
python -m unittest v29_paper.test_paper v28_relative.test_relative v27_execution.test_execution
python -m v29_paper run replay29 --root .
python -m v29_paper resolve forward29_20270104.json sec_bhavdata_full_04012027.csv outcome29.json
~~~

Keep all row-level evidence private. Reject incomplete runs. Require 520 distinct ledger entries and matching aggregate results. Disable by omitting this optional command. No default strategy changes. Promotion still requires 1,000 independent out-of-sample trades, at least 80% profitable after costs, positive expectancy, profit factor above 1.5, drawdown below 10% and positive stressed P&L.
