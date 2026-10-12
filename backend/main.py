import time
from datetime import date, datetime, timezone
from typing import Any

import httpx
from clickhouse_connect.driver.exceptions import DatabaseError
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from airflow_client import get_latest_dag_run
from config import settings
from db import get_clickhouse_client, get_connection
from sql_guard import UnsafeQueryError
from text_to_sql import ask

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings["CORS_ORIGINS"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

PIPELINE_DAG_ID = "demandflow_pipeline"
STALE_AFTER_HOURS = 24


class Sale(BaseModel):
    id: int
    sale_date: date
    region: str
    product: str
    units_sold: int


class RegionTotal(BaseModel):
    region: str
    total_units: int


class PipelineStatus(BaseModel):
    dag_id: str
    state: str | None
    run_type: str | None
    start_date: datetime | None
    end_date: datetime | None
    duration_seconds: float | None
    hours_since_last_run: float | None
    is_stale: bool


class FilterOptions(BaseModel):
    regions: list[str]
    products: list[str]


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=300)


class AskResponse(BaseModel):
    question: str
    sql: str
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    elapsed_seconds: float


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/filters", response_model=FilterOptions)
def filter_options():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT region FROM sales ORDER BY region")
        regions = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT DISTINCT product FROM sales ORDER BY product")
        products = [r[0] for r in cur.fetchall()]
        cur.close()
    finally:
        conn.close()

    return {"regions": regions, "products": products}


@app.get("/sales", response_model=list[Sale])
def get_sales(
    limit: int = Query(10, ge=1, le=100),
    region: str | None = None,
    product: str | None = None,
):
    sql = "SELECT id, sale_date, region, product, units_sold FROM sales"
    conditions = []
    params = []

    if region:
        conditions.append("region = %s")
        params.append(region)
    if product:
        conditions.append("product = %s")
        params.append(product)

    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    sql += " ORDER BY sale_date DESC, id DESC LIMIT %s"
    params.append(limit)

    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
    finally:
        conn.close()

    return [
        {"id": r[0], "sale_date": r[1], "region": r[2],
         "product": r[3], "units_sold": r[4]}
        for r in rows
    ]


@app.get("/analytics/units-by-region", response_model=list[RegionTotal])
def units_by_region(product: str | None = None):
    sql = "SELECT region, sum(units_sold) AS total_units FROM sales_analytics"
    params = {}

    if product:
        sql += " WHERE product = {product:String}"
        params["product"] = product

    sql += " GROUP BY region ORDER BY total_units DESC"

    client = get_clickhouse_client()
    try:
        result = client.query(sql, parameters=params)
        rows = result.result_rows
    finally:
        client.close()

    return [{"region": r[0], "total_units": r[1]} for r in rows]


@app.get("/pipeline/status", response_model=PipelineStatus)
def pipeline_status():
    try:
        run = get_latest_dag_run(PIPELINE_DAG_ID)
    except httpx.HTTPError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Airflow unavailable ({type(e).__name__})",
        )

    if run is None:
        return {
            "dag_id": PIPELINE_DAG_ID, "state": None, "run_type": None,
            "start_date": None, "end_date": None, "duration_seconds": None,
            "hours_since_last_run": None, "is_stale": True,
        }

    hours = None
    if run.get("end_date"):
        end_dt = datetime.fromisoformat(run["end_date"])
        hours = round((datetime.now(timezone.utc) - end_dt).total_seconds() / 3600, 1)

    return {
        "dag_id": run["dag_id"],
        "state": run.get("state"),
        "run_type": run.get("run_type"),
        "start_date": run.get("start_date"),
        "end_date": run.get("end_date"),
        "duration_seconds": run.get("duration"),
        "hours_since_last_run": hours,
        "is_stale": hours is None or hours > STALE_AFTER_HOURS,
    }


@app.post("/ask", response_model=AskResponse)
def ask_question(req: AskRequest):
    start = time.perf_counter()
    try:
        sql, columns, rows = ask(req.question)
    except UnsafeQueryError as e:
        raise HTTPException(status_code=400, detail=f"Blocked by safety rules: {e}")
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Language model unavailable. Is Ollama running?")
    except DatabaseError:
        raise HTTPException(status_code=422, detail="Couldn't answer that question. Try rephrasing it.")

    return {
        "question": req.question,
        "sql": sql,
        "columns": list(columns),
        "rows": [list(r) for r in rows],
        "row_count": len(rows),
        "elapsed_seconds": round(time.perf_counter() - start, 1),
    }