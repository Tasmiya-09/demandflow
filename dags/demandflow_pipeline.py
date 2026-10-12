from datetime import datetime
import logging
import os

import clickhouse_connect
import psycopg2
from airflow import DAG
from airflow.operators.python import PythonOperator

log = logging.getLogger(__name__)

LIVE_TABLE = "demandflow_analytics.sales_analytics"
STAGING_TABLE = "demandflow_analytics.sales_analytics_staging"
BATCH_SIZE = 50_000
COLUMNS = ["id", "sale_date", "region", "product", "units_sold"]


def get_pg_conn():
    return psycopg2.connect(
        host="host.docker.internal",
        port=5432,
        dbname="demandflow",
        user=os.environ["ETL_PG_USER"],
        password=os.environ["ETL_PG_PASSWORD"],
    )


def get_ch_client():
    return clickhouse_connect.get_client(
        host="host.docker.internal",
        port=8123,
        username="airflow_user",
        password=os.environ["CLICKHOUSE_PASSWORD"],
    )


def write_staging():
    """WRITE: rebuild the staging table from scratch and stream Postgres into it."""
    ch = get_ch_client()
    ch.command(f"DROP TABLE IF EXISTS {STAGING_TABLE}")
    ch.command(f"""
        CREATE TABLE {STAGING_TABLE} (
            id         UInt64,
            sale_date  Date,
            region     LowCardinality(String),
            product    LowCardinality(String),
            units_sold UInt32
        )
        ENGINE = MergeTree
        ORDER BY (product, region, sale_date, id)
    """)

    pg = get_pg_conn()
    total = 0
    try:
        with pg.cursor(name="sales_extract") as cur:
            cur.itersize = BATCH_SIZE
            cur.execute(
                "SELECT id, sale_date, region, product, units_sold FROM sales ORDER BY id"
            )
            while True:
                batch = cur.fetchmany(BATCH_SIZE)
                if not batch:
                    break
                ch.insert(STAGING_TABLE, batch, column_names=COLUMNS)
                total += len(batch)
                log.info("Loaded %s rows into staging", total)
    finally:
        pg.close()

    log.info("Write complete: %s rows staged", total)
    return total


def audit_staging(ti):
    """AUDIT: check the staged data before it can go live."""
    written = ti.xcom_pull(task_ids="write_staging")
    ch = get_ch_client()

    staged = ch.query(f"SELECT count() FROM {STAGING_TABLE}").result_rows[0][0]
    duplicate_ids = ch.query(
        f"SELECT count() - uniqExact(id) FROM {STAGING_TABLE}"
    ).result_rows[0][0]
    invalid_staged = ch.query(
        f"SELECT countIf(region = '' OR product = '' OR units_sold = 0) FROM {STAGING_TABLE}"
    ).result_rows[0][0]

    pg = get_pg_conn()
    try:
        with pg.cursor() as cur:
            cur.execute("SELECT count(*) FROM sales")
            source_rows = cur.fetchone()[0]
            cur.execute(
                "SELECT count(*) FROM sales "
                "WHERE region IS NULL OR product IS NULL OR units_sold IS NULL OR units_sold <= 0"
            )
            invalid_source = cur.fetchone()[0]
    finally:
        pg.close()

    checks = {
        "staging is not empty": staged > 0,
        "staged rows match rows written": staged == written,
        "staged rows match source rows": staged == source_rows,
        "no duplicate ids": duplicate_ids == 0,
        "no invalid rows in source": invalid_source == 0,
        "no invalid rows in staging": invalid_staged == 0,
    }

    for name, passed in checks.items():
        log.info("[%s] %s", "PASS" if passed else "FAIL", name)

    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise ValueError(f"Audit failed, not publishing: {', '.join(failed)}")

    log.info("Audit passed: %s rows ready to publish", staged)
    return staged


def publish():
    """PUBLISH: atomically swap staging and live."""
    ch = get_ch_client()
    ch.command(f"EXCHANGE TABLES {STAGING_TABLE} AND {LIVE_TABLE}")
    log.info("Published: staging is now live")


with DAG(
    dag_id="demandflow_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
) as dag:

    write_task = PythonOperator(
        task_id="write_staging",
        python_callable=write_staging,
    )

    audit_task = PythonOperator(
        task_id="audit_staging",
        python_callable=audit_staging,
    )

    publish_task = PythonOperator(
        task_id="publish",
        python_callable=publish,
    )

    write_task >> audit_task >> publish_task
