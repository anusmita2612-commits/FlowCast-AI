# FlowCast

FlowCast is a predictive traffic analytics platform for municipal operations teams. It combines graph-based traffic forecasting, incident-risk prediction, and prescriptive alerting for a corridor-level operations dashboard.

## Architecture summary

```mermaid
flowchart LR
    A[Traffic + weather + calendar data] --> B[Pipeline / cleaning / feature engineering]
    B --> C[Graph builder + time-series datasets]
    C --> D[Classical ML + LSTM + ST-GNN]
    D --> E[Alert + recommendation engine]
    E --> F[FastAPI backend]
    F --> G[React dashboard]
    G --> H[Ops decisions]
```

## Key decisions
- Architecture follows the brief: FastAPI + Postgres/Timescale + React + Deck.gl.
- ST-GNN is the primary model; classical baselines remain benchmark references.
- The 15-minute horizon is interpolated from the 30-minute forecast and labelled as `interpolated: true` wherever exposed by the API or UI.
- Graph edges are built from spatial neighbourhoods and directed through a deterministic heuristic documented in `config.yaml`.
- Accident-risk modelling uses speed-decay, occupancy, rainfall, visibility and roadwork indicators with focal loss.

## Environment and setup

```bash
make setup
make data
make train
make serve
make web
```

## Assumptions
- The project is validated against the real Northline Corridor files now stored under `data/raw/` and the application resolves them from the workspace root rather than the backend folder.
- The default project root is the current workspace folder, and the pipeline expects the corridor CSVs to remain in the top-level `data/raw/` directory.

## Known limitations
- No real topology or lane-level crash data is available in the current workspace.
- The implementation is structured around a single corridor and batch processing rather than streaming ingestion.
- The 15-minute forecasts are interpolation-based by design.
