# KarnQuantAI v13 | 27 December 2026
Keep offline. No new qualifying independent trades toward 1,000. Forward cash ₹15,000, no trades, ₹0 net and stressed net, 0% drawdown. Forward win rate, profit factor and expectancy undefined. No orders or expenses. v12 forward.csv remains frozen and pending.

## Calendar correction
NSE FAOP76940 https://archives.nseindia.com/content/circulars/FAOP76940.pdf confirms Sunday 8 November special trading. Insert between Nov 6 and 9 for future studies. Older work spanning that interval may skip a session. The special session supplies Nov 9 inputs and is excluded as a target. Recovered 3,372 cash, 635 futures, 11,050 options. Validated both dates, segment, ID, expiry, side, strike, positive activity, OHLC and whole lots for OI and change. Full-file volume matches six participant totals. Index options OI differs by under half a contract per side after lot conversion. Five participant product groups failed reconciliation across four dates and were discarded. Added 172 participant rows including Oct 30, Nov 16 and 19 gaps. Added 10,484 index OHLC rows Sep 1 to Dec 21. Dec 22 rechecked and excluded from storage. 87 unique report hashes. Total 25,713 rows, 719,596 compressed data bytes. Tracked subtotal 5,701,326,014 bytes toward 10 TB excluding research files.

## Historical test
Nifty 50 close above open on 76/76 regular target dates Sep 1 to Dec 22. Same v12 price and FII futures imbalance inputs and 0.5 threshold. Frozen June–July coefficients and separate refits using 64 June–August pairs. No tuning. Initial 73-date check corrected for missing participant reports and special session before final calculation. Prior-day availability assumed, report publication times unverified. Exploratory historical evaluation, no claim of independent forward performance.

Each rule starts with ₹15,000. Long NIFTYBEES on up signals, whole units up to ₹10,000 at open, exit close. Assumed round trip ₹20 plus 0.1% of each leg, doubled stress. Idealized fills. Skip if cash insufficient. Drawdown at session close. Results.csv inside Research.zip includes all rules and stress counts.

|Rule|Directional|Balanced|Fills|Net wins|Net ₹|DD|Double cost ₹|
|---|---:|---:|---:|---:|---:|---:|---:|
|Always up|52.63%|50%|76|27.63%|-4903|32.69%|-5228|
|Frozen price|53.95%|52.78%|55|23.64%|-3673|24.49%|-5211|
|Frozen FII|46.05%|46.94%|25|24%|-2227|16.11%|-3218|
|Refit price|52.63%|52.92%|34|32.35%|-2048|13.65%|-3397|
|Refit FII|48.68%|49.86%|21|28.57%|-1492|11.21%|-2325|

Refit FII expectancy −₹71.06 and profit factor 0.195. Lower total losses reflect fewer fills. No profitable strategy. Do not pool overlapping trades.
