# DemandFlow

![CI](https://github.com/Tasmiya-09/demandflow/actions/workflows/ci.yml/badge.svg)

## What this is and why it exists

A car manufacturer sells across four regions and five models. Every day, thousands of sales records pile up in a transactional database. A demand planner needs to answer questions like "is North America keeping pace with last quarter?" or "should we build more Model Y units for China?" but raw transactional data isn't built for that. It's built for recording one sale at a time, not for summarizing millions of them.

**DemandFlow is the system that sits between raw sales data and the person who needs to act on it.** It moves data from a transactional database into an analytics-ready warehouse on a schedule, checks that the data wasn't corrupted or duplicated along the way, and then serves it through a dashboard and a plain-English question box so a planner never has to write SQL themselves.

**Who it's for:** a demand planner, operations analyst, or anyone who needs to answer "how are we doing" questions over sales data without knowing a query language, and who needs to trust that the numbers on screen are both current and correct.

**The use case, concretely:**
1. A planner opens the dashboard and sees at a glance whether this morning's data refresh succeeded, and whether the data is stale.
2. They filter the chart and table by region or product to spot a trend.
3. They type a question, "units sold in APAC last quarter," into the Ask box and get a number back in seconds, with the exact SQL shown so they can verify it rather than take it on faith.

Everything underneath that experience (the pipeline, the safety checks, the deployment) exists to make that simple moment trustworthy.

---

## How it's done, end to end

### Moving the data

Sales records live in **PostgreSQL**, which is good at storing one transaction at a time but slow at summarizing millions of them. So an **Apache Airflow** pipeline runs on a schedule, reads the PostgreSQL data in batches, and loads it into **ClickHouse**, a database built specifically for fast aggregation over large tables.

The naive way to do this, just appending new rows every run, causes a real problem: if the pipeline runs twice, the data gets counted twice. DemandFlow instead uses a pattern called **Write-Audit-Publish**: every run writes to a scratch copy of the table, runs six automated checks against it (do the row counts match the source, are there duplicate IDs, are there invalid values), and only if every check passes does it atomically swap the scratch copy in to replace the live table. If a check fails, the old data keeps serving and nothing breaks. This also makes the pipeline **idempotent**: running it once or ten times in a row gives the exact same result, which was verified by running it three times back to back and getting an identical row count each time.

### Serving the data

A **FastAPI** backend sits in front of both databases and is the only thing either the dashboard or the AI assistant talks to. It exposes plain endpoints for filtered sales, regional totals, and pipeline health, and it reports *freshness* separately from *success*: a pipeline run can succeed and still be two days old, and a planner needs to know that distinction, not just see a green checkmark.

A **React and TypeScript** dashboard calls that API: a pipeline-health badge, a region/product-filterable chart and table, and the Ask box. Every piece of shared state (which region or product is selected) lives in one place and flows down to both the chart and the table, so they can never show contradictory filters.

### Answering questions in plain English

The Ask box is the part that required the most iteration. The flow is:

1. The question is turned into a numeric vector (an **embedding**) and compared against a small set of written business definitions, what "NA" means, what counts as a "premium model," what "quarter-end" means, to pull in only the 3 most relevant ones.
2. Date phrases like "last month" or "last quarter" are **computed in plain Python code**, not left to the AI to guess, because a language model is unreliable at exact date arithmetic and doesn't know today's date.
3. A locally run language model (**Ollama**, no API cost, no data leaving the machine) writes one SQL query using that context.
4. The query is parsed and checked before it's allowed to run: it must be a single `SELECT`, touching only the one approved table, with a row limit and a time limit enforced by the database itself. This is **defense in depth**: four independent layers, so a mistake in any one of them doesn't expose the system.
5. The query runs against ClickHouse as a read-only user, and both the answer and the SQL are returned to the user.

This was tested, not just built: a 16-question evaluation set (10 easy, 6 requiring business context) measured accuracy by comparing actual query results, not just whether the SQL looked plausible. The first version of adding business context actually made results worse: the model got distracted by irrelevant text and started filtering on dates it shouldn't have, and diagnosing that led to the fixes described below.

### Everything underneath

The whole stack is tested with **pytest** and checked automatically by **GitHub Actions** on every push, so a mistake is caught before it reaches anyone. It's packaged into **Docker** containers (the backend as a non-root user, the frontend as a tiny static build served by nginx) and deployed to **Kubernetes**, which keeps two copies of the backend running at all times and automatically replaces one if it crashes. This was verified by deliberately deleting a running pod and watching Kubernetes bring a replacement online within seconds while the dashboard kept working the whole time.

A second analytics output, **Apache Iceberg**, demonstrates how the same data could be exported to an open, engine-independent table format with full version history, useful if the data needed to be read by tools other than ClickHouse later.

---

## Results, measured

| Area | Result |
|---|---|
| Data realism | Replaced a cyclic generator (99.6% repeated rows) with a seeded, realistic one. 2,006 to 272,871 distinct records |
| Pipeline | 502,000 rows per run, 6 automated checks, identical row count across 3 repeated runs |
| Query speed | 29% faster aggregation after adding a covering index |
| Text-to-SQL accuracy | 62% to 88% on a 16-question evaluation set, after fixing a regression caused by naive prompt design |
| SQL safety | 10/10 adversarial queries blocked, 2/2 legitimate queries still allowed |
| Iceberg | 502,000 rows across 3 snapshots, totals reconciled exactly against the source |
| CI | 20 automated tests plus a frontend build check on every push |
| Kubernetes | 2 backend replicas, self-healing confirmed by deleting a live pod |

---

## Architecture

```mermaid
flowchart LR
    PG[(PostgreSQL sales, products)] -->|extract in batches| AF[Airflow write, audit, publish]
    AF -->|atomic swap| CH[(ClickHouse analytics)]
    CH -->|export| IB[(Apache Iceberg)]
    API[FastAPI] --> PG
    API --> CH
    API -->|run status| AF
    API -->|question| LLM[Ollama local LLM]
    UI[React dashboard] -->|JSON| API
```

| Layer | Technology |
|---|---|
| Transactional source | PostgreSQL 18 |
| Analytics store | ClickHouse |
| Orchestration | Apache Airflow 3 |
| Open table format | Apache Iceberg |
| API | FastAPI, Pydantic |
| AI | Ollama, sqlglot |
| Frontend | React, TypeScript, Vite, Recharts |
| Delivery | pytest, GitHub Actions, Docker, Kubernetes |

## Screenshots

![Dashboard](docs/images/dashboard.png)
![Ask DemandFlow answer](docs/images/ask-answer.png)
![Blocked query](docs/images/ask-blocked.png)
![Airflow pipeline](docs/images/airflow-pipeline.png)
![Audit log](docs/images/audit-log.png)
![Evaluation results](docs/images/eval-results.png)
![CI passing](docs/images/ci-passing.png)
![Kubernetes pods](docs/images/kubernetes-pods.png)

## Running it yourself

```powershell
# Database: generate data and create roles
# run sql/generate_sales.sql, then sql/api_users.sql (fill in passwords first)

# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env    # fill in real values
uvicorn main:app --reload

# Frontend, separate terminal
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

**On Kubernetes:**
```powershell
docker build -t demandflow-api ./backend
docker build -t demandflow-web ./frontend
kubectl create secret generic demandflow-api-env --from-env-file=backend/.env
kubectl apply -f k8s/
```
Open `http://localhost:3000`.

## Repository layout

```
dags/        Airflow write-audit-publish pipeline
backend/     FastAPI app, text-to-SQL, RAG, SQL guard, Iceberg export, tests
frontend/    React + TypeScript dashboard
sql/         Data generator and read-only role setup
k8s/         Kubernetes manifests
.github/     CI workflow
```

## Known limitations

- Full refresh per pipeline run. Incremental loads would be needed at larger scale.
- The 16-question evaluation set is small and was used during tuning. A held-out set would give a more reliable accuracy number.
- Kubernetes runs on a single local node with locally built images. Production would need a registry, multiple nodes, and encrypted secrets.
- The API requests a new Airflow token on every status check instead of caching it.