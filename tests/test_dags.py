"""DAG checks. They are skipped where Airflow is not installed (it does not run on Windows)."""

from pathlib import Path

import pytest

pytest.importorskip("airflow.sdk")

from airflow.dag_processing.dagbag import DagBag  # noqa: E402

DAGS = Path(__file__).resolve().parents[1] / "dags"


@pytest.fixture(scope="module")
def bag():
    return DagBag(dag_folder=str(DAGS))


def test_dags_import_without_errors(bag):
    assert bag.import_errors == {}
    assert set(bag.dags) == {"airq_extract_daily", "airq_backfill", "airq_transform"}


def test_only_the_transform_dag_runs_dbt_and_never_twice(bag):
    uses_dbt = {
        dag_id
        for dag_id, dag in bag.dags.items()
        if any("dbt" in getattr(t, "bash_command", "") for t in dag.tasks)
    }
    assert uses_dbt == {"airq_transform"}
    assert bag.dags["airq_transform"].max_active_runs == 1


@pytest.mark.parametrize("dag_id", ["airq_extract_daily", "airq_backfill"])
def test_extract_dags_announce_new_files(bag, dag_id):
    outlets = [o.name for t in bag.dags[dag_id].tasks for o in t.outlets]
    assert outlets == ["airq_landing"]
