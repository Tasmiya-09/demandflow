from datetime import date, datetime, timezone

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from airflow_client import get_latest_dag_run
from db import get_clickhouse_client, get_connection
from config import settings

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings["CORS_ORIGINS"],
    allow_methods=["GET"],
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


class FilterOptions(BaseModel):  # NEW
    regions: list[str]           # NEW
    products: list[str]          # NEW


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/filters", response_model=FilterOptions)  # NEW
def filter_options():                                # NEW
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