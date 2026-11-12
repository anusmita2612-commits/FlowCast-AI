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
- The workspace started empty and the referenced raw CSV/DOCX inputs were not present in the attached folder. The project is scaffolded to the required layout and is ready for those files to be dropped into `data/raw/` and `docs/` when available.
- Assumption: the system will use a single-corridor graph and future training runs will consume the real Northline Corridor data once supplied.
- Verified baseline: the backend pipeline tests passed on Python 3.13 with 4 passing checks after the Phase 2 graph and dataset implementation.
