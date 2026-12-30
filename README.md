# KarnQuantAI

An India-focused quantitative market research project by Karn Kumar. It studies NSE equities, futures, options and market positioning using reproducible historical experiments and timestamped paper forecasts.

**Research status (29 December 2026): no live deployment.** The 80% after-cost paper win-rate objective is unmet. Historical experiments have not established a profitable strategy. All research uses virtual capital of ₹15,000. No broker orders or paid data services are required.

| Area | Implementation |
| --- | --- |
| Data | Historical minute bars, daily cash and derivatives, aggregate participant positions; coverage, date, contract, duplicate and hash checks |
| Models | Logistic regression, tree ensembles (LightGBM, XGBoost, CatBoost, random forest), and an experimental Transformer |
| Validation | Chronological splits, baseline comparisons, cost stress, frozen forecast journals and reconciliation |
| Interfaces | Local FastAPI replay API, historical HTML dashboard, optional Next.js frontend |
| Risk | Virtual-only simulations with sizing, costs and drawdown diagnostics |

## Repository structure

The repository includes the original code and notebooks, experiment versions, model artifacts, research reports, and data provenance. Research folders follow the original Drive directory names.

| Path | Purpose |
| --- | --- |
| [README-v1.md](README-v1.md), [run.py](run.py) | Original RELIANCE minute-bar research and runner |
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
| [05_Trained_Models/](05_Trained_Models/) | Original trained model checkpoints |
| [data/](data/) | Source inventory, original hashes, and mapping of archive members |

The existing Apache-2.0 license applies to project-owned code. Third-party exchange data and source datasets have their own terms.

## Latest evaluation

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

For the original runner, restore the verified RELIANCE source as described in [README-v1.md](README-v1.md). The runner regenerates reports in the working copy. Use `python run.py` only after reading its source and confirming data availability and usage rights.

The static historical dashboard is [KarnQuantAI.html](KarnQuantAI.html). For local replay, see the original README. Broker-read prototypes require user-provided access and are optional, disabled without credentials, and are not needed for offline analysis. Do not commit access tokens or connect an order-execution API.

## Data and reproducibility

The [Drive inventory](data/drive_inventory.json) catalogs all 240 original files, their sizes, SHA-256 checksums and repository disposition at import time. The [archive member index](data/archive_members.json) preserves provenance for the extracted files. The repository includes the model scores, prediction tables, coverage reports and holdout results. Original market datasets, the v4 underlying selected contract panel and ZIP packages remain in the owner's Drive. No paid storage was enabled. No access permissions were changed. The four notebooks retain code; the v4 copy omits execution outputs and Colab account metadata.

With a local copy of the Drive project directory, verify it using:

```bash
python scripts/verify_drive_inventory.py /path/to/KarnQuantAI
```

Checkpoint files must only be loaded from trusted, hash-verified originals in an isolated environment. Joblib and PyTorch serialized files can execute code during loading.

This repository is an experimental research archive and is not investment advice.
