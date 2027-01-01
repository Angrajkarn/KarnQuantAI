# v23 research specification

Freeze before scoring. Test whether sector-adjusted returns, market regime, price pressure and stock derivatives improve the average daily Spearman correlation between predicted rank and next open-to-close return relative to v22 direction scores. Secondary endpoints are balanced accuracy, net results and downside gate participation. No hyperparameter sweep.

Use the same chronological v22 train, meta and calibration dates in 2025. Report July separately as reused history. Evaluate one later historical block from v21 cash sessions with its own 20-session warmup. No retraining on either evaluation block. Split by outcome date. No latest membership backfill. No future labels in ranks used as inputs.

Fit two parallel primary gradient-boosted heads with the v22 tree settings on direction and within-session return percentile. Meta-label proposed longs at direction probability at least 0.40 with the v22 classifier, calibration and payoff approach plus enhanced inputs and predicted rank. Keep the unmodified v22 gate, cost stress and ₹15,000 capital. Compare primary picks by predicted rank among proposals and gated picks by net rupee edge. Never substitute another name after a missing outcome. A retrospective comparison cannot qualify as prospective validation. Do not change the default runner on these results.
