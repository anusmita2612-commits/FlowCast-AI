# Model benchmark results

Training window: 2025-01-01 through 2025-03-31; untouched test window: 2025-05-01 through 2025-05-31; horizon: 30 minutes.
Predictors use only observations at or before the forecast origin. Scalers were fit on the training period. Congestion uses the recorded next-step label; accident target is next-step accident_count > 0.

| Model | Volume RMSE | Volume MAPE % | Congestion macro-F1 | Accident ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| hist_gradient_boosting | 73.296 | 11.51 | 0.736 | 0.576 |
| linear_regression | 107.023 | 16.32 | N/A | N/A |
| persistence | 112.784 | 17.01 | N/A | N/A |
| decision_tree | 80.395 | 12.22 | N/A | N/A |
| random_forest | 73.233 | 11.13 | N/A | N/A |
| xgboost | 72.795 | 11.04 | N/A | N/A |
| gru | 69.325 | 10.90 | 0.740 | 0.585 |
| diffusion_gru | 66.993 | 10.76 | 0.754 | 0.577 |

## Acceptance against the primary diffusion-GRU
- Volume MAPE <= 12%: PASS (10.76%).
- Congestion macro-F1 >= 0.80: FAIL (0.754).
- Accident ROC-AUC >= 0.75: FAIL (0.577).
- Beats best classical volume RMSE: PASS (66.993 vs 72.795 from xgboost; 7.97% improvement).
- Held-out accident prevalence: 0.979% (355 of 36267 labels).

Acceptance targets are reported as measured; missing/undefined scores are not imputed.
