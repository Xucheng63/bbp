# xy_bbp — Boston Bioprocess Timeseries App

A minimal full‑stack solution to upload, store, and visualize fermentation run time‑series data.

## Features
- Upload CSV + select Pump1 (Glucose/Glycerol) and Pump2 (Base/Acid)
- Backend (FastAPI + SQLite via SQLAlchemy)
- Two tables: `run_client` and `run_time_series_data`
- REST endpoints: `POST /upload`, `GET /runs/{run_id}/data`
- Frontend (React + Vite + Plotly) renders multi‑trace timeseries
- CORS enabled, idempotent ingestion (re-upload replaces same run's data)
- Dockerized (backend & frontend) and `docker-compose` for one‑command run
- Lightweight tests for CSV transform

## Quickstart (no Docker)
### 1) Backend
```bash
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cd backend
uvicorn main:app --reload --port 8000
```

### 2) Frontend
```bash
cd frontend
npm install
npm run dev  # open http://localhost:5173
```
Set `VITE_API_BASE` in `frontend/.env` if your backend URL differs.

## Quickstart (with Docker)
```bash
docker compose up --build
```
- Frontend: http://localhost:5173
- Backend: http://localhost:8000/docs

## API
- `POST /upload` form-data: `file` (CSV), `pump1_choice` (Glucose|Glycerol), `pump2_choice` (Base|Acid)
- `GET /runs/{run_id}/data` → JSON of flattened timeseries

## Assumptions
- The CSV has a "Time Stamp" column and pairs of `<Param> Process value`, `<Param> Units` for Pump1, Pump2, pH, Temperature.
- The RunID and Client are derivable from the filename (e.g., `ClientDEF_R001002_Online_Report_BostonBioprocess.csv`). If missing, the first column header may repeat the filename and is parsed best‑effort.
- Units may be blank for some parameters (e.g., pH).

## Testing
```bash
pytest -q
```

## Notes on scalability and future work
- Switch SQLite → Postgres; add indexes on (`run_id`, `time`, `parameter`)
- Async streaming upload for very large CSVs; chunked parse (pandas + pyarrow)
- AuthN/Z (e.g., OAuth2), multi-tenant client separation, audit logs
- Incremental ingestion (upsert by (run_id, time, parameter))
- Pagination/windowing on `/runs/{run_id}/data` for long runs
- Add downsampling (e.g., aggregation, LTTB) for smoother plots
- CI/CD, container scan, and e2e tests (Playwright) under time constraints

— Built 2025-11-08T05:42:38.375697Z
