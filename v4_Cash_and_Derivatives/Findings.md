# KarnQuantAI v4 | Research results
22 December 2026 • Historical Indian derivatives study • No live orders

## Decision
Keep the new option ranker for research. Keep v3 as the futures and after-cost reference. No tested change establishes profitable trading. The earlier 80% win-rate target remains unverified.

## What changed
Added 4,173,459 unique cash-market symbol/date observations across 3,703 symbols and 2,344 dates from 3 July 2017 through 21 December 2026. The data file is 58,807,662 bytes compressed. It includes 93 direct NSE reports. Five files whose internal dates differed from their requested dates were excluded. Some instruments and dates overlap earlier intraday research, so these daily observations are not additional independent trials.

The v4 ranker uses a single regularized LightGBM model per group. New inputs include trailing cash returns, volume surprises, realized volatility, intraday range, futures basis, and option strike distance and time value relative to spot. Inputs are computed as of the signal-day close. All 837,775 selected single-stock contract rows matched a same-day cash close. The 16,791 index rows have missing cash features handled by the model. No synthetic index price was used.

## Same historical contracts, same forecast task
The model estimates whether next observed session close exceeds open for the same contract. Unchanged counts as non-up. The four prior test periods were reused for comparison, not fresh prospective verification. There were 444,877 matched test rows. Contract outcomes share dates and exposures. The most recent block used 92 signal dates from August to December 2026.

| Latest test | V3 ROC AUC | V4 ROC AUC | V3 Brier loss | V4 Brier loss |
|---|---:|---:|---:|---:|
| Options, 39,484 observations | 0.55183 | 0.56481 | 0.23628 | 0.23523 |
| Futures, 19,976 observations | 0.50510 | 0.50119 | 0.24962 | 0.24975 |

Higher AUC means better ranking. Lower Brier loss means smaller probability errors. Across all four periods the v4 option ranker had higher AUC. The latest paired day bootstrap interval for the change in option Brier loss was −0.00172 to −0.00038. The futures interval included zero. These are exploratory intervals that resample dates and do not model serial dependence or repeated feature selection.

At the default threshold the latest options model predicted flat or down every time, getting 60.79% accuracy and 50% balanced accuracy. A threshold of 0.3857 based on past test blocks lifted balanced accuracy to 55.31% while lowering ordinary accuracy to 52.08%. This trade-off does not demonstrate a profitable signal.

## Execution and costs
A separate test predicted positive one-lot net returns after an illustrative ₹60 plus 0.5% of turnover on each side. It used 211,334 training and 39,470 scored test contracts. Another 51 were unmatched. This is a simplified cost scenario without executable spread or order-book data. At 0.50, four days had a selected candidate and zero passed the full-premium and cost risk budget of ₹150. At 0.55 and 0.80 no candidate passed the score cutoff. Zero fills leave the win rate undefined. In a controlled follow-up, adding cash features to the older cost model reduced latest AUC from 0.57195 to 0.56655. Do not replace that reference on this evidence.

## Efficiency
With feature matrices already prepared, median batch prediction time across 15 alternating runs fell from 45.85 to 31.49 milliseconds for options and 21.12 to 14.70 milliseconds for futures. These are local CPU timings, not broker latency. Reloaded model outputs matched the archived predictions within 0.000001. Model training and export from the selected panel took 20.27 seconds on a first v4 run and 13.11 seconds with cached features. A separate v3 run with the selected panel already available took 14.21 seconds. The initial v4 build costs more. Cache reuse helps repeated research. Timings vary by load and exclude fetching data.

## Evidence required before promotion
Collect new outcomes after the research cutoff. Log predictions before outcomes, enforce a realistic fill model and assess drawdown and profitability after costs. Do not tune repeatedly to force 80% on these dates. This release changes neither broker permissions nor scheduled tasks.
