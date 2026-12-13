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
- Accident-risk evaluation uses next-step accident counts with class-weighted training; its held-out ROC-AUC currently misses the target and is reported without adjustment.

## Environment and setup

```bash
make setup
make data
make train
make seed
make serve
make web
```

`make all` performs setup, data checks, model training/evaluation, and database seeding. Start the API and frontend in separate terminals with `make serve` and `make web`.

## Production deployment (Vercel + Render)

The frontend is deployed on Vercel and the FastAPI backend on Render. Create a Render Blueprint from this repository using `render.yaml`; it configures the API service and `/health` check. After the service is live:

1. In Vercel, add `VITE_API_BASE_URL` with the Render service URL, such as `https://flowcast-api.onrender.com`, then redeploy the frontend.
2. In Render, set `CORS_ORIGINS` to the exact Vercel site origin if it differs from `https://flow-cast-ai-4cpv.vercel.app`.

The frontend uses relative `/api` requests locally through Vite's proxy when `VITE_API_BASE_URL` is unset, and uses the configured backend URL in production.

## Assumptions
- The project is validated against the real Northline Corridor files now stored under `data/raw/` and the application resolves them from the workspace root rather than the backend folder.
- The default project root is the current workspace folder, and the pipeline expects the corridor CSVs to remain in the top-level `data/raw/` directory.
- Model evaluation uses chronological training data from January through March 2025 and a held-out May 2025 test window. The 15-minute API forecast is an explicitly marked interpolation from observed volume to the trained 30-minute forecast; 60-minute output is not available from the current single-step model.

## Known limitations
- Congestion macro-F1 and accident ROC-AUC do not meet the stated acceptance thresholds; measured values and test windows are in `reports/model_benchmark.md`.
- The 15-minute forecast is explicitly interpolated from the latest observation and trained 30-minute forecast; a 60-minute model head is not available.
- The prediction confidence display is cross-model spread, not a calibrated uncertainty interval.
- The dashboard implements the nine analytics views but not the Deck.gl command map. Local SQLite persistence is tested; PostgreSQL/TimescaleDB deployment is not.
- The implementation targets one corridor and batch processing rather than streaming ingestion.
