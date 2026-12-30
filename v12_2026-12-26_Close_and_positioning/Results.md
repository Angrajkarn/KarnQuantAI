# KarnQuantAI v12 | 26 December 2026
Keep offline. ₹15,000 virtual cash unchanged. No spending or orders. No new independent trades toward 1,000. Zero selections, ₹0 net, 0% drawdown, ₹0 double-cost result. Win rate, expectancy and profit factor undefined. No success or pause.

## 24 December outcomes
Checked v10 SHA-256 and pre-open freeze for both 23 December journals. Close above open is positive. Score threshold 0.5. Balanced accuracy averages class recalls.

|Forecast|Matched|Directional|Balanced|Always non-up directional / balanced|
|---|---:|---:|---:|---:|
|EQ price|705/705|69.08%|50.13%|69.08% / 50%|
|EQ enhanced|705/705|69.08%|50.13%|69.08% / 50%|
|Other series|296/298|64.53%|50%|64.53% / 50%|

One correlated session. BILVYAPAR moved from BE to EQ and EPWINDIA SM lacked an exact match. No substitutions. The delivery file returned 404. Used CM bhavcopy without delivery fields and did not roll the delivery model. 25 December holiday per NSE CMTR71775, followed by weekend.

## New test
Does FII index futures positioning improve next-session Nifty 50 open-to-close direction? Standardized logistic regression C=0.25 using current open-close return and high/low minus one, augmented by long minus short over their sum for FII futures index OI and volume. Fit 43 June–July outcome dates. Single historical August evaluation on 21/21 dates, all 64 adjacent pairs matched. No threshold tuning. Assume prior report available before next open. Historical publication time unverified.

|Model|Directional|Balanced|
|---|---:|---:|
|Always non-up|66.67%|50%|
|Price|42.86%|57.14%|
|Augmented|61.90%|60.71%|

Only seven up days. No evidence of profitability. Frozen forward.csv for next regular NSE cash session after Dec 26, using Dec 24 inputs. Score only against that session. Index direction only, no fills.

## Data
200 unique source hashes and internal dates checked. 65/65 v6 June–August dates plus Dec 24 with all three reports and two Dec 24 bhavcopies. 9,106 index OHLC rows, 2,856 participant rows, 3,464 cash rows in six eligible series and 662 futures plus 20,856 options. 36,944 rows. New compressed data 932,616 bytes. Added to v11 tracked subtotal gives 5,700,606,418 bytes of 10 trillion, excluding research outputs. No full Drive recount.

Excluded 78 product pairs across 52 reports where four participant classes and long/short totals did not reconcile. Dec 24 full FO volumes matched participant totals for all six products. Index call and put OI divided by lot differed from published totals by under one contract each. See crosscheck.csv before filtering. Of 43,279 FO rows, 21,574 passed activity and price checks. Excluded another 56 with nonintegral OI or change in lots. Cause unresolved. No synthetic fixes. Unique expiry/strike/type/side/symbol and instrument IDs checked. Daily only.

To reproduce in scratch, create raw and out directories. Prefix v3 audit, v6 calendar and position_history, v10 next_EQ, next_series and SHA256SUMS filenames with their version. Prefix v5 additional series oi_sessions and vol_sessions with add. Run grab.py, close.py, history.py and study.py with pandas, pyarrow, numpy and sklearn. Preserve original forward.csv since rerunning generates a new timestamp.
