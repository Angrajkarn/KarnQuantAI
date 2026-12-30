# KarnQuantAI | RELIANCE
Historical simulation on virtual capital • No deployment

Of 1,033,656 source minute rows, 2,704 full sessions passed the calendar and quality checks. They yielded 202,800 five-minute bars, 40,560 candidate time slots and 16,230 out-of-sample predictions per model. The test spans 3 November 2021 to 8 April 2026.

| Model | ROC AUC | Trades at 0.55 | Net INR |
|---|---:|---:|---:|
| Logistic regression | 0.611 | 9 | −324.21 |
| Random forest | 0.651 | 0 | 0 |
| XGBoost | 0.652 | 0 | 0 |
| LightGBM | 0.651 | 0 | 0 |
| CatBoost | 0.651 | 0 | 0 |
| Three-booster average | 0.654 | 0 | 0 |

The ensemble's highest score was 0.399. No win rate exists for the primary ensemble. Only 10.42% of all candidate long trades ended positive after the cost assumption, so predicting “no win” every time would produce 89.58% binary accuracy while finding zero profitable trades.

## Exploratory cutoff 0.30
88 signals, 76 executed, 22 profitable. Gross loss ₹432.65 plus simulated costs ₹2,015.47 left ₹12,551.88 of ₹15,000. Net loss ₹2,448.12. Maximum closed-equity drawdown 16.49%. Approximate 95% active-day bootstrap range for mean P&L per trade was −₹44.77 to −₹18.86. At double costs the run lost ₹3,974.16.

| Test window | Trades | Win rate | Net INR |
|---|---:|---:|---:|
| Nov 2021 – Dec 2022 | 33 | 30.30% | −809.63 |
| Dec 2022 – Jan 2024 | 11 | 63.64% | −120.63 |
| Jan 2024 – Feb 2025 | 20 | 10.00% | −980.44 |
| Feb 2025 – Apr 2026 | 12 | 25.00% | −537.41 |

All 19 exploratory rules lost money. A separate three-way down/neutral/up forecast across 5, 15, 30 and 60 minutes averaged 33.5% to 34.8% balanced accuracy across folds. Forecasting relative likelihood was insufficient to identify profitable executions. Do not use these models to trade.

These results depend on a third-party historical file, assumed fills and a flat 0.20% round-trip cost. No exchange-level reconciliation, real-time paper validation or verified historic fees. Read README.md before interpreting or rerunning.
