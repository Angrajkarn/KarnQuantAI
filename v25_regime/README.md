# v25 · Do regime-specific signals improve selection?

**No clear improvement.** The paired change in average daily rank correlation was −0.00074. A 95% five-session block bootstrap interval ran from −0.00529 to +0.00383. Keep the default at v22. No model has qualified for live use.

[Frozen plan](protocol.md) · [Regression and paper rules](core.py) · [Historical results](results.json) · [Forward journal](forward.py)

## Signal quality

The replay matched 55,356 of 55,375 stock-session observations across 77 dates. The liquid NSE EQ universe can include ETFs. It does not reconstruct point-in-time index membership. Signal quality compares the estimated next open-to-close return with the observed return. P&L uses a separately estimated barrier payoff. Those two targets differ.

| Measure | Pooled ridge | Regime ridge |
|---|---:|---:|
| Mean daily Spearman correlation | 0.04860 | 0.04786 |
| Days with positive correlation | 59 | 60 |
| Top minus bottom decile, gross basis points | 19.63 | 22.14 |
| Directional accuracy | 50.48% | 50.94% |
| Balanced accuracy | 50.86% | 49.37% |

Always predicting a nonpositive return was correct 56.42% of the time. The decile spread is descriptive and assumes no trading. No shorts were simulated.

| Signal-day regime | Days | Pooled correlation | Regime correlation |
|---|---:|---:|---:|
| Advancing | 19 | 0.05883 | 0.06586 |
| Mixed | 43 | 0.04413 | 0.04208 |
| Stressed | 15 | 0.04846 | 0.04164 |

The advancing subset looks stronger. Selecting that subset after inspecting the test would need a separate future trial. In the later 54 sessions alone the regime model also trailed the pooled model (0.05609 versus 0.05853).

## Trading replay

| Paper rule | Trades | Wins | Win rate | Net | Profit factor | Max drawdown | Net at 2× costs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pooled top pick | 77 | 20 | 25.97% | −₹3,022.85 | 0.311 | 20.23% | −₹4,907.25 |
| Regime top pick | 77 | 19 | 24.68% | −₹2,908.67 | 0.287 | 19.39% | −₹4,946.46 |
| Regime EV screen | 0 | 0 | Undefined | ₹0 | Undefined | 0% | ₹0 |

The regime control lost ₹580.75 before fees. Modeled costs added ₹2,327.91. Net expectancy was −₹37.77 per trade. The gated strategy and cash baseline had identical returns, leaving trade expectancy undefined. No selected outcome was unresolved. Costs are assumptions. Gaps, liquidity and true fill prices are unverified.

## How it works

```mermaid
flowchart TD
    A[21 completed cash and index sessions] --> B[Eight stock percentiles]
    A --> C[VIX, breadth and NIFTY]
    B --> D[Pooled ridge]
    B --> E[Regime-specific ridge]
    C --> E
    D --> F[Shrink local estimates toward pool]
    E --> F
    F --> G[Direction and rank diagnostics]
    F --> H[Barrier payoff less costs]
    H --> I{Positive rupee surplus?}
    I -->|Yes| J[One paper long]
    I -->|No| K[Cash]
```

Use the v23 same-session ranks of return, delivery z-score, turnover z-score, volatility, sector residual, pressure, close relative to VWAP and trade size. Center each percentile at 0.5 and replace missing ranks by the midpoint. Regress on two outcomes using ridge penalty 2 with an unpenalized intercept. Give every training date equal total weight. Use the pooled estimator alone for any regime with fewer than 12 training dates. Otherwise weight the local model by n/(n+30), where n counts dates in that regime.

Stress takes priority when India VIX ranks at or above its trailing 80th percentile over 20 dates. Otherwise positive NIFTY 50 return and positive advance-minus-decline breadth indicate an advancing session. All other dates are mixed.

Use v22 volatility-scaled exits, adverse touch first, at most one position per track, ₹15,000 initial cash, ₹10,000 sizing cap and estimated risk of 1% of available capital. Size at the signal close and check affordability at the next open. The two control tracks maximize estimated gross payoff. The EV rule maximizes positive expected rupees after ₹20 plus 10 bp on each leg and a 5 bp margin. The sensitivity replay doubles realized fees and updates cash independently. Missing or discontinuous closes never trigger substitution.

The three training cutoffs are 29 May 2025, 1 July 2025 and 28 October 2026. Evaluate July 2025, 15 October through 30 November 2026 and 1 December 2026 through 1 January 2027 respectively. The gap between historical blocks is not filled. Bootstrap daily paired differences within each fold with 5,000 circular resamples. Earlier work already used these dates. This is exploratory evidence.

## Forward validation

The independent series starts with the 1 January 2027 close. The frozen JSON uses 179 resolved training dates. The initial journal was recorded at 22:18 IST with 582 eligible names. The EV rule chose cash. A future session is needed to settle the ungated controls. Each track is a separate hypothetical portfolio. Never count control fills, stress duplicates or abstentions as gated trades.

- Frozen model SHA-256 `5f4e582f19b347c9b0acdd4744551c3eddec06ec04516df391f7438329a7f2de`
- First journal SHA-256 `26c7cbd997a8aca5c2be0cb582742bbc149b7adbc40562d23b242f68d8908a70`

Use the repository environment with NumPy, pandas, SciPy, scikit-learn and PyArrow. Historical reproduction requires the private v16 panel and v23 derived inputs. Use a new output directory. Keep the original prospective model and journals unchanged.

```sh
python -m unittest v25_regime.test_regime v23_rank.test_rank v22_ev.test_ev -v
python -m v25_regime.prepare verified23 study25
python -m v25_regime.study study25
```

For ongoing evaluation, independently verify the next actual NSE EQ session. Supply the 21 consecutive dates ending today, one YYYY-MM-DD per line, with the NSE sec_bhavdata_full and ind_close_all files for each date. Use the frozen weights, never refit. Run after the close on that session date only. The program checks overlap, source revisions, prior timestamp and model identity. It records prior outcomes and new decisions in a new dated JSON file. Do not backdate missing forecasts or treat a skipped session as consecutive.

```sh
python -m v25_regime.forward reports window.txt frozen.json journals --previous journals/paper25_20270101.json
```
