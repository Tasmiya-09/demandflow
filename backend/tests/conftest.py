import os

for name in [
    "PG_HOST", "PG_PORT", "PG_DB", "PG_USER", "PG_PASSWORD",
    "CH_HOST", "CH_PORT", "CH_USER", "CH_PASSWORD", "CH_DB",
    "AIRFLOW_URL", "AIRFLOW_USER", "AIRFLOW_PASSWORD",
]:
    os.environ.setdefault(name, "1" if name.endswith("PORT") else "test")