# diffusion_gru model card

Training window: 2025-01-01 through 2025-03-31
Test window: 2025-05-01 through 2025-05-31
Forecast horizon: 30 minutes
Seed: 17
Features: traffic_volume, avg_speed, occupancy, vc_ratio, hour_sin, hour_cos, dow_sin, dow_cos
Hyperparameters: row-normalized graph diffusion + 1-layer GRU, hidden_size=32, Adam lr=0.003, 24 epochs, batch_size=64
Artifact: diffusion_gru.pt
Artifact SHA-256: e4a5b29103741411b63839fd79f5a2d01851b3366c45c46af3f282ea780b4b90

## Held-out metrics

- Volume RMSE: 66.993
- Volume MAPE: 10.76%
- Congestion macro-F1: 0.754
- Accident ROC-AUC: 0.577
