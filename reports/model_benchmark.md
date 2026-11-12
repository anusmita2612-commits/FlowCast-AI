# Model benchmark status

The Northline Corridor source data is present in `data/raw/`, but a comparable model benchmark has not been run. The current pipeline provides dataset windowing, a NumPy linear-regression baseline, and a graph diffusion primitive; it does not yet train and evaluate the requested classical, LSTM, and ST-GNN models on a shared held-out time window.

| Acceptance metric | Result | Status |
| --- | --- | --- |
| Volume MAPE <= 12% | Not measured | Pending model training |
| Congestion macro-F1 >= 0.80 | Not measured | Pending model training and labels |
| Accident ROC-AUC >= 0.75 | Not measured | Pending labeled accident-risk evaluation |
| ST-GNN volume RMSE beats best classical baseline | Not measured | Pending comparable test evaluation |

No benchmark values are reported until they are produced by an executed evaluation on the real dataset.
