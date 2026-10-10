import os

import httpx
from dotenv import load_dotenv

load_dotenv()

AIRFLOW_URL = os.getenv("AIRFLOW_URL")


def get_token():
    resp = httpx.post(
        f"{AIRFLOW_URL}/auth/token",
        json={
            "username": os.getenv("AIRFLOW_USER"),
            "password": os.getenv("AIRFLOW_PASSWORD"),
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def get_latest_dag_run(dag_id):
    token = get_token()
    resp = httpx.get(
        f"{AIRFLOW_URL}/api/v2/dags/{dag_id}/dagRuns",
        params={"limit": 1, "order_by": "-run_after"},
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    resp.raise_for_status()
    runs = resp.json()["dag_runs"]
    return runs[0] if runs else None