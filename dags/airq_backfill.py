"""Load any date range, by default the full history since August 2022.

The range is split into 90-day windows and each window becomes one mapped task, so a failed
window can be retried on its own.
"""

from datetime import UTC, date, datetime, timedelta

import pendulum
from airflow.sdk import Param, dag, get_current_context, task
from common import DEFAULT_ARGS, LANDING

from airq.config import FIRST_DATE


@dag(
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["airq"],
    doc_md=__doc__,
    params={
        "start": Param(FIRST_DATE.isoformat(), type="string", format="date"),
        "end": Param(
            None, type=["null", "string"], format="date", description="Yesterday if empty"
        ),
    },
)
def airq_backfill():
    @task
    def plan() -> list[dict]:
        from airq.config import SOURCES
        from airq.landing import windows

        params = get_current_context()["params"]
        start = date.fromisoformat(params["start"])
        yesterday = datetime.now(UTC).date() - timedelta(days=1)
        end = date.fromisoformat(params["end"]) if params["end"] else yesterday
        return [
            {"source": source, "start": a.isoformat(), "end": b.isoformat()}
            for source in SOURCES
            for a, b in windows(start, end)
        ]

    # Two at a time keeps the run inside Open-Meteo's free rate limit.
    @task(max_active_tis_per_dag=2, map_index_template="{{ task.op_kwargs['source'] }}")
    def extract(source: str, start: str, end: str) -> str:
        from airq.config import SOURCES
        from airq.landing import extract_window

        path = extract_window(SOURCES[source], date.fromisoformat(start), date.fromisoformat(end))
        return path.name

    @task(outlets=[LANDING])
    def landing_updated(files: list[str]) -> None:
        print(f"Landed {len(list(files))} files")

    landing_updated(extract.expand_kwargs(plan()))


airq_backfill()
