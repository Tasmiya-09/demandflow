from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime
import psycopg2
import clickhouse_connect
import os

def extract_from_postgres():
    conn = psycopg2.connect(
        host="host.docker.internal",
        port=5432,
        dbname="demandflow",
        user="postgres",
        password=os.environ["POSTGRES_PASSWORD"]
    )
    cur = conn.cursor()
    cur.execute("SELECT sale_date, region, product, units_sold FROM sales;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    print(f"Extracted {len(rows)} rows from Postgres")
    return rows

def validate_data(ti):
    rows = ti.xcom_pull(task_ids="extract_task")
    valid_rows = []
    for row in rows:
        sale_date, region, product, units_sold = row
        if region is None or product is None or units_sold is None or units_sold <= 0:
            raise ValueError(f"Invalid row found: {row}")
        valid_rows.append(row)
    print(f"Validated {len(valid_rows)} rows, all passed")
    return valid_rows

def check_data_quality(ti):
    rows = ti.xcom_pull(task_ids="validate_task")

    seen = set()
    duplicates = []
    for row in rows:
        if row in seen:
            duplicates.append(row)
        seen.add(row)

    if duplicates:
        raise ValueError(f"Found {len(duplicates)} duplicate row(s): {duplicates}")

    print(f"Quality check passed: {len(rows)} rows, no duplicates found")
    return rows

def load_to_clickhouse(ti):
    rows = ti.xcom_pull(task_ids="quality_task")
    client = clickhouse_connect.get_client(
        host="host.docker.internal",
        port=8123,
        username="airflow_user",
        password=os.environ["CLICKHOUSE_PASSWORD"]
    )
    client.insert(
        "demandflow_analytics.sales_analytics",
        rows,
        column_names=["sale_date", "region", "product", "units_sold"]
    )
    print(f"Loaded {len(rows)} rows into ClickHouse")

with DAG(
    dag_id="demandflow_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
) as dag:

    extract_task = PythonOperator(
        task_id="extract_task",
        python_callable=extract_from_postgres,
    )

    validate_task = PythonOperator(
        task_id="validate_task",
        python_callable=validate_data,
    )

    quality_task = PythonOperator(
        task_id="quality_task",
        python_callable=check_data_quality,
    )

    load_task = PythonOperator(
        task_id="load_task",
        python_callable=load_to_clickhouse,
    )

    extract_task >> validate_task >> quality_task >> load_task
