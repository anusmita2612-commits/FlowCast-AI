# FlowCast Plan

## Phase checklist
- [x] Phase 0 – repo scaffolding and environment
- [x] Phase 1 – data ingestion, cleaning, feature engineering and quality reporting
- [x] Phase 2 – graph and dataset construction
- [ ] Phase 3 – classical, LSTM and ST-GNN model training
- [ ] Phase 4 – alert and recommendation engine
- [ ] Phase 5 – FastAPI backend and database integration
- [ ] Phase 6 – React + Deck.gl analytics dashboard
- [ ] Phase 7 – packaging, acceptance checks, documentation

## Notes
- The project uses the real Northline Corridor CSV files in `data/raw/`; a single-corridor graph is the current scope.
- Verified: Python 3.13 backend suite passes 7 tests; FastAPI smoke checks returned 200 for summary, alerts, segments, predictions, and model status.
- Verified: frontend production build succeeds and the dashboard smoke test passes. The current UI includes live summary metrics and alerts, not all nine required PRD views.
- Real data summary: 25 roads, 174,077 usable samples, mean volume 430.63, mean speed 42.41; the latest snapshot has 0 alert roads.
- Not complete: benchmark model training and acceptance metrics; persisted database ingestion and alert lifecycle; recommendations API; remaining PRD views; full packaging acceptance.

## Acceptance status
- [ ] Volume MAPE <= 12% – not measured; no trained forecast benchmark is available.
- [ ] Congestion macro-F1 >= 0.80 – not measured.
- [ ] Accident ROC-AUC >= 0.75 – not measured; no trained accident-risk model or labeled evaluation is available.
- [ ] ST-GNN beats the best classical baseline on test RMSE – not measured; training/evaluation pipeline is incomplete.
- [ ] All nine analytics views use real API data – not met; only summary metrics and alerts are implemented in the current dashboard.
- [ ] Database persistence and alert lifecycle – not met; seed currently reports dataset counts without inserting records.
- [x] Backend tests – 7 passed under Python 3.13.
- [x] Frontend build and smoke test – passed; 1 test passed.
