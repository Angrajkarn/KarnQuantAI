# v24 · Can a cost-aware portfolio improve on the top-ranked stock?

**Decision: keep this experiment offline.** The highest-ranked name lost money after fees. The constrained portfolio selected no trades. Abstention leaves profitability unknown.

[Fold dates](folds.json) · [Metrics](results.json) · [Quote coverage](flow.json) · [Training](fit.py) · [Portfolio and calibration](evaluate.py)

## What was tested

```mermaid
flowchart TD
    A[Completed NSE session] --> B[v23 equity and derivatives features]
    A --> C[Filtered HMM stress probability]
    B --> D[LambdaRank by session]
    C --> D
    D --> E[Top five stocks]
    E --> F[TFT payoff quantiles]
    F --> G[Conformal interval]
    F --> H[Estimated gross payoff]
    G --> I[Whole-share basket search]
    C --> I
    H --> I
    I --> J[Cash or up to two positions]
    E --> K[Rank-only control]
    J --> L[Next-session paper replay]
    K --> L
```

1. **Validation.** Expand training through each [cutoff](folds.json). Drop one eligible outcome date before calibration and one before testing. Use the 20 intervening dates for calibration. A trade runs from the next open until a barrier touch or that close. For this horizon the last fitting label ends before the next block's first signal. Train, calibrate and evaluate entire cross-sections together. The 77 evaluation dates are disjoint. Later fits may use resolved earlier dates. The underlying history has a long gap between July 2025 and September 2026. These dates have appeared in prior studies. This is retrospective evidence.
2. **Market state.** Fit a two-state Gaussian HMM on NIFTY 50 intraday percentage returns through the training cutoff. Filter sequentially with observations available through the signal close. Reset after the long gap. The posterior probability of the higher-variance state reduces the portfolio risk limit from 1% toward 0.5% of capital. States are model estimates.
3. **Ranking.** Group LightGBM LambdaRank queries by outcome session. Grade the realized v22 barrier return after reference-size costs at −1%, 0%, 0.5% and 1.5% boundaries. Rank all eligible EQ names using 27 v23 inputs and filtered stress. Select five before matching outcomes. Daily rank correlation uses next open-to-close return, a different target from the graded after-cost labels.
4. **Temporal Fusion Transformer.** Train a single-step PyTorch Forecasting TFT per fold on a deterministic sample of 8,192 training rows for three epochs. The encoder sees eight completed stock returns, absolute returns and position. The decoder receives position only. Sort the three gross barrier-return predictions at quantiles 0.1, 0.5 and 0.9. The forecast is separate from the ranking model.
5. **Uncertainty.** Take the largest nonnegative interval miss across the five stocks on each complete calibration date. Expand the endpoints by the order statistic at ceil(0.8 × (n + 1)). The 80% target concerns simultaneous coverage of the daily shortlist. Time dependence and distribution changes can break the exchangeability assumption.
6. **Allocation.** Approximate gross return with weights ¼, ½, ¼ on the quantiles plus half the mean calibration residual for that rank. Clip to the stop and target. This is a payoff heuristic, with no guarantee of an unbiased mean. Enumerate cash, one name or two distinct names in whole shares at ₹2,500, ₹5,000, ₹7,500 and ₹10,000 notional tiers. Maximize estimated rupee surplus after ₹20 per name, 10 bp each way and a 5 bp margin. The sum of stressed losses, using the larger of stop and negative conformal lower bound plus fees, must fit the market-state risk limit. Use at most ₹15,000, without leverage. Reject unresolved or unaffordable baskets at the open. Double realized fees for stress, recomputing cash. Price gaps and execution slippage can exceed simulated risk.

## Results

Across all 77 sessions, 55,375 stock scores produced 385 shortlisted outcomes. Mean daily rank correlation was −0.06275. The TFT median never exceeded zero. Directional accuracy on gross barrier payoffs was 63.12%, identical to always predicting a nonpositive payoff. Balanced accuracy was 50.00%. Individual interval coverage was 92.47%. All five outcomes fell inside their intervals on only 53 of 77 dates (68.83%), below the 80% target.

| Paper rule | Trades | Wins | After-cost win rate | Net P&L | Net per trade | Profit factor | Max drawdown | Doubled fees |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Top rank | 75 | 15 | 20.00% | −₹3,327.77 | −₹44.37 | 0.261 | 22.19% | −₹4,982.60 |
| Optimized | 0 | 0 | Undefined | ₹0 | Undefined | Undefined | 0% | ₹0 |

For the 54-session later block with a fresh ₹15,000, primary-only P&L was −₹92.05 for v22, −₹1,320.49 for v23 and −₹2,413.31 for v24. See [earlier controls](../v23_rank/results.json). Eligibility rules for primary picks differ. The default runner stays on v22. The separate 1 January 2027 next-session paper journal recorded no positions.

## Quote study

[Flow extraction](flow.py) verifies the [three SHA-256 hashes](tick_hashes.txt) from the v5 audit. Use the [8 October sample](https://www.kaggle.com/datasets/vaibhav9401/nifty-raw-ticks-2026-10-08) and corresponding 2026-11-19 and 2026-12-17 archives. Only the dated JSONL member is used. Naive exchange times are assumed UTC. Restrict receipts to 09:15–15:30 IST, latency at most three seconds, five positive sorted levels, uncrossed quotes and increasing receipt times. Compute event-based best-quote order flow imbalance for transitions within three seconds. Also calculate five-level size imbalance, spread and microprice offset. Aggregate by token and minute, available at minute end.

Quote changes include cancellations and replenishment. They cannot identify signed trade executions. The samples lack a verified mapping to the equity universe. The separate private feature tables never enter daily training. Source archives are excluded from the repository.

## Reproduction

Use Python 3.12 and the local requirements file. Restore trusted [v23 inputs](../v23_rank/README.md) and local_panel16.parquet. Use new output paths. Only load checkpoints from trusted sources. The evaluator writes the pending shortlist before evaluating realized performance. The private candidate tables include outcomes for auditing and must never be used directly as predictors.

```sh
python -m v24_alpha.fit verified23 study24
python -m v24_alpha.evaluate study24
python -m v24_alpha.verify study24
python -m unittest v24_alpha.test_alpha v23_rank.test_rank v22_ev.test_ev -v
python -m v24_alpha.flow ticks24
```
