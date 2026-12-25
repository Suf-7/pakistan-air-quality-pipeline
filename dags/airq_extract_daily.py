"""Land the last seven days every morning.

The window overlaps on purpose: recent values can be revised after they are first published,
and a missed day is picked up by the next run. dbt keeps the newest version of each hour.
"""

from datetime import timedelta

import pendulum
from airflow.sdk import dag, get_current_context, task
from common import DEFAULT_ARGS, LANDING

DAYS = 7


@dag(
    schedule="0 2 * * *",  # 07:00 in Pakistan
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["airq"],
    doc_md=__doc__,
)
def airq_extract_daily():
    @task
    def extract(source: str) -> str:
        from airq.config import SOURCES
        from airq.landing import extract_window

        run_date = get_current_context()["dag_run"].run_after.date()
        path = extract_window(
            SOURCES[source], run_date - timedelta(days=DAYS), run_date - timedelta(days=1)
        )
        return path.name

    @task(outlets=[LANDING])
    def landing_updated(files: list[str]) -> None:
        print("Landed:", ", ".join(files))

    landing_updated(
        [extract.override(task_id=f"extract_{s}")(s) for s in ("air_quality", "weather")]
    )


airq_extract_daily()
