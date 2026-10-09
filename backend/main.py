from datetime import date

from fastapi import FastAPI, Query
from pydantic import BaseModel

from db import get_connection

app = FastAPI()


class Sale(BaseModel):
    id: int
    sale_date: date
    region: str
    product: str
    units_sold: int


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