# gru model card

Training window: 2025-01-01 through 2025-03-31
Test window: 2025-05-01 through 2025-05-31
Forecast horizon: 30 minutes
Seed: 17
Features: traffic_volume, avg_speed, occupancy, vc_ratio, hour_sin, hour_cos, dow_sin, dow_cos
Hyperparameters: 1-layer GRU, hidden_size=32, Adam lr=0.003, 24 epochs, batch_size=64
Artifact: gru.pt
Artifact SHA-256: 393eb2fd699409f369e59b0958123fcbc44db71ccb9ebc4a97c0e4ec62cea2f3

## Held-out metrics

- Volume RMSE: 69.325
- Volume MAPE: 10.90%
- Congestion macro-F1: 0.740
- Accident ROC-AUC: 0.585
