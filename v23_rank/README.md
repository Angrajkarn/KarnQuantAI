# v23 · Can a sector-adjusted ranker improve stock selection?

[Research protocol](protocol.md) · [Model](model.py) · [Study](study.py) · [Evaluation](results.json) · [Verification](verification.json)

The question is whether today's scores put tomorrow's stronger stocks nearer the top of the list. The primary metric is the average daily Spearman correlation of scores with next-session open-to-close returns. A positive value means higher-ranked stocks tended to outperform lower-ranked stocks. A change in this measure need not lead to profitable fills.

## Findings

The ranker improved the ordering of the full cross-section. Its top proposed stock performed worse after fees on the later sample. Keep v22 as the control. Neither model passed the EV gate. Zero trades leave the gated win rate, profit factor and expectancy undefined.

| Later replay, 15 Oct 2026 through 1 Jan 2027 | v22 | v23 |
|---|---:|---:|
| Average daily rank correlation | 0.0220 | 0.0837 |
| Positive rank correlation days | 37/54 | 44/54 |
| Directional accuracy | 55.42% | 54.52% |
| Balanced accuracy | 50.00% | 53.34% |
| Up-day recall at proposal cutoff | 97.57% | 80.95% |
| Meta Brier loss on each model's proposals | 0.2236 | 0.2293 |
| Primary-only wins / trades | 23/54 | 18/47 |
| Primary-only net P&L | −₹92.05 | −₹1,320.49 |
| Net per trade | −₹1.70 | −₹28.10 |
| Profit factor | 0.962 | 0.512 |
| Maximum drawdown | 3.69% | 10.23% |
| Net with doubled fees | −₹1,594.24 | −₹2,842.57 |
| EV-gated trades | 0 | 0 |

The later block matched 39,950 of 39,965 candidates. Always predicting non-up achieved 55.47% directional accuracy. The paired rank correlation improvement was 0.0617 with a descriptive interval of 0.0358 to 0.0896. Stock futures data covered 10,197 candidates. Many stocks have no listed contracts. The 11 September 2026 report had inconsistent delivery percentages and only 50 EQ records passed all checks. The 21-observation continuity rule left nine otherwise possible outcome dates with no candidates. No filling or replacement was used.

July 2025, a reused benchmark, matched 15,406 of 15,410 candidates. Daily correlation improved from 0.0134 to 0.0589 across 23 sessions. Primary-only P&L changed from −₹1,475.31 to −₹1,319.92 on 22 trades each. Both gates stayed in cash. The original v22 July simulation reproduced exactly.

The run checked 544 inputs spanning 230 sessions across two discontinuous blocks. Of 230 F&O archives, 217 matched v3 hashes. Six symbol-days had contract identity conflicts. Derived coverage includes 50,242 front-future observations on 286 symbols. The 1 January journal evaluated 582 eligible names, with no primary proposal for the next session. The journal is separate from retrospective performance.

## Design

```mermaid
flowchart TD
    A[NSE cash and delivery] --> B[Same-session stock ranks]
    C[NIFTY 50 and eight sector indices] --> D[Rolling regression residuals]
    A --> D
    E[Stock futures and options] --> F[Front contract positioning]
    B --> G[Daily feature panel]
    D --> G
    F --> G
    H[India VIX and breadth] --> G
    G --> I[Direction classifier]
    G --> J[Return percentile regressor]
    I --> K[Long proposals]
    J --> L[Meta-model and payoff heads]
    K --> L
    L --> M[Unchanged v22 downside gate]
```

- The cash universe is the liquid NSE EQ screen from v22. It is not a historical NIFTY constituent list. The two blocks have separate rolling windows. Symbols must have 21 consecutive records. For each market session calculate cross-sectional percentiles across eligible stocks only.
- For each stock, regress open-to-close returns on NIFTY 50 and eight sector returns in excess of NIFTY 50. Use an intercept and ridge penalty 0.001 on slopes, fitted on exactly the prior 20 sessions. Subtract today's factor prediction from today's observed return. This estimates exposures without assigning modern sector labels to older dates. It does not enforce sector-neutral portfolio weights.
- Regime inputs include market return, advance-minus-decline share, dispersion, India VIX and its rolling percentile. Price pressure uses close location in the daily range times delivery share. Also use close relative to VWAP and log turnover per trade. None is signed order flow or tick depth.
- Use the nearest strictly unexpired stock future with a valid quoted trade on the front contract. Record basis, time to expiry, change in open interest divided by current open interest, and price/OI sign product. Compute the same-expiry option put/call ratio using OI lots. Only difference PCR for consecutive sessions of the same contract. Exclude conflicting expiry or option terms for the entire affected symbol-day. Missing positioning remains missing for the trees.
- Use the v22 chronological split, barrier labels, fees and downside gate. Primary-only v23 picks the highest expected percentile among proposed longs. Gated selection uses predicted percentile as a meta-feature and ranks passing names by rupee surplus. Initial cash resets at each test block. The results use session-close equity drawdown and twice realized fees for stress. Historical publication times, fills and intraday paths are unverified.
- Daily IC differences are paired by date, with a descriptive 95% interval from 3,000 circular five-session block bootstraps. Previously studied dates and common market shocks limit inference. Repeated stocks on a single date do not supply independent trades.

## Reproduce privately

Use the repository dependencies, the exact v16 local_panel16.parquet, the v3 audit as v3audit.csv and the v21 private snap21/manifest.json and work21 inputs. Use authorized data only. Keep the original checksums. The collection step downloads missing official archives into raw23 staging. The private derived dataset includes a source manifest. The verifier compares the v3 overlap and the original v22 results. Output directories must be new.

```sh
python -m unittest v23_rank.test_rank v22_ev.test_ev -v
python -m v23_rank.collect
python -m v23_rank.data verified23
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 python -m v23_rank.study verified23 study23
python -m v23_rank.verify verified23 study23 v3audit.csv
```

The last cash session has no outcome. Its separate timestamped paper journal includes all eligible names and at most one selected setup. Future review must match the recorded model hash and the next actual session. Never count an abstention as a win. Only load trusted model files. No trading connection is present.
