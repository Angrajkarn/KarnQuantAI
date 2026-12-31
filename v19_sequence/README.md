# v19 · Sequence forecasting and statistical inference

**Question.** Does modeling the last 32 daily intraday returns reduce the next day's absolute forecast error versus a regularized linear model? A second test asks whether a fixed long-only rule covers costs. All dates are historical. These results do not increase the prospective evidence count.

## Reproduce on CPU

Use an isolated Python 3.12 environment at the repository root. The three authorized input files in INPUTS are v4NSE-cash.parquet, v6addE.parquet and the [v6 calendar](../v6_2006-12-23_to_2026-12-22/calendar.csv) named calendar.csv. The [loader](data.py) verifies SHA-256 against the research copies. Download only the configuration and safetensors weights for [Chronos-T5 Tiny](https://huggingface.co/amazon/chronos-t5-tiny/tree/66d386d445a0bec4ac959388767900d8157f72f7). The model loader rechecks both hashes, uses local files only and requires no remote Python code.

```bash
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r v19_sequence/requirements.txt
python -c "from huggingface_hub import snapshot_download; snapshot_download('amazon/chronos-t5-tiny',revision='66d386d445a0bec4ac959388767900d8157f72f7',allow_patterns=['config.json','model.safetensors'],local_dir='CKPT')"
python -m unittest v19_sequence.test_math -v
python -m v19_sequence.train INPUTS CKPT initial.csv
python -m v19_sequence.full INPUTS initial.csv forecasts.csv
python -m v19_sequence.evaluate forecasts.csv
```

Use unused output filenames outside the public repository. The intermediate CSV files contain market prices. Keep them private. Training runs in memory. The results file contains aggregate metrics. Numeric results can vary by runtime. The pinned dependencies describe the research environment, not a guaranteed cross-platform lockfile.

## Experiment design

- 2,346 calendar sessions from 3 July 2017 through 21 December 2026. Add the 1 February 2025 session from v6. RELIANCE is missing on 13 July 2020. Drop all 33 windows that touch this gap. No forward filling. One selected surviving instrument cannot establish market-wide performance.
- [Training](train.py) uses 1,545 examples through 2023. Each example ends before the target session. The input is the last 32 values of 100 × log(close/open). This avoids calculating a spurious overnight return across a split. It cannot correct a bad intraday print.
- [Calibration](evaluate.py) uses 498 sessions in 2024–25. Standardize each model's scalar score on calibration dates and fit a logistic regression against positive after-cost P&L. Score 238 sessions in 2026 with these transformations fixed. These project dates were previously available, and Chronos pretraining overlap is unverified. No claim of fresh independent data.
- Chronos uses the published tokenizer and the exact first-step probability-weighted mean over token IDs 2–4095 after decoding, without sampling or top-k truncation. The [PatchTST](https://arxiv.org/abs/2211.14730) predictor learns from seven overlapping eight-day patches at stride four. Its one 16-dimensional encoder layer uses two heads and a squared-error loss.
- The [compact fusion model](models.py) uses gated selection of return, magnitude and sign, an LSTM and final-query attention. Its median plus positive offsets enforce non-crossing quantiles. The [full TFT implementation](full.py) uses PyTorch Forecasting's [Temporal Fusion Transformer](https://arxiv.org/abs/1912.09363) with return, absolute return and relative position in the encoder. Only relative position is known to the decoder. This is a one-step, single-series configuration with no static metadata. Both fusion models estimate 10th, 50th and 90th percentiles. Full TFT was added after the initial comparison and is exploratory.
- All locally trained neural networks use five epochs, batch size 64, AdamW at 0.002 and seed 19. The ridge penalty is 100. Chronos stays frozen. One seed and one horizon limit generalization.

## Quantitative methods implemented

### Estimation and calibration

Ridge minimizes squared error plus a penalty on coefficient magnitude. For centered inputs and target the solution is

```math
\hat\beta=(X^\top X+100I)^{-1}X^\top y.
```

This baseline tests whether nonlinear context helps beyond a weighted sum of returns. A positive forecast predicts an up day. Balanced accuracy averages up and non-up recall, reducing the effect of unequal class frequencies. We compare absolute errors in percentage points. A mean forecast and a median forecast target different loss functions, so MAE alone cannot rank every property of their distributions.

For predicted quantile q at probability τ and error e = y − q, the pinball loss is

```math
L_\tau(e)=\max(\tau e,(\tau-1)e).
```

Count the fraction of realized returns between q10 and q90. About 80% is nominal interval coverage. It says nothing about a trade winning. Check crossings and coverage by time period before relying on tail estimates.

For standardized score s, calibration estimates p = sigmoid(a + bs). The Brier score averages squared errors between p and the binary profitable outcome. Compare with the constant calibration-period win fraction. Calibration cannot create an edge if the forecast carries no information.

### Financial decision and risk

A diagnostic trade requires a forecast above 0.40 log percentage points, a rough cost proxy for ₹10,000 exposure. The stricter screen also requires calibrated probability of at least 80%. This is a separate rule from v17's rupee-tail screen. The threshold is approximate because whole shares and opening gaps change the notional. An abstention gives zero P&L and an undefined win rate if there are no trades.

```math
q_t=\left\lfloor\frac{10000}{C_{t-1}}\right\rfloor,\qquad
G_t=q_t(C_t-O_t)-m[20+0.001q_t(O_t+C_t)].
```

Each simulation starts at ₹15,000. At entry reserve fees using the open for both legs. Skip unaffordable entries. Compute the final charge with closing prices. Doubling m from 1 to 2 changes the evolving cash constraint and can reduce the number of fills. Perfect open and close fills are assumptions. No spread data, market impact or execution queue is available.

- Expectancy is average net rupees per trade. Profit factor divides positive net gains by absolute net losses. A high win rate can coexist with a negative expectation when losses are large.
- Maximum drawdown is the largest decline relative to a running equity peak, including starting capital. This close-based estimate misses intraday excursions.
- Historical 95% expected shortfall here is the negative mean of the worst ceiling(5% × sessions) daily account returns, including idle days. Sparse trading can make an account tail look small even when individual positions are risky.

### Dependence and multiple comparisons

For each model form paired daily absolute-error differences versus ridge. A negative mean favors the challenger. [Newey–West](https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_hac.html) inference uses five lags, Bartlett weights and a normal approximation. For centered differences z and autocovariance γ computed with divisor n,

```math
\widehat{SE}(\bar d)=\sqrt{\frac{\hat\gamma_0+2\sum_{j=1}^{5}(1-j/6)\hat\gamma_j}{n}},\qquad
\hat\gamma_j=\frac1n\sum_{t=j+1}^{n}z_t z_{t-j}.
```

Apply Holm's step-down adjustment across four two-sided tests. Sort p-values, multiply each by the remaining family size, take the cumulative maximum, cap at one and restore original order. This accounts only for the four reported comparisons. It cannot undo previous iterations or guarantee stationarity.

[Statistics code](stats.py) also draws 2,000 circular bootstrap series from five-session blocks and reports 2.5th and 97.5th percentiles of mean daily rupees. This resamples realized P&L rather than retraining or replaying cash constraints. Treat intervals based on a handful of trades as unstable. Overlapping 32-session inputs may induce dependence beyond five days.

## Further quantitative research

All eight topics now have [v20 implementations and findings](../v20_quant/README.md). The table below retains the original research questions. [Risk and pairs](../v20_quant/risk.py), [attribution and allocation](../v20_quant/equity.py), [options](../v20_quant/options.py) and the [forward journal](../v20_quant/forward.py) are separate experiments. Forward validation, independent fills and the missing market inputs remain outstanding.

| Question | Candidate method | Test before use |
|---|---|---|
| Does risk cluster? | Compare exponentially weighted variance and GARCH(1,1) with a rolling variance baseline. In GARCH, variance depends on yesterday's squared surprise and previous variance. | Require positive parameters, check persistence and evaluate next-session variance with QLIKE loss. |
| Is there a change in market regime? | Hidden Markov filtering or a Kalman state-space model for time-varying exposure | Use filtered probabilities available at the decision date. Full-sample smoothing leaks later observations. |
| Is a spread mean reverting? | Estimate hedge ratios in training. Test residual stationarity, cointegration, structural breaks and half-life. | Correct for searching many pairs and model borrow costs, corporate actions and both legs' execution. |
| Are returns compensation for market exposure? | Regress net returns on contemporaneous market and sector factors for attribution. | Use robust uncertainty on alpha. Same-day factors are unavailable for advance forecasts. |
| Can a basket limit concentration? | Shrink the covariance matrix toward a stable target, then minimize portfolio variance plus turnover penalties. | Apply integer shares, budget, sector caps and liquidity limits. Compare against equal weight and cash. |
| Does an options model survive hedging? | Fit an arbitrage-checked implied volatility surface. Attribute P&L to delta, gamma, theta, vega and hedge costs. | Require historical bid/ask, rates, dividends, expiries, lot sizes and corporate-action adjustments. No derivative inference from RELIANCE equity bars. |
| Will uncertainty hold under drift? | Rolling conformal residual quantiles and calibration curves by volatility regime | Use only settled outcomes. Track interval width, conditional coverage and breakpoints. Do not assume exchangeability. |
| Is there a genuine discovery? | Pre-register one rule, preserve all failed variants and evaluate the frozen rule on subsequent observations. | Cluster correlated signals, audit time stamps and reconcile virtual fills before crediting any result. |
