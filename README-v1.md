# KarnQuantAI · RELIANCE research release 0.1

**Decision: keep all models offline.** Open reports/KarnQuantAI.html in a browser. The dashboard contains its own data. Pick a model to see each test period and the last 25 exits. No accounts, credentials or orders are used.

## Reproduce
Use a new working copy and Python 3.12. Create a virtual environment, activate it, install with `python -m pip install -r requirements.txt`, then run `python run.py`. On Linux install libgomp1 if missing. For offline data, extract reliance.csv from 01_Raw_Market_Data/RELIANCE-minute.zip into the project before starting. Otherwise the runner attempts to fetch the pinned public file. It checks SHA-256 before reading. Run only with trusted inputs. RESUME=1 reuses trusted joblib checkpoints from the identical run. Never reuse them across changes. The runner regenerates local reports. Keep prior runs separately.

Use `python -m uvicorn backend.api:app --host 127.0.0.1` to open http://127.0.0.1:8000 with endpoints /summary and /journal. WebSocket /replay/Logistic streams recorded events in historical order. A reports/HALT file stops the stream. The optional Next.js static wrapper builds from frontend via `npm ci` then `npm run build` with Node 24. Use `npm run dev -- --hostname 127.0.0.1` for local preview. Dockerfile provides an optional read-only report server image. Docker was not available in the test environment.

## Research design
One stock, long-only. The source is BharathPESU/nifty50-1min-data on Hugging Face, revision fdad5c0686232eb49cf3f0036c575f67630bf744. See reports/audit.json for source, hash and rejected dates. The dataset metadata lists MIT. This is third-party history, not an independently reconciled exchange tape. Adjustment conventions, historically executable price levels and missing whole sessions remain unverified. Data is for private research. Avoid relying on adjusted prices for historical share counts.

The IndiaLab starter informed the session checks and expanding windows. This version uses a one-minute execution delay and a rolling account balance. Only exact regular sessions with 375 valid positive-volume minute records enter. Features use current and past five-minute bars within a session. The VWAP feature approximates price using typical bar prices. The first eligible signal uses the 10:15 bar after it closes at 10:20 IST. Entry is at 10:21. Subsequent opportunities are 20 minutes apart. Exit after 15 minutes or earlier at a 0.65% stop or 1.5% target. Stop first on ambiguous bars. Gaps through stops use the worse open.

The training target is a net positive simulated long trade after 20 basis points round trip. This flat scenario is not a verified Groww tariff or execution model. First 60% of complete days train the initial models, then four chronological blocks with refits on past days only. The uncalibrated ensemble averages three boosters. Primary threshold 0.55. The exploratory 0.30 run and all subsequent rule and horizon comparisons must be confirmed on fresh data. The final period has already been viewed.

Each strategy starts separately with INR 15,000. Whole shares only. Size is capped by cash, 1% planned risk and remaining daily and weekly loss budgets of 3% and 6%. No more than four entries per day. Pause after two consecutive daily losses. Aggregate drawdown can exceed 10%. There is no overall drawdown stop in this diagnostic run. No intrabar equity marking. Reports/folds.csv uses carried position sizing but rebases fold drawdown to 15,000. Delay proxy shifts entry and exit by two minutes while retaining original sizing. Double-cost replay resizes at 40 basis points. Bootstrap intervals resample active days with replacement and omit serial dependence across days.

## Outputs
- metrics.csv and journal.csv show strategy results and simulated fills. Never sum across strategies.
- scores.csv includes future outcomes for scoring only. Do not train on the whole table.
- skill.csv measures binary prediction ranking and probability loss across every eligible slot. AUC is not win rate.
- horizons.csv tests a separate 3-class LightGBM forecast with a ±0.20% neutral zone. It uses the last 15% of previous sessions for isotonic calibration. Long horizons overlap. These are classification diagnostics, not independent trades.
- drift.csv measures feature distribution changes. rules.csv covers 19 exploratory rules. monthly.csv and regime.csv break down simulated P&L.
- options.py accepts timestamped quotes in the format shown in tests/test_options.py. Only synthetic fixture tests have been run for this utility.
- scripts/verify.py reloads all 20 primary checkpoints and compares every score. Run through run.py for module paths. scripts/browser_check.py is an optional test requiring Playwright and CHROMIUM set to an installed Chromium executable.

## Limits
No broker connection or continuous paper feed, derivatives backtest, sentiment data, order-book fills, multi-stock portfolio, transformer or RL training, automatic promotion or production deployment. Additional models are deferred because current strategies failed after costs. The dashboard is a single research view. Run manually on CPU. The Colab launcher has not been executed in a Google runtime.
