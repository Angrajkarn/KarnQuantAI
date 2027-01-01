# v21 · Point-in-time cross-sectional factor store

One 500-row daily Parquet partition with nested membership flags, rank columns and a common information cutoff. The first observation is 1 January 2027 at 21:38:40 IST. Use only for decisions after the recorded microsecond cutoff. This private research partition has no training labels, orders or execution path.

## Measured coverage

| NIFTY universe | Members | Residual | Delivery z | Turnover z | Futures and PCR change | IV skew | IV term |
|---|---:|---:|---:|---:|---:|---:|---:|
| 50 | 50 | 50 | 50 | 50 | 50 | 50 | 28 |
| 100 | 100 | 100 | 100 | 100 | 96 | 95 | 41 |
| 500 | 500 | 497 | 498 | 499 | 223 | 221 | 52 |

[Coverage counts](coverage.csv) and [Spearman correlations](correlation.csv) use the 1 January snapshot. Pairwise complete observations only, minimum 30. The largest absolute off-diagonal correlation was about 0.294 between skew and term. One date cannot establish independence or predictive value. Use availability masks and compare each addition with a price-only baseline on identical eligible rows.

## Data contract

- [Collector](collect.py) downloads free NSE archived reports into an unused directory. [Builder](store.py) checks the file hashes, dates, ZIP integrity, schema constraints, membership nesting and current cash identities. There are 176 pinned inputs, including three constituent lists, 84 sessions of cash/delivery and index files, two CM and three FO reports. The latest two FO reports drive same-expiry changes. Extra files in the manifest are for audit. The session list includes 8 November 2026 special trading.
- The observation timestamp is the time the full batch was captured locally. It is deliberately later than the exchange close. Constituent lists have no guaranteed historical effective dates. Preserve immutable private inputs and each vintage. Do not use today's list to synthesize prior snapshots. The [session file](sessions.txt) documents this run. For later sessions extend it against the official calendar and use a fresh input directory. Missing files stop the build. Calendar completeness is the caller's responsibility.
- Today's identities use symbol, series and ISIN. Historical delivery reports lack ISIN and are joined by symbol and series. Renames, corporate actions, stale classifications and symbol reuse require separate identity history before historical deployment. Three RR securities and one BE security remain in the universe. Membership does not confer trading eligibility.
- No future information enters the stored rows. For an earlier decision use the latest complete vintage known by that time. Do not forward-fill absent options, failed matches or a prior constituent after removal. Require the expected prior trading date when querying to reject stale vintages.

## Factor definitions

1. **Stock-specific return.** Use simple open-to-close returns in decimal units. Regress each stock on a constant, NIFTY 50 and its leave-one-out industry peer return minus NIFTY 50. Use at least 50 complete dates in the preceding 60 sessions, excluding the current observation. Subtract the fitted return from today's actual return. Industry peer weights are equal, based on the current snapshot's sector classification. Missing peers yield null. This residual estimates unexplained movement without establishing alpha.
2. **Delivery and activity.** Delivery quantity divided by traded volume, z-scored against the preceding 20 complete sessions with sample standard deviation. Turnover uses log(1 + turnover in lakhs) with the same convention. A separate multiple divides turnover by the prior median. Undefined ratios and constant histories stay missing.
3. **Matched derivatives.** Nearest strictly unexpired stock future. Reconcile the same instrument ID, expiry, lot size and exchange OI change. Price and open interest signs classify long buildup, short buildup, short covering and long unwinding. These labels describe price/OI combinations. They cannot identify traders. Basis is future close divided by stock close minus one. Put-call ratio sums OI lots for that expiry across listed strikes. Change compares the same expiry with the preceding session.
4. **Implied volatility.** A zero-discount Black-76 inversion uses the corresponding futures close and calendar days / 365. Near-ATM IV averages the nearest active call and put. Skew is the nearest 95% put IV minus 105% call IV relative to forward, with two percentage points maximum moneyness error per leg. Term is second minus front ATM IV. These are close-based diagnostics with no quote synchronization, spread or arbitrage guarantee.
5. **Market state.** Advance-minus-decline count divided by observed members uses close versus open within each universe. Annualized dispersion of the last 20 intraday returns uses √252. Realized volatility and India VIX close use trailing 61-observation percentile ranks including today. Low VIX is at or below the 25th percentile, high above the 75th. Rank columns use average ties among observed members of each index.
6. **Intraday overlay.** [attach](intraday.py) joins a regular-session decision time to a complete vintage. It uses only one-minute bars with end and receipt times no later than the cutoff. Late revisions use the last version available then. Gaps suppress that symbol's intraday metrics. Supply fixed shares per bucket by ISIN before the session. Split boundary bars proportionally using their signed fraction. Use only the latest completed volume bucket. The imbalance is signed shares divided by bucket shares. A partial tail cannot form an observation. Within-bar order remains approximate.
7. **VWAP and time.** The slope is a least-squares trend of the last five log cumulative VWAP values in basis points per minute. Exact bar VWAP and signed share volume are preferred. If those columns are absent, typical price and candle direction are explicitly flagged proxies. Open and close dummies cover the first and last hour from 09:15–15:30 IST, with a middle-session dummy. No live bars were supplied for this snapshot, so the overlay was tested with fixtures only. Do not run on holidays or special sessions.

## Run and consume

From the repo root with Python 3.12. Keep source files and outputs outside public Git. The fixed constituent URLs return current lists. The original hashes detect changed source data but cannot recover old vintages.

```bash
python -m pip install -r v21_factors/requirements.txt
python -m unittest v21_factors.test_store -v
# Supply an updated trading calendar ending today after the close
python -m v21_factors.collect PRIVATE_INPUTS calendar.txt
python -m v21_factors.store PRIVATE_INPUTS calendar.txt PRIVATE_OUTPUT
```

```python
from pathlib import Path
import pandas as pd
from v21_factors.intraday import latest, attach, from_market

history = pd.concat([pd.read_parquet(p) for p in Path("PRIVATE_STORE").glob("*/factors.parquet")])
cutoff = "2027-01-04 09:45:00+05:30"
panel = latest(history, cutoff, universe=100)
assert panel.session.eq(pd.Timestamp("2027-01-01")).all()
# With actual bar-start indexed market.py inputs and recorded receipt times
# bars = from_market(minutes, symbol, series, isin, received)
# live_panel = attach(history, bars, cutoff, frozen_bucket_sizes, universe=100)
```

The adapter accepts raw market.py minute starts before full-session cleaning. Using a filter that requires all 375 future minutes at a morning decision would leak information. The legacy single-stock scripts are preserved for historical reproducibility. No return predictor was retrained. Future cross-sectional tests must group by date, separate labels from inputs, account for costs and avoid treating correlated stocks as independent trades.
