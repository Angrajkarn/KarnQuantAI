# v28 · Relative value and statistical arbitrage

**Decision: retain the current research defaults.** Neither pair cleared the combined statistical screen on a trigger date. All three unfiltered controls lost money before fees as well as after fees. Short eligibility and simultaneous fills remain unverified. There were zero execution-qualified trades.

[Engineering prompt](PROMPT.md) · [Results](results.json) · [Evidence hashes](manifest.json) · [Signal math](signals.py) · [Valuation library](value.py)

## Evidence

146 NSE EQ sessions from January through July 2025 supplied the four series. The first signal follows 80 prior observations and one completed signal close. The 65 next-session outcomes run from 2 May through 31 July. These dates appeared in previous research and do not count as independent forward validation.

| Hypothetical track | Wins / baskets | Gross | Fees | Net | Net per basket | Profit factor | Max drawdown | Net, 2× fees |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rolling static | 0 / 5 | −₹209.50 | ₹304.78 | −₹514.28 | −₹102.86 | 0 | 3.43% | −₹819.06 |
| Kalman | 1 / 8 | −₹101.10 | ₹504.67 | −₹605.77 | −₹75.72 | 0.033 | 4.17% | −₹1,110.45 |
| Equal notional control | 3 / 17 | −₹76.10 | ₹1,101.08 | −₹1,177.18 | −₹69.25 | 0.059 | 7.85% | −₹2,278.26 |
| Filtered static, filtered Kalman and cash, each | 0 / 0 | ₹0 | ₹0 | ₹0 | undefined | undefined | 0% | ₹0 |

The Kalman control triggered on 24 dates. Sixteen did not permit a whole-share hedge within the budget and tolerance. The static control triggered on 21 dates and could size five. Counts across tracks overlap.

| Pair and method | Directional | Balanced | Intraday sign accuracy | 90% interval coverage | Pair triggers | Passed all filters |
|---|---:|---:|---:|---:|---:|---:|
| HDFCBANK / ICICIBANK static | 52.31% | 52.60% | 61.54% | 92.31% | 7 | 0 |
| HDFCBANK / ICICIBANK Kalman | 56.92% | 56.39% | 53.85% | 92.31% | 7 | 0 |
| TCS / INFY static | 46.15% | 52.64% | 43.08% | 95.38% | 15 | 0 |
| TCS / INFY Kalman | 49.23% | 49.39% | 49.23% | 90.77% | 18 | 0 |

The first two metrics use next close-to-close log spread changes for all 65 dates, holding the signal hedge fixed. The intraday column checks sign against the actual open-to-close window. The model cannot capture overnight movement in these simulated fills. Pair triggers can coincide. Win rates count only realized hypothetical baskets.

## Algorithm

```mermaid
flowchart TD
    A[Checked EQ closes] --> B[Prior 80 sessions]
    B --> C[Rolling log regression]
    B --> D[Kalman hedge]
    B --> E[Cointegration and break tests]
    C --> F[Spread and Bayesian forecast]
    D --> F
    F --> G[Two-sigma signals]
    E --> H[Filtered track]
    G --> H
    G --> I[Unfiltered controls]
    H --> J[Budget and hedge checks]
    I --> J
    J --> K[Next open to close]
    K --> L[Two-leg accounting audit]
```

- Use log prices and regress the first stock on the second. Initialize the Kalman intercept and slope from 30 observations, then filter the remaining 50 with diagonal state variances 0.000001 and 0.0001. Hold the last slope fixed while constructing the training spread and signal. Neither estimator sees the signal observation during fitting.
- Use Engle–Granger with intercept and one residual lag. Apply Holm correction across the two pairs each date. Require adjusted p ≤ 0.05, Johansen trace rank one at 5% with one lagged difference, and no midpoint Chow break at 5%. These diagnostics are exploratory. Overlapping windows, nonstationary levels and repeated days limit statistical interpretation.
- Standardize the spread using the training mean and sample deviation. Fit an AR(1) and require a slope strictly between zero and one with OU-equivalent half-life −log(2)/log(slope) ≤ 20 sessions. Estimate a separate Bayesian AR(1) with conditional zero-mean unit-precision prior scaled by variance and inverse-gamma shape 2, scale 0.1. Report the Student-t predictive change interval. Require the predicted change to oppose the signal deviation. Only the filtered tracks require these vetoes.
- Select the largest absolute eligible z-score ≥ 2 and break ties by the original pair order. Buy the first leg for a negative deviation and reverse for positive. Size positive hedge ratios at the signal close. Maximize gross notional subject to whole shares and a 5% relative tolerance around the target second-leg currency exposure. The equal-notional control uses the static signal and a target ratio of one. This is approximate spread hedging, with no guarantee of market-beta neutrality.
- Start each isolated track at ₹15,000. Cap both legs together at the smaller of current capital and ₹15,000 after a modeled fee reserve. Recheck at the next open, never replace a rejected basket and exit at that close. Use v27's ₹20 round trip per leg plus 10 bp of buys and sells. Rerun at double cost. Borrow fees, margins, slippage, availability and legging risk are unknown. Actual daily closing fees can differ from the opening reserve.

## Fair value

July supplied 23 hash-checked F&O archives. For each stock and date select the nearest strictly unexpired traded front future and nearest common traded call/put strike to its price with matching lot and expiry. The 92 closing observations yielded a median absolute futures carry residual of ₹2.4590 and parity residual of ₹0.4569 per underlying unit. These are descriptive marks using an illustrative 5% continuously compounded rate, zero dividend yield and ACT/365. No synchronized quotes or verified historical rate curves were available. No derivatives positions were simulated.

- Carry compares futures with spot × exp((rate − dividend yield) × time).
- European parity compares call minus put with discounted future minus discounted strike.
- Basket NAV uses complete declared quantities, cash minus liabilities and units outstanding. The input must be an independently verified same-day basket. A missing component in the submitted holdings definition cannot be discovered from quotes alone.
- The quote API checks timestamps, age, symbols, bids, asks and contract terms. It returns conservative low/high residuals and the distance outside zero after a supplied per-unit friction allowance. The default maximum quote age is two seconds. No claim is made about market depth, exact synchronization or creation/redemption access. ETF checks used a synthetic fixture only.

## Offline runbook

From the repository root use Python 3.12, this folder's requirements and the repository's v27 package. Use trusted copies of local_panel16.parquet, verified23/manifest.csv and the July 2025 NSE FO archives under raw23. Inputs are pinned in code. Do not replace missing dates with later observations. Use a new local output path.

```sh
python -m unittest v28_relative.test_relative v27_execution.test_execution -v
python -m v28_relative.snapshot v28_relative/synthetic_basket.json
python -m v28_relative run evidence28 --root /path/to/inputs
python -m v28_relative verify evidence28
```

The snapshot interface accepts a single INR JSON object of type basket, carry or parity. The fields mirror the functions in value.py. Times must include offsets. Keep outputs private. The replay creates signals.csv, marks.csv, ledger.csv, results.json and manifest.json. Compare the manifest to the separately published copy. Local hashes do not authenticate a publisher. Publication uses a sibling writer lock and staged rename. After an interruption verify no process owns the lock before recovery. Never overwrite completed evidence.

**Release gates.** Require passing tests, matching hashes, 260 pair forecasts, 650 ledger rows across ten tracks, capital reconciliation and identical reruns. Before operational use require point-in-time identifiers, corporate-action and calendar checks, independent short and fee evidence, timestamped two-leg fills, live basket and rate inputs, failure drills, monitoring and new forward observations. Roll back by discontinuing this optional module. No order endpoint, automated deployment, default model or scheduled journal change is included.
