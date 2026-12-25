"""Settings shared by the DAGs."""

import os
from datetime import timedelta
from pathlib import Path

from airflow.sdk import Asset

HOME = Path(os.environ.get("AIRQ_HOME", Path(__file__).resolve().parents[1]))
# dbt lives in its own virtual environment because its dependencies clash with Airflow's.
DBT = f"cd {HOME}/dbt && {os.environ.get('AIRQ_DBT_BIN', 'dbt')}"

# Both extract DAGs update this asset, and the transform DAG runs whenever it changes.
LANDING = Asset("airq_landing")

DEFAULT_ARGS = {
    "owner": "airq",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "execution_timeout": timedelta(minutes=30),
}
