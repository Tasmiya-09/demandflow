from fastapi import FastAPI
from db import get_connection

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/sales")
def get_sales():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT sale_date, region, product, units_sold "
            "FROM sales ORDER BY sale_date DESC LIMIT %s",
            (10,),
        )
        rows = cur.fetchall()
        cur.close()
    finally:
        conn.close()

    return [
        {"sale_date": r[0], "region": r[1], "product": r[2], "units_sold": r[3]}
        for r in rows
    ]