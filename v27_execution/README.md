# v27 · Paper execution audit

**Decision: keep the ensemble offline.** The one historical ensemble trade that cleared v26's cost screen depends on an exit that cannot be confirmed from a daily high. Five additional basis points of friction on each leg would erase the predicted surplus before entry. No experiment here changes the default runner or the prospective v25 journal.

[Original engineering prompt](PROMPT.md) · [Scenario results](results.json) · [Trusted input and output hashes](manifest.json) · [Execution rules](engine.py) · [Quote simulator](book.py)

## What changed

```mermaid
flowchart TD
    A[Hash-pinned v26 decisions] --> B[Check date, symbol and prior close]
    B --> C[Pre-trade cost and risk audit]
    B --> D[Daily barrier scenarios]
    D --> E[Cash and fee reconciliation]
    C --> F[Staged evidence]
    E --> F
    F --> G[Verify and publish once]
    H[Dated security master] --> I[Quote simulator]
    J[Timestamped bid and ask depth] --> I
    I --> K[Partial fills and remaining quantity]
```

The daily and quote paths are separate. The daily path checks symbol and previous close within the supplied calendar. This does not validate historical ISIN continuity, ETF classification, missing exchange sessions, corporate actions, tick ladders or suspensions. The historical data did not contain sufficient mapped depth for a strict fill replay. No synthetic quotes enter the historical results.

## CHOICEIN · 22 October 2026

The signal used the prior ₹713.90 close and 12 shares. The next open was ₹710.25. The model's unrounded target was ₹723.711404. The high was ₹723.80, leaving only ₹0.088596 clearance. The close was ₹714. No assertion is made that this target was a valid tick or an available fill.

| Scenario | Assumption | EV selection net | All 77 top-pick dates, net |
|---|---|---:|---:|
| reference | v26 stop-first barrier touch | +₹124.33 | −₹2,521.25 |
| double | Original v26 doubled-cost quantities | +₹87.12 | −₹5,014.84 |
| target_first | Favorable ordering on ambiguous bars | +₹124.33 | −₹2,516.48 |
| through_2bp | High must reach target × 1.0002 | +₹7.91 | −₹2,523.10 |
| no_target | Stop or close only | +₹7.91 | −₹2,476.07 |
| friction_5bp | Extra 0.05% of each leg | +₹115.73 | −₹3,013.90 |
| strict_risk | Two-bp penetration, five-bp friction, opening risk and notional checks | ₹0, rejected | −₹2,832.67 |
| combined | Two-bp penetration, five-bp friction and doubled fees | −₹37.73 | −₹4,999.39 |

The EV selection column follows one historical decision across scenarios. The remaining 76 dates were cash. Combined stress shows the counterfactual cost of taking the saved position despite the warning. Strict risk rejects the position. It completed 68 of 77 ungated picks. Combined stress completed 71. Two reference top-pick dates hit both barriers. The alternative ordering is a sensitivity test, not a forecast.

### Economics and assumptions

The pre-trade check uses the signal close, frozen gross forecast and current virtual cash. Estimated rupee surplus equals expected gross profit less fees, friction and a five-basis-point margin. Risk includes the stop plus a round-trip reserve. The original ₹6.13 estimated surplus falls to −₹2.46 with 5 bp extra per leg. Risk increases from ₹145.38 to ₹153.95 against ₹150 available. This screen is diagnostic. It does not rewrite the historical decisions. The strict risk scenario separately checks the opening price against the risk and notional limits.

Each track starts with ₹15,000 virtual capital. All scenarios except double hold the original base quantities fixed and recheck affordability against current cash capped at ₹15,000. There is no reselection or reinvestment beyond that cap. Reference costs are ₹20 per round trip plus 10 bp of entry and exit, inherited from v26. They are research assumptions. Fees and friction are separate. Friction is a cash deduction, so it never changes the barrier reference price. The library accepts dated Fees objects via tariff and rejects coverage gaps or overlaps for a queried date. The CLI pins the benchmark periods. Verify actual brokerage, levies and taxes independently before using another schedule.

Across 77 dates the ensemble's upstream directional accuracy was 53.45% and balanced accuracy was 52.12% on matched stock outcomes. Its reference top pick won 13 times. The gated leg's single win gives no reliable expectancy or evidence toward independent validation. See results.json for separate win rates, exposure, trade counts, costs, net expectancy, profit factor, drawdown and rejection reasons for all four models. Undefined metrics are null. Do not pool controls as independent trades.

## Running the offline audit

Use Python 3.12 with the package requirements. Run from repository root with the five private files named in manifest.json under the input root. The CLI accepts only the pinned historical inputs. Use a new directory for every run. The source panels are the private local_panel16.parquet and verified23/later.parquet. The v26 ledger, scores and results belong under study26/.

```sh
python -m unittest v27_execution.test_execution -v
python -m v27_execution run evidence27 --root /path/to/private/inputs
python -m v27_execution verify evidence27
python -m v27_execution.audit evidence27
```

The run checks all 1,232 v26 control status, net and cash values before publication. It emits 4,928 scenario rows in events.csv and 2,536 diagnostic assessments in pretrade.json. The audit independently reconciles cash and outcome totals. The run and verify commands emit JSON and return nonzero on failure. No broker, network calls, order submission or credential handling. Tests include synthetic quotes and a dated bar fixture.

## Strict quote API

Call book.sweep with an independently validated Instrument, a Book and a decision timestamp. Supply INR prices as Decimal values, quantities in shares, limits and dated fee assumptions. See the Quotes tests for runnable examples. The input snapshot must be observable by simulated arrival and satisfy the freshness limit. The caller must select the latest available quote without looking ahead. A buy consumes asks up to the limit while reserving fees. A sell consumes bids down to the limit and cannot exceed inventory. Unfilled shares are cancelled. The output measures spread, displayed-depth walk, VWAP and remaining shares. It does not model passive queue priority, hidden liquidity, subsequent market response, inventory across calls or a live matching engine. Do not reuse consumed depth. Tradeable status, trading hours, identity and band limits must come from a trusted dated source.

## Operational gates

1. Stage verified inputs in a read-only directory. Check the code commit and manifest against a trusted external copy. A local checksum alone does not authenticate a publisher.
2. Use one writer per output on a local filesystem supporting atomic rename. A sibling lock directory prevents concurrent cooperating writers. After a crash, confirm the process is stopped and inspect staging before clearing an abandoned lock. Never replace completed evidence.
3. Require passing tests, all 1,232 control matches, successful audit and a byte-identical rerun. Keep private ledgers and model inputs out of public Git. Retain a separate manifest with each run.
4. Before any production designation, obtain mapped timestamped books, historical security masters, independent calendars and fee schedules. Validate against observed fills, test interruptions and load, and establish forward monitoring. No execution service has been deployed.
5. Roll back by discontinuing the optional v27 command and retaining the last verified evidence. Existing model runners and scheduled journals are independent.
