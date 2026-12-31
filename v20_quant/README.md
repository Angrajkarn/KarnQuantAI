# v20 · Eight quantitative studies

[Equity results](equity_results.json) · [Option results](options_results.json) · [Frozen paper rule](protocol.json) · [Tests](test_quant.py)

**Research decision, 31 December 2026.** Retain cash as the control. Neither basket covered costs. No pair or hedge qualifies for execution. The historical sample overlaps earlier research and the forward register starts empty.

## 1. Does risk cluster?

[Risk code](risk.py) uses Infosys (INFY) intraday returns in percent. Fit a zero-mean GARCH(1,1) on 2021–24 observations and propagate variance with settled returns. The intercept is 0.3895, shock coefficient 0.0869 and variance coefficient 0.6234. Persistence is 0.7103. Compare 238 daily forecasts from 1 January to 21 December 2026 using the variance loss below. Lower is better.

```math
h_t=\omega+\alpha r_{t-1}^2+\beta h_{t-1},\qquad
QLIKE_t=\log h_t+r_t^2/h_t
```

| Model | Mean loss |
|---|---:|
| EWMA, decay 0.94 | 1.9104 |
| GARCH | 1.9347 |
| 20-session rolling second moment | 1.9686 |
| Two-state Gaussian mixture forecast | 2.0755 |

EWMA had the smallest loss on these dates. Squared intraday return is a noisy variance proxy. This comparison does not establish trading profitability.

## 2. Do market regimes change?

The Gaussian hidden Markov model estimates two states from training returns. For day t it saves the prior state probabilities before updating with that day's likelihood and applying the transition matrix. The original 250-iteration run failed to converge. Raising the ceiling to 2,000 allowed convergence at iteration 293. No holdout labels were used to fit transitions.

The higher-variance state had probability at least 0.5 on all 238 test days. There is no low-state comparison. A separate Kalman filter used the prior INFY beta against NIFTYBEES before each update. The test range was 0.111–0.618. The scalar filter assumes a random walk with process variance 0.001 and observation variance 1 in percentage units. These assumptions are exploratory.

## 3. Does a stock spread revert?

Estimate log-price hedge ratios through 2024. Use Engle–Granger with five lags and Holm correction over the three pairs. A residual ADF check is descriptive. The CUSUM stability check and large-move flag guard against interpreting breaks as mean reversion.

| Pair | Hedge slope | Holm p | AR(1) half-life in sessions | Decision |
|---|---:|---:|---:|---|
| INFY / TCS | 0.868 | 0.882 | 70.6 | Reject |
| SBIN / ICICIBANK | 1.095 | 0.0137 | 19.0 | Reject on instability |
| ONGC / GAIL | 0.816 | 0.882 | 129.5 | Reject, large price change |

All three CUSUM p-values fell below 0.05. A half-life on an unstable residual is unreliable. Prices are unadjusted. The 20% log-move check cannot replace corporate-action history. The two-leg cost function accounts for fees and short borrow using a supplied annual rate. No assumed borrow availability, short sale or spread P&L is credited.

## 4. Is there factor-adjusted performance?

[Equity code](equity.py) regresses daily virtual account returns including idle dates on a constant, NIFTYBEES and BANKBEES minus NIFTYBEES, with five-lag HAC standard errors. These contemporaneous proxies are used only for attribution. The minimum-variance intercept was −12.22 basis points per session with standard error 1.57. The basket lost money even after this limited adjustment. Bank exposure alone does not explain all sector risks.

## 5. Does a minimum-variance basket help?

Every fifth test session, fit Ledoit–Wolf covariance on the previous 120 intraday returns for INFY, SBIN and ONGC, one stock per sector. Solve for nonnegative weights summing to one with each weight capped at 45%. Penalize shifts from the previous target mix, starting at equal weights.

```math
\min_w w^\top\hat\Sigma w+0.10\lVert w-w_{prev}\rVert_2^2
```

The account starts with ₹15,000. Target the smaller of ₹10,000 and 80% of cash. Round down to whole shares at prior closes, cap quantity at 0.01% of 20-session median volume and recheck the budget and per-sector rupee cap at open. Close all legs that day. Charge ₹20 per leg plus 0.1% of each side. The penalty controls target changes, while fees apply to all traded legs. Each simulated basket counts once.

| Rule | Wins / baskets | Win rate | Net ₹ | Expectancy ₹ | Profit factor | Drawdown | Double-cost net ₹ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cash | 0 / 0 | — | 0 | — | — | 0% | 0 |
| Equal | 4 / 48 | 8.33% | −4,096.93 | −85.35 | 0.0319 | 27.31% | −7,519.90 |
| Minimum variance | 3 / 48 | 6.25% | −4,086.26 | −85.13 | 0.0303 | 27.24% | −7,507.51 |

