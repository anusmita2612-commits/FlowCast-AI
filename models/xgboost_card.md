# xgboost model card

Training window: 2025-01-01 through 2025-03-31
Test window: 2025-05-01 through 2025-05-31
Forecast horizon: 30 minutes
Seed: 17
Features: traffic_volume, avg_speed, occupancy, vc_ratio, hour_sin, hour_cos, dow_sin, dow_cos
Hyperparameters: 250 trees, max_depth=7, learning_rate=0.05, subsample=0.8, colsample=0.8, lambda=2.0
Artifact: classical_models.joblib
Artifact SHA-256: 4dbbc271d6fa796b3230414d3c27c9ed4b3958fd1e08a14739d65d75ce03bafe

## Held-out metrics

- Volume RMSE: 72.795
- Volume MAPE: 11.04%
- Congestion macro-F1: N/A
- Accident ROC-AUC: N/A
