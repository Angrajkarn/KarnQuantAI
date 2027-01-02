# v26 · Chronos-Bolt and CatBoost ensemble

An optional offline experiment for NSE EQ instruments, including ETFs. No orders, no change to the v25 prospective journal. The most recent diagnostic used the 1 January 2027 close.

```mermaid
flowchart TD
    A[21 completed sessions] --> B[Chronos-Bolt Tiny]
    A --> C[Ranked factors and market state]
    B --> D[Nine quantiles]
    D --> E[Regularized linear regression]
    C --> F[CatBoost MultiRMSE]
    C --> G[v25 regime ridge]
    E --> H[Equal-weight forecasts]
    F --> H
    G --> H
    H --> I[Direction diagnostics]
    H --> J[Barrier payoff after costs]
    J --> K[One paper long or cash]
```

[Chronos-Bolt Tiny](https://huggingface.co/amazon/chronos-bolt-tiny/tree/b2a474ce261ca45f27a2113e01fc731cf34f9095) stays frozen. Its one-step forecasts use 21 consecutive intraday open-to-close returns in percent. A separate ridge regression converts nine sorted quantiles to next-session return and gross triple-barrier payoff. [CatBoost](https://github.com/catboost/catboost) learns those same targets jointly using eight v25 ranks, realized volatility, India VIX rank, market return and breadth. CatBoost uses 80 iterations and depth 5. Both fits give equal total weight to each training date. Each model's payoff is clipped to the barrier range before averaging with v25. The blend gives all three equal weight without tuning on the test dates.

## Historical results

[Full results](results.json) cover the same three purged folds as [v25](../v25_regime/), with 55,375 scores and 55,356 matched outcomes over 77 sessions. The ₹15,000 top-pick control chooses the highest estimated gross payoff. The separate EV rule requires positive expected rupee surplus after modeled costs and a five-basis-point margin. Direction accuracy measures next open-to-close sign across matched candidates. Trading outcomes use simulated barrier exits.

| Model | Directional | Balanced | Top-pick wins | Top-pick net | EV wins / trades | EV net |
|---|---:|---:|---:|---:|---:|---:|
| v25 regime | 50.94% | 49.37% | 19/77 | −₹2,908.67 | 0/0 | ₹0 |
| Bolt with regression | 51.48% | 50.94% | 24/77 | −₹2,338.62 | 0/0 | ₹0 |
| CatBoost | 54.03% | 52.88% | 8/77 | −₹3,001.53 | 2/8 | −₹334.30 |
| Blend | 53.45% | 52.12% | 13/77 | −₹2,521.25 | 1/1 | +₹124.33 |

The blend's only eligible trade was CHOICEIN on 22 October 2026. The simulated target was about ₹723.71 and the daily high was ₹723.80. A fill at that price is uncertain. Doubling fees left ₹87.12. One trade cannot establish profitability. The ungated blend had 17.46% drawdown and 0.243 profit factor. Its mean daily rank correlation fell from 0.04786 for v25 to 0.02925. Historical dates were reused and pretrained data overlap is unverified. No independent validation claim is warranted.

## Run from the repository root

Use the optional requirements file in a separate Python 3.12 environment. Place config.json and model.safetensors from the linked checkpoint in bolt26. Both hashes are verified before offline loading. The private project model bundle contains study26/heads.json and study26/catboost.cbm. Supply a validated 21-session reports directory and window.txt as described in v25. The score command creates a new diagnostic file and never updates the paper journal.

```sh
python run.py --ensemble bolt26 study26 work21 study25/window.txt replay26.json
```

To retrain, use a fresh output folder with the verified private v16, v23 and prepared v25 inputs, including the v25 historical results. The study checks reproduction of the v25 control, saves final weights separately and refits the learned components at each historical cutoff. The final weights are for subsequent diagnostics only.

```sh
python -m v26_ensemble.bolt bolt26 study25 verified23 study26
python -m v26_ensemble.study study25 study26
python run.py --ensemble bolt26 study26 work21 study25/window.txt check26.json
python -m v26_ensemble.verify study26 check26.json
python -m unittest v26_ensemble.test_ensemble v25_regime.test_regime v23_rank.test_rank v22_ev.test_ev -v
```