The optimization saved ₹10.67 against equal weighting. No direction classifier drives this comparison, so directional and balanced accuracy do not apply. The example assumes closing liquidity and excludes market impact. These are historical simulations only.

## 6. Can an option survive hedging?

[Options code](options.py) matches NIFTY calls with January 25 and February 23, 2027 futures on 28 and 29 December 2026. Normalize strikes and calls by the corresponding futures close. Fit nine nodes per expiry between 0.96 and 1.04 forward moneyness by projecting interpolated prices onto bounds, slopes in [−1,0], convexity and nondecreasing normalized call values across maturities. Each raw grid failed one constraint. Both projected grids passed all checks. This is a finite-grid diagnostic with zero discounting, not a guarantee between nodes or beyond the grid.

Invert Black-76 with a bracketed solver. The January 25,500 call changed −69.05 points. Initial delta, gamma, theta and vega contributed −63.22, +3.48, −6.05 and −3.35 points, leaving +0.09 residual. A theoretical fractional futures hedge added 63.22 points before a 26.43-point illustrative hedge fee. The option alone cost ₹22,899.50 for 65 units. No position was opened. Historical bid/ask, executable whole-lot hedges, financing, margin, rates and dividend data remain unverified.

## 7. Does uncertainty stay calibrated?

Use the 91st smallest absolute standardized return from 100 previous observations for a nominal 90% rolling conformal band around zero. Scale by the current forecast standard deviation. Actual coverage was 85.71%, with average full width 4.78 percentage points. Eight overlapping 50-session windows fell below 80% coverage. These are drift warnings, not eight independent breaks.

A separate 2025 logistic fit uses the high-state prior and GARCH volatility. All 2026 up probabilities fell in one decile. Average prediction was 46.83% versus 40.34% observed. This is a calibration diagnostic, not a win rate. Serial dependence prevents a distribution-free coverage claim here.

## 8. What would count as a genuine discovery?

[Protocol](protocol.json) and [paper journal](forward.py) freeze one experimental INFY rule from 1 January 2027. Require 16 profitable open-to-close outcomes in 20 settled sessions using prior-close sizing and modeled fees. This historical fraction is not a calibrated probability. Log abstentions as well as candidates. Do not promote this unvalidated rule or combine results across variants.

Only one signal filename is accepted per session in a journal. Use a trusted ordinary NSE session calendar and the 21 immediately preceding INFY rows. The script records the local timestamp and hashes of the rule, input, calendar and code. It rejects late signals, changed protocol files and overwrite attempts. Archive each signal with independent timestamp evidence before the target session. File creation alone cannot prove immutability. No forward records were fabricated during development.

Settlement requires separately verified entry and exit evidence. Missing evidence stays unverified. The stress diagnostic doubles charges on the same fill. The journal never automatically grants independence credit. Review source authenticity, time, liquidity, consecutive cash balances and serial clustering externally. Count at most one independent outcome per decision cluster. Require 1,000 independently validated trades, at least 80% profitable, positive expectancy, profit factor above 1.5, drawdown below 10% and positive stressed net before promotion.

## Reproduction

Run from the repository root with Python 3.12 in a clean environment. INPUTS contains the three [v19 files](../v19_sequence/README.md) plus the original NSE FO bhavcopy ZIPs dated 20261228 and 20261229. All five inputs are checked against stored SHA-256 values. The eight-symbol panel contains 1,478 aligned dates from 2021 through 21 December 2026. Rights to the source data remain with its providers.

```bash
python -m pip install -r v20_quant/requirements.txt
python -m unittest v20_quant.test_quant -v
python -m v20_quant.equity INPUTS
python -m v20_quant.options INPUTS
```

For a future ordinary session, use a private directory JOURNAL with calendar.csv (column d) and bars.csv (d,symbol,o,c). After 16:00 IST on the preceding session and before midnight at the start of the target date run `python -m v20_quant.forward JOURNAL record YYYY-MM-DD`. After 16:00 IST on the target date supply YYYY-MM-DD.evidence.json containing target, symbol, entry, exit, entry_verified, exit_verified and source. Run `python -m v20_quant.forward JOURNAL settle YYYY-MM-DD AVAILABLE_CASH` with independently reconciled cash capped at ₹15,000. Do not commit private files. There is no background scheduler or order endpoint in this module.
