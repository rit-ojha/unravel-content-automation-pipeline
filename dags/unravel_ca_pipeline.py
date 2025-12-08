"""Airflow DAG definition for content automation pipeline."""

from airflow import DAG
from datetime import datetime, timedelta
from airflow.providers.standard.operators.python import (
    PythonOperator,
    ShortCircuitOperator,
)
import tasks.pipeline_tasks as pt
from utils.constants import EMAIL_ON_FAILURE

default_args = {
    "owner": "airflow",
    "start_date": datetime(2025, 12, 1),
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
    "email": EMAIL_ON_FAILURE,
    "email_on_failure": True,
    "tags": ["unravel"],
    "catchup": False,
}

with DAG(dag_id="UNRAVEL_CA_PIPELINE", default_args=default_args) as dag:

    check_files_in_source = ShortCircuitOperator(
        task_id="check_files_in_source", python_callable=pt.check_files_in_source
    )

    extract_metadata = PythonOperator(
        task_id="extract_metadata", python_callable=pt.extract_metadata
    )

    migrate_files = PythonOperator(
        task_id="migrate_files", python_callable=pt.migrate_files
    )

    cleanup_task = PythonOperator(
        task_id="cleanup_task", python_callable=pt.cleanup_task
    )

    (
        check_files_in_source
        >> extract_metadata
        >> migrate_files
        >> cleanup_task
    )
