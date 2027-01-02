<p align="center">
  <img src="assets/karnquantai.svg" width="112" height="112" alt="KarnQuantAI logo">
</p>

<h1 align="center">KarnQuantAI</h1>

Indian equity and derivatives research by Karn Kumar · **₹15,000 virtual capital only** · 2 January 2027

**The default daily runner now uses [v22 meta-labeling and expected value](v22_ev/).** A direction model proposes longs. A second model estimates the chance of covering costs. Conditional payoff and downside estimates determine position size and whether to stay in cash. The 80% goal applies to realized paper results only.

In [July 2025 research](v22_ev/results.json), the primary model lost ₹1,475.31 on 22 trades. The downside gate took zero trades, leaving its win rate unknown. No model is approved for live execution.

[v21 factor store](v21_factors/) · [v20 quantitative research](#quantitative-research) · [v19 benchmark](#sequence-model-benchmark) · [v18 ranking](#stock-ranking-with-open-source-models) · [System map](#system-map) · [Transformer internals](#inside-the-transformer) · [Transfer learning](#transfer-learning) · [Daily model](#daily-profit-and-downside) · [Ollama](#ask-about-results) · [Research priorities](#research-priorities) · [Files](#repository-structure)

## Execution-aware sizing and forward check

[v29 study and runbook](v29_paper/) · [Results](v29_paper/results.json) · [4 January commitment](v29_paper/commitment.sha256)

Allowing for independent opening shocks reduced the historical loss from ₹605.77 to ₹502.27. The cost screen accepted zero baskets. The first prospective primary decision was cash. The independent outcome remains pending.

## Relative value and statistical arbitrage

[v28 engineering prompt](v28_relative/PROMPT.md) · [Method and runbook](v28_relative/) · [Historical results](v28_relative/results.json)

Over 65 test sessions neither pair cleared all statistical filters. The unfiltered Kalman control lost ₹605.77 across eight hypothetical baskets. The valuation module checked 92 matched futures and options observations. Closing marks alone cannot establish executable arbitrage.

## Paper execution audit

[v27 engineering prompt](v27_execution/PROMPT.md) · [Design and runbook](v27_execution/) · [Results](v27_execution/results.json)

All 1,232 saved v26 control decisions reconciled. The ensemble's only gated historical trade earned ₹124.33 under the reference fill assumption, ₹7.91 with a stricter target rule and lost ₹37.73 under combined stress. The stricter risk rule rejected it. The separate depth simulator has only been tested on synthetic books.

## Optional open-source ensemble

[v26 architecture and commands](v26_ensemble/) · [Results](v26_ensemble/results.json)

Run the Chronos-Bolt Tiny, CatBoost and regime ridge blend with `python run.py --ensemble`. The cost screen accepted only one of 77 historical sessions. That simulated trade earned ₹124.33, while the unscreened blend lost ₹2,521.25. V22 remains the default.

## Frozen regime comparison and forward paper journal

[v25 model, results and diagram](v25_regime/) · [Protocol](v25_regime/protocol.md) · [Forward evaluation](v25_regime/forward.py)

The regime model did not reliably improve daily ranking over a single pooled model. Its ungated picks lost ₹2,908.67 across 77 historical sessions. Its EV screen stayed in cash. The frozen next-session series began on 1 January 2027 and is tracked separately.

## Purged walk-forward portfolio study

[v24 design and diagram](v24_alpha/) · [Results](v24_alpha/results.json) · [Depth coverage](v24_alpha/flow.json)

Three expanding folds combine LightGBM LambdaRank, a Temporal Fusion Transformer, filtered HMM market states, conformal intervals and cost-aware whole-share allocation. The top-ranked control lost ₹3,327.77 across 75 trades. The optimizer stayed in cash. Simultaneous interval coverage was 68.83% against an 80% target. Unmapped depth tokens remain separate. V22 stays the default.

## Cross-sectional ranking experiment

[v23 research and diagram](v23_rank/) · [Frozen comparison](v23_rank/protocol.md) · [Results](v23_rank/results.json)

Across 54 later historical sessions, v23 improved average daily rank correlation from 0.0220 to 0.0837 and balanced accuracy from 50.00% to 53.34%. Its primary-only picks lost ₹1,320.49 versus ₹92.05 for v22. The EV gate selected no trades for either model. The default remains v22 pending independent evidence.

## System map

The version folders are **separate experiments**. Follow one branch at a time. There is no hidden ensemble combining the index, options, daily and language models.

```mermaid
flowchart TD
    A[Historical Indian market reports] --> B[Validate data and align sessions]
    B --> C[Minute bars]
    B --> D[Daily equities and delivery]
    C --> E[v1 RELIANCE trees and logistic regression]
    E --> F[Historical replay API and dashboard]
    C --> G[v2 equity and option patches]
    C --> H[v8 aligned indices]
    G --> I[Direction benchmarks]
    H --> I
    D --> V[v19 RELIANCE sequence forecasts]
    V --> K
    D --> J[v16 through v18 historical studies]
    J --> K[Saved metrics]
    K --> L[Python report]
    M[Optional local Ollama topic selector] --> L
    N[Separate v14 breadth forecasts] --> O[v15 forward reconciliation]
```

- **v1** standardizes features for logistic regression, fits random forest and compares a simple probability average of XGBoost, LightGBM and CatBoost. Trees learn nonlinear splits. Boosting builds successive trees to reduce earlier errors. The [API](backend/api.py) serves saved RELIANCE results via summary, journal and replay routes. Replay time is historical.
- **v2 and v8** learn ordered patterns directly from numeric sequences. Both predict a binary direction. A higher close can still lose money after costs.
- **v16 and v17** study equity delivery and trading activity. v17 separately estimates direction, profitable-trade probability, expected rupees and downside. It does not consume Transformer scores.
- **Forward evidence** requires a timestamped decision recorded before the outcome, followed by independent checks of price and liquidity. Historical scores never enter that ledger.

## Cross-sectional factor store

[v21 methods and usage](v21_factors/) · [Coverage](v21_factors/coverage.csv) · [Measured correlations](v21_factors/correlation.csv)

The first shared snapshot matched 500 current constituents, including all NIFTY 50 and 100 members. It contains 497 stock residuals, 498 delivery z-scores, 223 futures and PCR changes, 221 skew estimates and 52 IV term spreads. The intraday overlay has fixture tests only. Historical membership remains unavailable. This is a feature dataset with no new strategy performance claim.

```mermaid
flowchart LR
    A[Observed constituents and sectors] --> D[Versioned end-of-day panel]
    B[Cash, delivery, NIFTY and VIX] --> D
    C[Matched futures and options] --> D
    D --> E[Select vintage available by decision]
    F[Completed bars and volume buckets] --> G[Intraday overlay]
    E --> G
    G --> H[One row per security and cutoff]
```

## Quantitative research

[Eight studies and methods](v20_quant/README.md) · [Equity results](v20_quant/equity_results.json) · [Options results](v20_quant/options_results.json) · [Prospective rule](v20_quant/protocol.json)

**Cash outperformed both historical portfolios.** Minimum variance lost ₹4,086.26 across 48 simulated baskets. Its after-cost win rate was 6.25%, drawdown 27.24% and double-cost net −₹7,507.51. The target remains unmet. No forward fills were credited.

```mermaid
flowchart TD
    A[Verified daily bars] --> B[GARCH, EWMA and filtered regimes]
    B --> C[Conformal bands and calibration]
    A --> D[Pairs and stability checks]
    A --> E[Shrinkage and portfolio constraints]
    E --> F[Fee stress and factor attribution]
    G[NIFTY calls and futures] --> H[Volatility surface and Greek attribution]
    I[Frozen INFY rule] --> J[Timestamped paper journal]
    J --> K[Independent review required]
```

EWMA had the lowest variance loss. The regime model classified every test session as high volatility. No pair passed all stability checks. The example NIFTY call exceeded the virtual budget. The INFY journal is a separate proposed experiment for 2027.

## Sequence model benchmark

[Quantitative methods and reproduction](v19_sequence/README.md) · [Model code](v19_sequence/models.py) · [Full TFT](v19_sequence/full.py) · [Results](v19_sequence/results.json)

**v19 asks whether recent intraday returns predict the next session's open-to-close change in RELIANCE.** Only completed daily data enters the input. This is a single-stock historical study. Its dates overlap earlier project research. No live orders or independent paper fills.

```mermaid
flowchart TD
    A[Verify files and calendar] --> B[32 past open-to-close log returns]
    B --> C[Ridge linear baseline]
    B --> D[Frozen Chronos T5 Tiny]
    B --> E[PatchTST trained locally]
    B --> F[Compact fusion and full TFT]
    C --> G[One forecast per session]
    D --> G
    E --> G
    F --> G
    F --> H[Quantile coverage and losses]
    G --> I[Paired errors and Holm adjustment]
    G --> J[Calibrate profit scores on 2024 and 2025]
    J --> K[2026 virtual simulation and fee stress]
    K --> L[Drawdown, expected shortfall and block bootstrap]
```

1,545 training examples through 2023 · 498 calibration dates · 238 evaluation dates from 1 January to 21 December 2026. Chronos uses a hash-verified pretrained checkpoint without fine-tuning. PatchTST learns overlapping eight-session patterns. The two fusion models forecast quantiles. Full TFT uses PyTorch Forecasting with a one-session decoder.

| Forecast | Directional | Balanced | Mean absolute error in percentage points ↓ | Profit Brier ↓ | Holm-adjusted p vs ridge |
|---|---:|---:|---:|---:|---:|
| Constant non-up | 52.52% | 50.00% | — | — | — |
| Ridge | 55.04% | 54.01% | 1.0031 | 0.22128 | — |
| Chronos-T5 Tiny | 46.64% | 46.23% | 1.0520 | 0.22421 | 0.0445 |
| PatchTST | 46.22% | 45.78% | 1.0374 | 0.22407 | 0.0833 |
| Compact fusion | 52.94% | 50.44% | 1.0069 | 0.22299 | 1.0000 |
| Full TFT | 52.52% | 50.00% | 1.0096 | 0.22287 | 1.0000 |

**Ridge had the smallest error.** The paired absolute-error comparison with Chronos favored ridge by 0.0489 percentage points. Treat inference as exploratory given previous research on these dates. The constant profit-rate Brier score was 0.22350. The nominal 80% intervals covered 83.19% of outcomes for compact fusion and 84.87% for TFT. Coverage measures where the return landed, not whether it made money.

### Historical virtual outcomes

The diagnostic rule enters only above a forecast of 0.40 log percentage points. Each rule starts with ₹15,000. Fees are estimated, and actual fill quality is unknown.

| Rule | Wins / trades | Win rate | Net ₹ | ₹ per trade | Profit factor | Drawdown | Double-cost net ₹ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Long whenever affordable | 43 / 125 | 34.40% | −6,321.30 | −50.57 | 0.356 | 42.17% | −6,310.70 |
| Chronos | 4 / 9 | 44.44% | −111.69 | −12.41 | 0.807 | 3.38% | −460.18 |
| PatchTST | 0 / 5 | 0% | −890.03 | −178.01 | 0 | 5.93% | −1,084.97 |
| Ridge, compact fusion and TFT, each | 0 / 0 | — | 0 | — | — | 0% | 0 |

Higher costs reduced affordable always-long trades from 125 to 75, changing the dates traded. The stricter 80% probability screen produced zero trades across all five predictors. The highest calibrated estimate was 40.26%. Keep the models offline. The next useful test is a frozen rule on genuinely later dates, with independent price and liquidity checks.

## Stock ranking with open-source models

[v18 source](v18_rank/run.py) · [Results](v18_rank/results.json) · [Tests](v18_rank/test_rank.py)

**Research question.** Does comparing stocks against their peers improve the top daily pick after costs? v18 uses two open-source implementations trained locally on the existing NSE equity panel. It requires no language model, API key, GPU or order connection.

```mermaid
flowchart TD
    A[Prior session and five earlier sessions] --> B[10 raw features and 10 daily percentile ranks]
    B --> C[LightGBM LambdaRank]
    B --> D[Extra Trees classifiers]
    B --> E[Mean and downside regressors]
    C --> F[Relative score]
    D --> G[Calibrated profit probability]
    D --> H[Separate direction benchmark]
    G --> I[Eligibility screen]
    E --> I
    I --> J[Rank eligible candidates or abstain]
    F --> J
    J --> K[Historical virtual settlement]
```

- **[LightGBM LambdaRank](https://lightgbm.readthedocs.io/en/v4.6.0/pythonapi/lightgbm.LGBMRanker.html)** groups training rows by target session and assigns relevance 0–4 by realized after-cost P&L quintile within that session. Boosted trees learn to order stocks with emphasis near the top. Even on a day when every stock loses, one may rank first. A rank score has no probability interpretation.
- **[Extra Trees](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.ExtraTreesClassifier.html)** averages 96 randomized trees per classifier. One predicts direction. The second estimates the chance of positive net P&L, calibrated on the preceding month. Two separate histogram boosting regressors estimate expected net and its 10th percentile.
- **Walk-forward evaluation** trains through March, calibrates in April and scores May 2025. Repeat with expanding training windows for June and July. Earlier studies already examined these months. Daily relative features use only the eligible universe before the target session. The simulation assumes timely delivery reports and does not establish executable fills.
- **Selection** uses the v17 sizing and fee rules below. Each comparison starts with ₹15,000 and carries cash across all three months. Forced picks stress-test the ordering. The screened rule ranks only candidates with probability ≥80%, mean net above zero and downside estimate ≥−₹150. No fallback if the winner cannot be matched or afforded.

### Historical comparison

44,263 matched of 44,297 eligible rows over 65 days. Extra Trees directional accuracy was 54.02%, balanced accuracy 49.82%. Constant non-up achieved 54.63% and 50.00%. Profit Brier score was 0.22862 versus 0.23120 for training prevalence (lower is better). Mean daily Spearman correlation between LambdaRank scores and realized net was -0.0130 across 65 days.

| Month | Training | Calibration | Candidates | Peak calibrated probability |
|---|---:|---:|---:|---:|
| May | 35,956 | 12,146 | 13,824 | 53.54% |
| June | 48,102 | 13,819 | 14,796 | 52.99% |
| July | 61,921 | 14,771 | 15,677 | 53.61% |

| Selection | Wins / trades | Net win rate | Net ₹ | ₹ per trade | Profit factor | Close drawdown | Double-cost net ₹ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Turnover | 20 / 65 | 30.77% | -4,977.94 | -76.58 | 0.440 | 33.27% | -6,306.83 |
| Extra Trees probability | 27 / 64 | 42.19% | 687.34 | 10.74 | 1.086 | 13.91% | -1,846.97 |
| Expected net | 28 / 65 | 43.08% | -4,079.50 | -62.76 | 0.588 | 30.36% | -6,309.44 |
| LambdaRank | 23 / 65 | 35.38% | -2,478.71 | -38.13 | 0.738 | 30.43% | -5,328.76 |
| Screened LambdaRank | 0 / 0 | — | 0.00 | — | — | 0.00% | 0.00 |

Extra Trees was the only forced rule with a positive net at standard costs. Its profit factor of 1.086 falls below 1.5, drawdown exceeds 10% and doubling costs wipes out the gain. The highest estimated probability was 53.61%. The screen made zero trades.

The simulations share dates and cannot be added together as independent evidence. A dash means the metric is undefined. No model was promoted. Check the two cost scenarios in the JSON under keys `1` and `2`.

From the repository root, use the same verified private panel as v17. Training runs in memory and prints JSON. The report contains aggregate scores only.

```bash
python -m pip install -r v18_rank/requirements.txt
python -m unittest discover -s v18_rank -v
python -m v18_rank.run /path/to/local_panel16.parquet
```

## Inside the Transformer

A token here represents a block of market observations. A Transformer learns which other blocks help interpret each one. In a language generator, the tokens usually represent pieces of text and a decoder repeatedly predicts the next token. These two [Transformer](https://arxiv.org/abs/1706.03762) **encoders** examine a completed hour and output one number. Neither uses pretrained ChatGPT or Ollama weights.

```mermaid
flowchart TD
    A[v2 single instrument • 60 minutes × 5 features] --> B[Group five minutes • 12 patches × 25]
    B --> C[Linear 25 to 32]
    D[v8 three indices • 12 bars × 9 features] --> E[Linear 9 to 32]
    C --> F[Add learned position vectors • 12 × 32]
    E --> F
    F --> G[Four attention heads • 8 dimensions each]
    G --> H[Combine heads / dropout / residual / layer norm]
    H --> I[Feed-forward 32 to 64 to 32]
    I --> J[Dropout / residual / layer norm]
    J --> K[Second independent encoder layer with same structure]
    K --> L[v2 mean over 12 positions]
    K --> M[v8 last position only]
    L --> N[Linear 32 to 1 and sigmoid]
    M --> N
    N --> O[Estimated probability of upward direction]
```

Shared boxes describe the same design pattern. Each experiment trains its own weights. Shapes omit the batch dimension.

### From raw data to tokens

| Step | [v2 patch encoder](v2_MultiMarket/learn.py) | [v8 index encoder](v8_Index_minutes_transformer_2026-12-23/transformer8.py) |
|---|---|---|
| Observation | [Sampler](v2_MultiMarket/sample.py) requires 76 distinct valid offsets in a slot. Only offsets 0–59 feed the model. | Keep five-minute buckets with five rows. Inner join NIFTY 50, NIFTY BANK and INDIA VIX. Require 12 consecutive buckets. |
| Channels | Log close/previous, high/low, close/open, open/previous and window-centered log(1 + volume). First previous price is the opening price. | For each index use log(close/open), log(high/low) and (close − low)/(high − low + 0.00001). |
| Target | Is the close at offset 75 above the open at 61? Offset 60 creates a gap. For options, preserve underlying, expiry, strike and CE/PE. | Is the next NIFTY 50 five-minute close above that bar's open? |
| Dates | Split unique dates approximately 70/15/15. | Train through 2021, validate 2022–23, evaluate 2024 through 15 May 2026. |
| Training | GELU, AdamW learning rate 0.001, mean pooling | ReLU, AdamW learning rate 0.0007, last token |
| Comparators | Constant rate, LightGBM and equal-weight mean of tree and patch probabilities | Majority class and logistic regression on 108 flattened inputs |

**Example in IST.** Twelve v8 bars beginning at 09:15 through 10:10 become available after the 10:10–10:15 bar completes. The label belongs to 10:15–10:20. A real fill at exactly 10:15 is unproven. In v2 the complete-window requirement can exclude illiquid contracts using later data. Treat those results as conditional on coverage.

### What each layer learns

1. **Scale and embed.** Fit means and standard deviations on training windows only. Clip standardized inputs to ±8. A learned linear map turns each token into 32 coordinates. Position vectors distinguish the oldest bar from the most recent.
2. **Compute attention.** Each head makes query, key and value projections. Queries ask which bars matter, keys support matching and values carry information. For each head the 12 by 12 matrix of weights is computed row by row.

```math
A = \operatorname{softmax}\left(\frac{QK^\top}{\sqrt{8}}\right),\qquad Z=AV
```

3. **Mix context.** Concatenate four heads and project back to 32 dimensions. Each sublayer adds a residual connection and applies layer normalization. The feed-forward network transforms each position separately. Dropout is 0.1 during training. Both encoders allow attention across the whole observed hour. Including the target bar would leak the answer. Attention weights alone cannot establish causality.
4. **Learn from errors.** Pool the sequence and produce logit z. The sigmoid converts z to a score between zero and one. Binary cross-entropy with logits penalizes confident errors. Backpropagation computes gradients and AdamW updates weights. Validation log loss selects the checkpoint. Inference disables dropout and uses fixed weights.
5. **Evaluate separately.** Directional accuracy counts correct signs. Balanced accuracy averages recall for up and non-up. AUC measures ranking and log loss evaluates probability quality. None includes fees or slippage.

### Did attention help?

[v8 training log](v8_Index_minutes_transformer_2026-12-23/train8.log) · 100,109 training windows · 30,925 validation windows · 36,685 evaluation windows over 583 days

| Model | Directional | Balanced | AUC | Log loss ↓ |
|---|---:|---:|---:|---:|
| Majority | 50.52% | 50.00% | 0.5000 | 0.69309 |
| Logistic | **51.24%** | **51.22%** | 0.5147 | 0.69312 |
| Transformer | 50.90% | 50.83% | **0.5150** | **0.69289** |

The Transformer's day-bootstrap 95% interval for the directional difference versus majority spans −0.30 to +1.00 percentage points. Overlapping windows share information. They cannot count as independent trades. In the separate [v2 options study](v2_MultiMarket/results/options.json), balanced accuracy was 48.23% for the patch model versus 50.13% for boosting on 14,461 examples.

## Transfer learning

**Proposed experiment.** Transfer learning reuses weights learned on an earlier task. The existing v2 and v8 encoders start from random weights. A saved checkpoint alone does not demonstrate transfer.

```mermaid
flowchart LR
    A[Older authorized bars only] --> B[Hide patches and reconstruct them]
    B --> C[Save encoder and training cutoff]
    C --> D[Freeze encoder and fit new profit head]
    D --> E[Optional fine-tune last block]
    F[Train same architecture from scratch] --> G[Compare on untouched dates]
    E --> G
    H[Linear and tree baselines] --> G
    G --> I[Cost stress and forward paper review]
```

Start with [masked patch learning](https://arxiv.org/abs/2211.14730) on an equity universe available at each historical date. Reconstruct hidden patches using visible context from the training period. Discard the reconstruction head, attach a classifier for positive net P&L, then compare a frozen encoder against limited fine-tuning. Use identical dates, sizing and costs for every contender. v2 accepts 25 inputs per token and v8 accepts nine. A direct input-weight copy is incompatible. Matching hidden widths also does not make equity volume and index volatility interchangeable.

For a foundation-model comparison, [Chronos](https://arxiv.org/abs/2403.07815) scales and quantizes values to sample future token paths. [TimesFM](https://arxiv.org/abs/2310.10688) uses a decoder with time-series patches. Try zero-shot forecasts before fine-tuning. Record the checkpoint, license, training corpus and cutoff. Unknown overlap with historical evaluation disqualifies a result from independent evidence. Evaluate forecasts against [simple linear models](https://arxiv.org/abs/2205.13504) on the same horizon.

## Daily profit and downside

[v16 results](v16_2026-12-30_Delivery_and_expiry/Results.md) · [v17 code](v17_net_value/study.py) · [Machine-readable results](v17_net_value/results.json)

v16's delivery experiment scored 56.77% directional and 50.68% balanced accuracy. Its forced selections won 5 of 26 and lost ₹5,704.25. This motivates a different question: how much can a winning or losing trade contribute?

```mermaid
sequenceDiagram
    participant D as Daily panel
    participant M as Four boosted models
    participant C as Profit calibrator
    participant R as Ranking rule
    participant P as Virtual ledger
    D->>M: Jan to Mar features and settled labels
    M->>C: April profit logits
    D->>C: April profit outcomes
    D->>M: May candidates using prior sessions
    M->>C: Raw profit logits
    C->>R: Calibrated profit probability
    M->>R: Expected net and downside
    M-->>R: Direction for evaluation only
    R->>P: One candidate per rule or abstain
    D->>P: Match next session and check entry budget
    P->>P: Compute net at close and double-cost stress
```

**Historical diagnostic, January–May 2025.** These months were already used in v16 development. The chronological split protects the v17 fits, but this is a reused research sample. No prospective trade was recorded here.

- Require six consecutive observed sessions, closing price ₹50–5,000 and turnover of at least ₹1,000 lakh. Assume the delivery report is available before the next open. Publication times still need independent verification.
- Ten inputs cover close change, intraday return, range, close location, delivery fraction, log turnover, deviations in delivery and log turnover from the previous five sessions, log average trade value and close versus VWAP.
- Fit four histogram gradient-boosted models on 35,956 matched examples. Two classifiers estimate direction and profitable outcome. Two regressors estimate mean net rupees and the 10th percentile of net rupees. Each uses 45 iterations, learning rate 0.06, up to nine leaves, minimum 150 observations per leaf and L2 penalty 5.
- Fit a [sigmoid calibrator](https://scikit-learn.org/stable/modules/calibration.html) on 12,146 April examples. It learns how raw scores correspond to observed win frequencies. A monotonic rescaling can improve probability estimates without improving the ordering.
- Rank May candidates before looking up outcomes. Select at most one per day per rule, breaking ties by symbol. Skip missing matches, inconsistent prior closes or unaffordable entries without taking a replacement. Each rule has a separate ₹15,000 simulation.

**Worked example.** Prior close ₹500 gives floor(₹10,000 / ₹500) = 20 shares. Opening at ₹500 and closing at ₹501 earns ₹20 gross. Assumed cost is ₹20 + 0.001 × 20 × (₹500 + ₹501) = ₹40.02. A correct upward forecast loses **₹20.02**. Entry affordability reserves estimated fees using only the opening price. Final costs use both prices. This simplified model cannot verify liquidity or actual broker fees.

### May 2025 results

13,824 candidates across 21 sessions, 13,819 matched. Directional / balanced accuracy was **50.16% / 50.07%** versus **50.09% / 50.00%** for constant non-up.

| Daily choice | Wins / trades | After-cost wins | Net ₹ | ₹ / trade | Profit factor | Close drawdown | Double-cost net ₹ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Highest turnover | 6 / 21 | 28.57% | −1,846.29 | −87.92 | 0.367 | 12.59% | −2,661.50 |
| Highest profit probability | 7 / 21 | 33.33% | −1,220.41 | −58.11 | 0.524 | 13.02% | −2,049.83 |
| Highest expected net | 9 / 21 | 42.86% | −1,515.49 | −72.17 | 0.516 | 11.80% | −2,342.15 |
| Screen | 0 / 0 | Undefined | 0 | — | — | 0% | 0 |

The screen requires calibrated probability ≥80%, expected net above zero and estimated 10th percentile ≥−₹150. The ₹150 tolerance is a research assumption, not a stop-loss. Peak probability was **56.03%**. Zero eligible trades means zero evidence about the screen's win rate.

Brier score (mean squared probability error, lower is better) fell from 0.24387 raw to 0.24063 calibrated versus 0.24353 using training prevalence. The downside model improved quantile loss from 43.08 to 40.86, yet only 6.09% of outcomes fell below the predicted 10th percentile. Tail calibration remains suspect. More wins did not produce a higher net return because the sizes of gains and losses differ.

## Ask about results

[explain.py](v17_net_value/explain.py) prints the saved report with Python alone. Optional [Ollama](https://docs.ollama.com/faq) runs an already installed language model. It gets the question and a list of topics only. [Structured output](https://docs.ollama.com/capabilities/structured-outputs) restricts the answer to one topic. Python validates the response and renders numbers directly from the local file.

```mermaid
flowchart LR
    Q[User question] --> O[Local Ollama API]
    O --> T{Allowed topic only?}
    T -->|No| X[Reject]
    T -->|Yes| P[Python template]
    R[Saved results.json] --> P
    P --> A[Historical answer]
```

The five topics are direction, calibration, downside, screen and returns. The model can select the wrong topic. It has no order tool, file-writing tool or route into the forecasts. The local HTTP integration was tested with simulated responses only. Use a local-only server with OLLAMA_NO_CLOUD=1 and an installed local model. Do not send credentials.

```bash
python v17_net_value/explain.py
# Optional, replace LOCAL_MODEL with an installed local tag
python v17_net_value/explain.py --model LOCAL_MODEL --question "Why did the screen abstain?"
# In a clean virtual environment, for tests and training
python -m pip install -r v16_2026-12-30_Delivery_and_expiry/requirements.txt
python -m unittest discover -s v17_net_value -v
python v17_net_value/study.py /path/to/local_panel16.parquet
```

Use the [v16 preparation steps](v16_2026-12-30_Delivery_and_expiry/README.md) for the authorized input. Its SHA-256 for this run was `95b1cf253c1b21634395ecd4bd34b8c3fb0c544d787daf0a42b2bf770c76bdbb`. The study refits in memory and prints JSON. The repository contains results, not the private panel or a deployed predictor.

## Research priorities

**Evaluate v22 prospectively on fresh dates with v18 as a frozen control.** Freeze the current rules as controls. Compare a daily cross-sectional ranker against turnover and predicted mean net, with a cash option. Measure daily rank correlation, actual top-choice net returns, abstention, tail losses and performance at doubled costs. Keep the old threshold confined to the historical control.

| Proposed study | Mechanism | Evidence needed before adoption |
|---|---|---|
| Regime and cross-stock context | Compare a rolling volatility baseline with a filtered regime model and [MASTER](https://arxiv.org/abs/2312.15235) for market-conditioned stock relationships. | Use only contemporaneous universe membership and past observations. Compare within sectors and volatility buckets. |
| Multi-horizon risk | [Temporal Fusion Transformer](https://arxiv.org/abs/1912.09363) combines variable selection, recurrence and attention. Estimate quantiles over multiple horizons. | Separate known calendar inputs from delayed reports. Check quantile crossings, rolling coverage and [adaptive intervals](https://arxiv.org/abs/2202.13415) under drift. |
| F&O | Model futures basis and roll separately. Fit [SVI](https://arxiv.org/abs/1204.0646) to implied volatility across strikes and expiries. Compare delta-hedged changes with simpler volatility forecasts. | Match exact expiry, strike, side and historical lot size. Reject stale quotes, arbitrage violations, missing spreads and positions beyond virtual cash. |
| Execution | [DeepLOB](https://arxiv.org/abs/1808.03668) combines convolutional order-book features with recurrent dynamics. | Obtain authorized timestamped depth updates and validate sequence continuity, latency, partial fills and queue assumptions. Daily bars cannot reproduce the book. Defer reinforcement learning until simulator fills are validated. |
| Filing intelligence | Retrieve dated filings with [RAG](https://arxiv.org/abs/2005.11401), extract cited events and compare [FinBERT](https://arxiv.org/abs/1908.10063) sentiment with a text-free control. | Store first-public timestamps and revisions. Require evidence spans, measure extraction errors and test incremental net benefit on later dates. |

**Validation protocol for future runs.** Freeze the hypothesis and model hash. Use rolling, chronological training, calibration and evaluation blocks. Purge any training label that overlaps evaluation and leave a gap for delayed reports. Log all variants to address [multiple testing](https://arxiv.org/abs/2006.04269). Bootstrap blocks of dates to preserve dependence. Record signal time, source hashes, contract, quantity, scores, abstentions and assumptions before results arrive. Reconcile fills separately. Never count several correlated symbols as independent evidence by default.

## Repository structure

The repository includes the original code and notebooks, experiment versions, model artifacts, research reports, and data provenance. Research folders follow the original Drive directory names.

| Path | Purpose |
| --- | --- |
| [README-v1.md](README-v1.md), [run_legacy.py](run_legacy.py) | Original RELIANCE minute-bar research and runner |
| [market.py](market.py), [train.py](train.py), [replay.py](replay.py) | Original data preparation, training and backtest |
| [backend/](backend/), [frontend/](frontend/), [tests/](tests/) | Local research API, frontend and test suite |
| [v2_MultiMarket/](v2_MultiMarket/) | Multi-market research, checkpoint models and read-only feed prototypes |
| [v3_NSE_Daily/](v3_NSE_Daily/) | Daily NSE futures/options research |
| [v4_Cash_and_Derivatives/](v4_Cash_and_Derivatives/) | Cash and derivatives comparisons |
| [v5_Depth_and_Forward/](v5_Depth_and_Forward/) | Depth, delivery, and prospective forecasts |
| [v6_2006-12-23_to_2026-12-22/](v6_2006-12-23_to_2026-12-22/) | Twenty-year history and coverage |
| [v7_NSE_intraday_and_turnover_2026-12-23/](v7_NSE_intraday_and_turnover_2026-12-23/) | Intraday and turnover |
| [v8_Index_minutes_transformer_2026-12-23/](v8_Index_minutes_transformer_2026-12-23/) | Index Transformer |
| [v9_Equity_Minutes_2026-12-23/](v9_Equity_Minutes_2026-12-23/) through [v11_2026-12-24_FO_and_history/](v11_2026-12-24_FO_and_history/) | Expanded minute histories and close studies |
| [v12_2026-12-26_Close_and_positioning/](v12_2026-12-26_Close_and_positioning/) through [v15_2026-12-29_Forward_review/](v15_2026-12-29_Forward_review/) | Participant reports, breadth, prospective results and fixes |
| [v16 delivery and expiry](v16_2026-12-30_Delivery_and_expiry/) | Daily classifiers and expiry checks |
| [v17 net value](v17_net_value/) | Probability calibration, net value, downside and local report |
| [v18 stock ranking](v18_rank/) | LightGBM LambdaRank and Extra Trees walk-forward evaluation |
| [v19 sequence study](v19_sequence/) | Chronos, PatchTST, temporal fusion, statistical inference |
| [v20 quantitative studies](v20_quant/) | Risk, spreads, attribution, portfolios, options and validation |
| [v21 factor store](v21_factors/) | Shared time-aware NIFTY panel and intraday adapter |
| [05_Trained_Models/](05_Trained_Models/) | Original trained model checkpoints |
| [data/](data/) | Source inventory, original hashes, and mapping of archive members |

The existing Apache-2.0 license applies to project-owned code. Third-party exchange data and source datasets have their own terms.

## Earlier forward evaluation

See [v15 Results](v15_2026-12-29_Forward_review/Results.md). All 668 equity forecasts matched; directional accuracy was 56.59% for breadth versus 56.89% for constant non-up, and balanced accuracy was 50.16% versus 50.00%. One prospective modeled round trip lost ₹35.75 after costs, with unverified exit liquidity, so zero fills qualified for independent validation. The modeled balance was ₹14,964.25 and the independently verified virtual ledger remained ₹15,000. There is no evidence for live order execution.

Success requires at least 1,000 independent out-of-sample paper trades, 80% profitable after costs, positive net expectancy, profit factor above 1.5, drawdown below 10% and positive cost stress.

## Reproduce locally

Python 3.12 is the original research environment. In a disposable working copy:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
```

The original versions use pinned dependencies and locally restored datasets. See the corresponding version README, Protocol or Results file for exact expected inputs and steps. Before running anything that needs data, copy the required inputs from an authorized copy of the Drive project and verify them against the catalog. Some old scripts expect particular scratch paths or Drive mounts; adapt them in a separate working copy. Historical run outputs are preserved as evidence and should not be overwritten.

For the original runner, restore the verified RELIANCE source as described in [README-v1.md](README-v1.md). The runner regenerates reports in the working copy. Use `python run_legacy.py` in a clean working copy only after reading its source and confirming data availability and usage rights.

The static historical dashboard is [KarnQuantAI.html](KarnQuantAI.html). For local replay, see the original README. Broker-read prototypes require user-provided access and are optional, disabled without credentials, and are not needed for offline analysis. Do not commit access tokens or connect an order-execution API.

## Data and reproducibility

The [Drive inventory](data/drive_inventory.json) catalogs all 240 original files, their sizes, SHA-256 checksums and repository disposition at import time. The [archive member index](data/archive_members.json) preserves provenance for the extracted files. The repository includes the model scores, prediction tables, coverage reports and holdout results. Original market datasets, the v4 underlying selected contract panel and ZIP packages remain in the owner's Drive. No paid storage was enabled. No access permissions were changed. The four notebooks retain code; the v4 copy omits execution outputs and Colab account metadata.

With a local copy of the Drive project directory, verify it using:

```bash
python scripts/verify_drive_inventory.py /path/to/KarnQuantAI
```

Checkpoint files must only be loaded from trusted, hash-verified originals in an isolated environment. Joblib and PyTorch serialized files can execute code during loading.

This repository is an experimental research archive and is not investment advice.
