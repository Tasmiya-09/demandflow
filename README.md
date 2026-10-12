# DemandFlow

A demand-planning data platform built end to end: transactional data in PostgreSQL, an Airflow pipeline that validates it and loads it into ClickHouse for analytics, a FastAPI backend that serves both, and a React + TypeScript dashboard for planners.

## Architecture

```mermaid
flowchart LR
    PG[(PostgreSQL<br/>sales, products<br/>OLTP)] -->|extract| AF[Airflow DAG<br/>validate + quality checks]
    AF -->|load| CH[(ClickHouse<br/>sales_analytics<br/>OLAP)]
    API[FastAPI backend] -->|/sales, /filters| PG
    API -->|/analytics| CH
    API -->|/pipeline/status| AF
    UI[React + TypeScript dashboard] -->|JSON over HTTP| API
```

| Layer | Technology | Role |
|---|---|---|
| Source | PostgreSQL 18 | Row-level sales data (500k rows), indexed for recent-row lookups |
| Analytics | ClickHouse (Docker) | Columnar store for aggregations |
| Orchestration | Apache Airflow 3 (Docker Compose) | Extract, validate, quality-check, load |
| API | FastAPI, Pydantic, psycopg2, clickhouse-connect, httpx | One entry point over three systems |
| Frontend | React, TypeScript, Vite, Recharts | Pipeline status, regional chart, filtered sales table |

## Repository layout

```
dags/        Airflow pipeline
backend/     FastAPI app (main.py, db.py, airflow_client.py, config.py)
frontend/    React + TypeScript dashboard
sql/         Setup scripts (read-only API users)
```

## API endpoints

| Endpoint | Source | Returns |
|---|---|---|
| `GET /health` | — | Liveness check |
| `GET /sales?limit=&region=&product=` | PostgreSQL | Latest sales rows, filtered, max 100 |
| `GET /filters` | PostgreSQL | Distinct regions and products for the dropdowns |
| `GET /analytics/units-by-region?product=` | ClickHouse | Total units per region |
| `GET /pipeline/status` | Airflow REST API | Latest run state plus a freshness flag |

Interactive docs: `http://127.0.0.1:8000/docs`

## Running locally (Windows)

1. Start Docker Desktop. ClickHouse and Airflow restart automatically (`restart: always`).
2. PostgreSQL runs natively; create the read-only users from `sql/api_users.sql`.
3. Backend:
```powershell
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env    # then fill in real passwords
   uvicorn main:app --reload
```
4. Frontend:
```powershell
   cd frontend
   npm install
   npm run dev
```
5. Open `http://localhost:5173`.

## Design decisions

- **OLTP vs OLAP split.** Row lookups go to PostgreSQL; aggregations go to ClickHouse, which reads only the columns a query needs.
- **Least privilege everywhere.** The API uses read-only identities in all three systems: `api_reader` (PostgreSQL), `api_reader` (ClickHouse, SELECT only), and `api_viewer` (Airflow Viewer role). Write attempts are rejected by each system.
- **SQL injection prevention.** All user input is passed as query parameters (`%s` in PostgreSQL, `{name:Type}` in ClickHouse), never concatenated into SQL.
- **Bounded, validated input.** `limit` is capped at 100; invalid input returns 422 before any query runs.
- **Typed contracts on both sides.** Pydantic response models in the API mirror TypeScript interfaces in the frontend.
- **Fail-fast configuration.** `config.py` validates every required setting at startup and names any that are missing, without printing values.
- **Graceful degradation.** If Airflow is down, `/pipeline/status` returns 503 with a clear message; other endpoints keep working.
- **Freshness is separate from success.** A successful run from days ago is flagged `is_stale`, so planners don't trust old numbers.
- **Restricted CORS.** Only the dashboard's origin may read API responses in a browser.
- **Indexing.** A covering index on `(sale_date, region, product, units_sold)` supports the newest-first queries (see `performance_investigation.sql`).
- **Write-Audit-Publish pipeline.** Each run rebuilds a staging table in ClickHouse, audits it (row counts reconciled against the source, duplicate ids, invalid values), and atomically swaps it live with `EXCHANGE TABLES`. Reruns are idempotent and bad data never reaches the dashboard.
- **Reproducible synthetic data.** `sql/generate_sales.sql` uses seeded randomness with regional and product weights, growth, and quarter-end seasonality.

## Known limitations

These are documented deliberately and are next on the roadmap:

-## Known limitations

- The pipeline does a full refresh each run; at much larger scale it would switch to incremental loads by date range.
- The pipeline reads PostgreSQL as a superuser; it should use a dedicated read-only role.
- The API fetches a new Airflow token on every status request instead of caching it.
- No automated tests or CI yet.

## Roadmap

- Fix pipeline idempotency and backfill ClickHouse
- Regenerate realistic synthetic data (seeded random, uneven demand)
- Text-to-SQL assistant with retrieval over project documentation
- CI/CD with GitHub Actions
- Final UI/UX design pass