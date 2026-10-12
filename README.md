# DemandFlow

![CI](https://github.com/Tasmiya-09/demandflow/actions/workflows/ci.yml/badge.svg)

An end-to-end demand-planning data platform: transactional data in PostgreSQL, an Airflow pipeline that audits it and publishes it to ClickHouse, a FastAPI backend over all three systems, a React + TypeScript dashboard, and a natural-language assistant that turns questions into safe SQL. Tested in CI, containerized, and deployed to Kubernetes.

## Results

| Area | Result |
|---|---|
| Data variety | 2,006 → 272,871 distinct records (136×) after replacing a cyclic generator with seeded, realistic data |
| Pipeline | 502,000 rows per run, 6 automated audit checks, idempotent across repeated runs |
| Query performance | 29% faster aggregation with a covering index |
| Text-to-SQL accuracy | 62% → 88% on a 16-question evaluation set after adding RAG |
| SQL safety | 10/10 unsafe queries blocked |
| Iceberg | 502,000 rows across 3 snapshots, reconciled exactly with the source |
| CI | 20 tests plus a frontend type-check on every push |
| Kubernetes | 2 API replicas with health probes; self-healing verified by deleting a pod |

## Architecture

```mermaid
flowchart LR
    PG[(PostgreSQL<br/>sales, products)] -->|extract| AF[Airflow<br/>write · audit · publish]
    AF -->|atomic swap| CH[(ClickHouse<br/>sales_analytics)]
    CH -->|export| IB[(Apache Iceberg<br/>snapshots)]
    API[FastAPI] --> PG
    API --> CH
    API -->|run status| AF
    API -->|text-to-SQL + RAG| LLM[Ollama<br/>local LLM + embeddings]
    UI[React + TypeScript dashboard] -->|JSON| API
    K8S{{Kubernetes}} -.runs.- API
    K8S -.runs.- UI
```

| Layer | Technology |
|---|---|
| Source | PostgreSQL 18 (500K+ rows) |
| Analytics | ClickHouse |
| Orchestration | Apache Airflow 3 |
| Table format | Apache Iceberg (PyIceberg) |
| API | FastAPI, Pydantic, psycopg2, clickhouse-connect, httpx |
| AI | Ollama (`qwen2.5-coder:7b`, `nomic-embed-text`), sqlglot |
| Frontend | React, TypeScript, Vite, Recharts |
| Delivery | pytest, GitHub Actions, Docker, Kubernetes |

## Repository layout

```
dags/        Airflow write-audit-publish pipeline
backend/     FastAPI app, text-to-SQL, RAG, SQL guard, Iceberg export, tests
frontend/    React + TypeScript dashboard
sql/         Data generator and read-only role setup
k8s/         Kubernetes deployments and services
.github/     CI workflow
```

## API

| Endpoint | Source | Returns |
|---|---|---|
| `GET /health` | — | Liveness check (used by Kubernetes probes) |
| `GET /sales` | PostgreSQL | Latest sales, filterable by region and product |
| `GET /filters` | PostgreSQL | Region and product options |
| `GET /analytics/units-by-region` | ClickHouse | Units per region |
| `GET /pipeline/status` | Airflow | Last run state plus a freshness flag |
| `POST /ask` | Ollama + ClickHouse | Answer to a natural-language question, with the SQL used |

Interactive docs: `http://127.0.0.1:8000/docs`

## Ask DemandFlow: text-to-SQL

1. **Retrieve:** the question is embedded and matched against business definitions in `backend/knowledge.md` (region abbreviations, product segments, quarter-end) by cosine similarity.
2. **Ground dates in code:** "last month" and "last quarter" are calculated in Python and passed as exact ranges, so the model never does date arithmetic.
3. **Generate:** a local LLM writes one ClickHouse query.
4. **Guard:** sqlglot parses the query and allows only a single SELECT on `sales_analytics`, adds a row limit, and ClickHouse enforces time and row limits on top.
5. **Run** as a read-only user, and return the rows plus the SQL for transparency.

Evaluation (`backend/eval_text_to_sql.py`) compares the result sets of generated and reference SQL. The first version of RAG lowered accuracy from 62% to 56% (the model filtered on today's date and was misled by irrelevant context); computing dates in code and tightening the definitions raised it to 88%.

## Running locally (Windows)

1. Start Docker Desktop (ClickHouse and Airflow restart automatically) and Ollama.
2. Create the read-only roles from `sql/api_users.sql` and the data from `sql/generate_sales.sql`.
3. Backend:
```powershell
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env    # fill in real passwords
   uvicorn main:app --reload
```
4. Frontend:
```powershell
   cd frontend
   npm install
   npm run dev
```
5. Open `http://localhost:5173`.

## Running on Kubernetes (Docker Desktop)

```powershell
docker build -t demandflow-api ./backend
docker build -t demandflow-web ./frontend
kubectl create secret generic demandflow-api-env --from-env-file=backend/.env
kubectl apply -f k8s/
```

Open `http://localhost:3000`.

## Tests

```powershell
cd backend
pytest -v
```

GitHub Actions runs these tests and the frontend build on every push.

## Design decisions

- **OLTP vs OLAP.** Row lookups use PostgreSQL; aggregations use ClickHouse, sorted by `(product, region, sale_date)` to match query filters.
- **Write-Audit-Publish.** Each run rebuilds a staging table, checks it (counts reconciled against the source, duplicate IDs, invalid values), and swaps it live atomically with `EXCHANGE TABLES`. Reruns are idempotent and bad data never reaches the dashboard.
- **Least privilege everywhere.** Every service uses its own read-only identity: `api_reader` and `etl_reader` in PostgreSQL, `api_reader` in ClickHouse, `api_viewer` in Airflow. The superuser is not used by any service. Containers run as non-root.
- **Defense in depth for AI-generated SQL.** Parser validation, a table allowlist, enforced limits, and a read-only database user; each layer works even if another fails.
- **Freshness separate from success.** A successful run from days ago is flagged as stale.
- **Fail-fast configuration.** Missing settings stop the API at startup with the variable names, never the values.
- **Graceful degradation.** If Airflow or the LLM is unavailable, those features return a clear 503 while the rest keeps working.
- **Provider-agnostic LLM client.** Switching from the local model to a hosted one is a configuration change.

## Known limitations

- The pipeline does a full refresh each run; at larger scale it would load incrementally by date range.
- The evaluation set is small (16 questions) and was used during tuning; a held-out set would give a more reliable accuracy figure.
- Kubernetes uses locally built images and a single-node cluster; production would use an image registry, multiple nodes, and encrypted secrets.
- The API requests a new Airflow token on each status call instead of caching it.

## Roadmap

- Held-out evaluation set for text-to-SQL
- UI and UX design pass on the dashboard