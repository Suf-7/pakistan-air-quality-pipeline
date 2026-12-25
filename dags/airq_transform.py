"""Build and test the warehouse whenever new files land.

DuckDB allows one writer at a time, so this is the only DAG that writes to it and it never
runs twice at once.
"""

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag
from common import DBT, DEFAULT_ARGS, LANDING


@dag(
    schedule=[LANDING],
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["airq"],
    doc_md=__doc__,
)
def airq_transform():
    def dbt(task_id: str, command: str) -> BashOperator:
        return BashOperator(
            task_id=task_id, bash_command=f"{DBT} {command} --profiles-dir .", append_env=True
        )

    # `dbt build` tests each model before anything downstream of it is built.
    # Unit tests check the code, not the data, so they run in CI instead.
    (
        dbt("source_freshness", "source freshness")
        >> dbt("build_staging", "build --select cities staging")
        >> dbt("build_marts", "build --select intermediate marts --exclude-resource-type unit_test")
    )


airq_transform()
