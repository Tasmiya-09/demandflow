from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime

def start_pipeline():
    print("Starting DemandFlow pipeline")

def finish_pipeline():
    print("DemandFlow pipeline finished")

with DAG(
    dag_id="demandflow_first_test",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
) as dag:

    task_start = PythonOperator(
        task_id="start_task",
        python_callable=start_pipeline,
    )

    task_finish = PythonOperator(
        task_id="finish_task",
        python_callable=finish_pipeline,
    )

    task_start >> task_finish
