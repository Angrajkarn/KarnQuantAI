# v22 · Expected value and meta-labels

Offline, long or cash, one pick per session. All assumptions below are research choices. The old 80% screen remains in historical benchmarks. The 80% after-cost win rate remains a validation goal only.

```mermaid
flowchart TD
    A[Completed session features] --> B[Direction logistic model]
    B -->|Below 40 percent| C[Cash]
    B -->|Propose long| D[Boosted meta classifier]
    B -->|Same setup| E[Conditional payoff models]
    D --> F[Calibrated probability]
    F --> G[Downside score and share count]
    E --> G
    G --> H{Positive after fees and margin?}
    H -->|No| C
    H -->|Yes| I[Rank by rupee edge]
    I --> J[Next open to first barrier or close]
```

## Reproduce

From the repository root with the project requirements and authorized private input files, run

```sh
python -m unittest v22_ev.test_ev -v
python run.py local_panel16.parquet --snapshot factors.parquet --journal audit.csv --model-out stack.joblib
```

Only the v16 input is required. The [study](study.py) checks its SHA-256 and fixed 2025 calendar split. The v21 snapshot enables a diagnostic on the latest complete NIFTY 500 vintage known by execution time. The optional CSV records proposals and decisions, including rejected rows. Both output paths require new files. The model is a Python joblib artifact. Only load trusted files with matching dependencies. No source downloads or broker operations occur in this runner.

## Labels and model training

- [Minute bars](../market.py) use the same-session EWMA standard deviation of one-minute log close/open returns through the completed five-minute signal, span 30 and minimum five observations. The default entry is one minute after signal completion. The target and stop widths are 1.5σ√H and 1.0σ√H for H = 15 minutes. Both sides are supported. An adverse opening gap fills at the open, a favorable gap at the target. An ambiguous bar takes the stop first. Otherwise exit at the last close. Missing horizon minutes and invalid sigma fail closed. Minute replay sizes from the event stop. Regenerate old scores before replay.
- Daily research uses the same width function with H = 1 session and v21-compatible 20-session open-to-close volatility divided back out of annualized units. A long enters at the next open. The daily high and low determine touches, with the same adverse tie rule. Stops are simulated at their levels. Intraday slippage, halts and liquidity may worsen fills.
- Use all eligible v16 stocks with 21 continuous observations, price ₹50–5,000 and signal-date turnover at least ₹1,000 lakh. Historical membership is not reconstructed. The four shared inputs are open-to-close return, delivery and log-turnover z-scores versus the previous 20 observations, and annualized volatility. Assume reports available before the next open. Historical publication times are unverified.
- Fit the January–March standardized logistic direction model on 26,101 rows. April–May provide 25,287 proposals from that frozen model for the secondary histogram gradient boosting classifier and payoff heads. June provides 14,466 proposals for logistic calibration of the classifier score. July is evaluated once per run. Date splits use the outcome session.
- The meta-label means positive P&L after fees at a reference quantity of floor(₹10,000 / signal close). The classifier sees the four inputs, direction score and barrier widths. The v17 downside concept is retrained in gross return units on unsuccessful setups. Its old rupee predictions would double-count costs. Final sizing changes the break-even point, so the calibrated probability applies to the reference size only.

## Decision rule

Let w and f be the fitted conditional mean gross returns given a net win and failure. Let q be the conditional tenth percentile of gross return on failures. Use signed returns in fractions.

- Ordinary gross EV = p × w + (1 − p) × f.
- Conservative score = p × w + (1 − p) × min(0, f, q). This tail adjustment is a risk preference. It does not estimate the mean.
- Scale the smaller of cash and ₹10,000 by the conservative score less 20 bp, divided by the larger of stop and downside magnitude, clipped to [0,1]. Round down to whole shares and cap estimated risk including costs at 1% of cash. Sizing uses the signal close and at most ₹15,000. Gaps can exceed estimated risk.
- Charge ₹20 per round trip plus 10 bp on each leg. Expected cost as a fraction equals 20 / (shares × spot) + 0.001 × (2 + ordinary gross EV). Require the conservative score to exceed this cost plus 5 bp. Choose the largest positive rupee surplus, tie-break by symbol. Check affordability at entry. No substitution if unmatched or unaffordable.

## Evidence from July 2025

[Results](results.json) cover 23 dates. Of 15,410 candidates, 15,406 matched next-session records with previous close within ₹0.011. Direction accuracy at 0.5 was 58.86%, balanced accuracy 50.00%, always non-up 58.89%. Proposal recall was 98.45% with 15,188 matched proposals. Meta Brier loss was 0.21122 versus 0.21286 for constant June prevalence. Only 3.89% of failures fell below the predicted tenth percentile, indicating poor tail calibration.

| Rule | Trades | Net wins | Net | Expectancy | Profit factor | Drawdown | Net at twice costs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primary alone | 22 | 3 (13.64%) | −₹1,475.31 | −₹67.06 | 0.120 | 10.25% | −₹2,128.69 |
| Downside gate | 0 | undefined | ₹0 | undefined | undefined | 0% | ₹0 |

In the JSON each simulation lists standard then doubled realized fees, rerunning cash balances. Before matching, 15,160 proposals did not cover variable costs, 22 sized below one share and 10 failed fees or margin. The gate's abstention gives no evidence of profitable execution. July dates appeared in prior research and cannot count toward independent validation.

The 1 January 2027 diagnostic produced 435 proposals among 439 eligible names and zero passes. This snapshot lacks the historical turnover-level filter. It cannot validate live performance. Preserve existing prospective journals. Freeze the rule and collect later timestamped vintages with matched liquidity criteria before forward evaluation.
