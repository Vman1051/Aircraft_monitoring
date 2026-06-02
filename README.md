# Intelligent Aircraft Monitoring System

Backend prototype for an aircraft condition monitoring and predictive maintenance system.

The project stores aircraft, aggregates, flights, telemetry, failures, maintenance events, RUL analysis results and audit logs. It exposes FastAPI endpoints for dashboards, operational alerts, timelines, workflow actions and LLM-assisted explanations.

## Stack

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- GigaChat integration, optional
- NASA C-MAPSS FD001-style telemetry processing

## Project Structure

```text
src/
  api/routes/              FastAPI routers
  api/schemas/             Pydantic request/response schemas
  core/                    settings and GigaChat client
  database/                SQLAlchemy connection and ORM models
  ml/                      telemetry import and prediction logic
  services/                context builders, prompts, workflows, audit helpers
frontend/
  src/                     React/Vite operator dashboard
data/
  schema_*.sql             SQL schema helpers
  fill_*.sql               seed/fill scripts
scripts/
  smoke_test.py            quick backend smoke test
```

## Environment

Create `.env` in the project root:

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=aircraft_monitoring
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

APP_DEBUG=false

# Optional: required only for real GigaChat calls
GIGACHAT_API_KEY=
GIGACHAT_MODEL=GigaChat
GIGACHAT_SCOPE=GIGACHAT_API_PERS
GIGACHAT_VERIFY_SSL=true
```

If `GIGACHAT_API_KEY` is empty, LLM dry-run endpoints still work, but real explanation calls return `503`.

## Install

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run API

```powershell
uvicorn src.api.main:app --reload
```

Useful URLs:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/health
http://127.0.0.1:8000/api/system/status
```

## Run Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

The frontend reads the operational dashboard and alert details from the API.
Workflow actions are executed only after explicit confirmation in the frontend modal dialog.

## Smoke Test

Run a quick read-only/dry-run backend check:

```powershell
py -3 scripts/smoke_test.py
```

Optional response previews:

```powershell
py -3 scripts/smoke_test.py --show-body
```

The smoke test checks health, system status, core lists, analytics, operations dashboard, alerts, timeline, status actions, prediction dry-run and LLM dry-run. It discovers sample IDs from the current database, so it is not tied to hardcoded rows.

## Train FD001 ML Model

The system has a baseline RUL fallback, but can use a trained scikit-learn model when the artifact exists:

```powershell
py -3 -m src.ml.trainer
```

This reads FD001 telemetry from PostgreSQL, trains `sklearn_fd001_gradient_boosting`, saves `models/fd001_rul_model.joblib`, and prints MAE/RMSE/R2. The same training can be started through the API:

```text
POST /api/predictions/train-fd001
```

After the artifact is available, existing prediction endpoints automatically use the ML model and write `model_name=sklearn_fd001_gradient_boosting`, `model_version=0.2.0` to `analysis_results`. If the artifact is missing, prediction falls back to `baseline_fd001_cycle_trend`.

## Main API Areas

### System

```text
GET /api/system/status
```

Returns API status, database availability, table presence, row counts, latest RUL analysis time, latest audit time and GigaChat configuration status.

### Operations

```text
GET  /api/operations/summary
GET  /api/operations/dashboard
GET  /api/operations/alerts
GET  /api/operations/alerts/{source_table}/{source_id}
GET  /api/operations/timeline
POST /api/operations/actions/execute
```

This is the main frontend-facing area. It combines alerts, operational summary, event timeline, alert details and action execution.

Supported action types:

```text
update_failure_status
update_maintenance_status
```

### Analytics

```text
GET /api/analytics/summary
GET /api/analytics/problem-aggregates
GET /api/analytics/aircraft-health
GET /api/analytics/predictions/latest-summary
GET /api/analytics/predictions/latest-attention
```

### Predictions

```text
POST /api/predictions/train-fd001
POST /api/predictions/run-batch
GET  /api/aggregates/{aggregate_id}/prediction
POST /api/aggregates/{aggregate_id}/prediction
GET  /api/aggregates/{aggregate_id}/analysis-results
```

`GET /api/aggregates/{aggregate_id}/prediction` is a read-only preview and does not write to `analysis_results`.
Use `POST /api/aggregates/{aggregate_id}/prediction` to save one prediction. `run-batch` is dry-run by default unless `save=true` is passed.

### LLM

```text
GET  /api/llm/aggregates/{aggregate_id}/prompt
POST /api/llm/aggregates/{aggregate_id}/explain
GET  /api/llm/failures/{failure_id}/prompt
POST /api/llm/failures/{failure_id}/explain
GET  /api/llm/operations/alerts/{source_table}/{source_id}/prompt
POST /api/llm/operations/alerts/{source_table}/{source_id}/explain
```

Use `dry_run=true` in POST bodies to build prompts without calling GigaChat.

### Workflow And Audit

```text
GET   /api/failures/{failure_id}/status-actions
PATCH /api/failures/{failure_id}/status
GET   /api/maintenance/{maintenance_id}/status-actions
PATCH /api/maintenance/{maintenance_id}/status
GET   /api/audit
GET   /api/audit/{audit_id}
```

Status changes are recorded in `audit_logs` and appear in `/api/operations/timeline`.

## Database Tables

Current core tables:

```text
aircraft
aggregates
telemetry_records
flights
failure_events
maintenance_events
analysis_results
audit_logs
```

Schema helper files:

```text
data/schema_flights.sql
data/schema_analysis_results.sql
data/schema_audit_logs.sql
```

## Notes

- Real operational data should not be changed casually.
- Use `status-actions` or `operations/actions/execute` before changing failure or maintenance statuses.
- Completing a maintenance event requires a non-empty `result`; repeated completion does not overwrite `completed_date` unless a new date is explicitly provided.
- LLM responses are advisory and should not be treated as final airworthiness decisions.
- If PostgreSQL schema changes are needed, apply DDL deliberately and verify with `/api/system/status`.
