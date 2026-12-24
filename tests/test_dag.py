"""Tes struktur DAG. Hanya jalan di venv Airflow (WSL); di Windows di-skip."""
import re
from pathlib import Path

import pytest

pytest.importorskip("airflow")
from airflow.models import DagBag  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DAG_FILE = REPO / "dags" / "wni_news_daily.py"


@pytest.fixture(scope="module")
def bag():
    return DagBag(dag_folder=str(REPO / "dags"))


@pytest.fixture(scope="module")
def dag(bag):
    return bag.dags["wni_news_daily"]  # get_dag() butuh database metadata; dict cukup untuk tes


def test_dag_tanpa_import_error(bag):
    assert bag.import_errors == {}


def test_urutan_task(dag):
    order = ["crawl", "clean", "cluster", "quality_check", "load", "log_run"]
    for up, down in zip(order, order[1:]):
        # Task juga bergantung pada XCom `crawl` (folder kerja), jadi cukup cek rantainya.
        assert up in dag.get_task(down).upstream_task_ids


def test_retry_dan_jadwal(dag):
    assert dag.default_args["retries"] == 2
    assert dag.catchup is False
    assert dag.schedule == "0 7 * * *"
    assert str(dag.timetable.timezone) == "Asia/Jakarta"


def test_log_run_all_done(dag):
    assert dag.get_task("log_run").trigger_rule == "all_done"


def test_tidak_pakai_ds():
    # Trigger manual di Airflow 3 bisa tanpa logical_date; DAG tidak boleh bergantung padanya.
    src = DAG_FILE.read_text(encoding="utf-8")
    assert not re.search(r"\b(ds|logical_date|data_interval_\w+)\b", src)
