PYTHON ?= python
PIP ?= pip
BACKEND_DIR = backend
FRONTEND_DIR = frontend

.PHONY: setup data train seed serve web test all

setup:
	@echo "Setting up Python and frontend dependencies"
	cd $(BACKEND_DIR) && $(PYTHON) -m pip install -r requirements.txt
	cd $(FRONTEND_DIR) && npm install

data:
	@echo "Preparing raw/interim/processed data folders"
	mkdir -p data/raw data/interim data/processed reports/figures models

train:
	@echo "Running pipeline and model training"
	cd $(BACKEND_DIR) && $(PYTHON) -m pipeline.run_all

seed:
	@echo "Loading source data and model outputs into the configured database"
	cd $(BACKEND_DIR) && $(PYTHON) -m app.db.seed

serve:
	@echo "Starting FastAPI server"
	cd $(BACKEND_DIR) && $(PYTHON) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

web:
	@echo "Starting frontend development server"
	cd $(FRONTEND_DIR) && npm run dev -- --host 0.0.0.0 --port 5173

test:
	@echo "Running backend tests"
	cd $(BACKEND_DIR) && $(PYTHON) -m pytest -q

all: setup data train seed
