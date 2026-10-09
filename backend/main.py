from datetime import date

from fastapi import FastAPI, Query
from pydantic import BaseModel

from db import get_clickhouse_client, get_connection

app = FastAPI()


class Sale(BaseModel):
    id: int
    sale_date: date
    region: str
    product: str
    units_sold: int


class RegionTotal(BaseModel):
    region: str
    total_units: int


@app.get("/health")
def health():
    return {"status": "ok"}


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