# hist_gradient_boosting model card

Training window: 2025-01-01 through 2025-03-31
Test window: 2025-05-01 through 2025-05-31
Forecast horizon: 30 minutes
Seed: 17
Features: traffic_volume, avg_speed, occupancy, vc_ratio, hour_sin, hour_cos, dow_sin, dow_cos
Hyperparameters: max_iter=100, max_leaf_nodes=15, l2=1.0
Artifact: classical_models.joblib
Artifact SHA-256: 4dbbc271d6fa796b3230414d3c27c9ed4b3958fd1e08a14739d65d75ce03bafe

## Held-out metrics

- Volume RMSE: 73.296
- Volume MAPE: 11.51%
- Congestion macro-F1: 0.736
- Accident ROC-AUC: 0.576
