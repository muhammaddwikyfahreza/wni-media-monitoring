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


class FakeTI:
    def __init__(self, xcoms=None):
        self.xcoms, self.pushed = xcoms or {}, {}

    def xcom_push(self, key, value):
        self.pushed[key] = value

    def xcom_pull(self, task_ids=None, key="return_value"):
        return self.xcoms.get((task_ids, key))


def _articles(urls, titles):
    import pandas as pd
    n = len(urls)
    return pd.DataFrame({"title": titles, "media": ["Kompas.com"] * n,
                         "published_at": ["2026-12-20"] * n, "url": urls, "text": [None] * n})


def test_clean_buang_url_dobel(dag, tmp_path):
    # Judul beda, link sama: kalau lolos, quality_check gagal setiap hari selama item ada di RSS.
    import pandas as pd
    _articles(["https://a", "https://a"], ["WNI jadi tentara bayaran Rusia",
              "WNI direkrut tentara bayaran Rusia"]).to_csv(tmp_path / "raw.csv", index=False)
    n = dag.get_task("clean").python_callable({"folder": str(tmp_path)})
    assert n == 1 and len(pd.read_csv(tmp_path / "clean.csv")) == 1


def test_quality_check_simpan_errors_sebelum_gagal(dag, tmp_path):
    from airflow.sdk.exceptions import AirflowFailException
    df = _articles(["", "https://b"], ["a", "b"])
    df["text_norm"] = "x"
    df.to_csv(tmp_path / "clean.csv", index=False)
    ti = FakeTI()
    with pytest.raises(AirflowFailException):
        dag.get_task("quality_check").python_callable(
            {"folder": str(tmp_path), "run_date": "2026-12-25"}, ti=ti)
    assert "1 baris url kosong" in ti.pushed["errors"]


def test_log_run_tulis_errors_dari_quality(dag, monkeypatch):
    fn = dag.get_task("log_run").python_callable
    rows = []
    monkeypatch.setitem(fn.__globals__, "_connect", lambda: type("C", (), {"close": lambda s: None})())
    monkeypatch.setattr(fn.__globals__["load_mysql"], "log_run", lambda conn, row: rows.append(row))
    ti = FakeTI({("crawl", "return_value"): {"run_date": "2026-12-25", "crawled": 5},
                 ("quality_check", "errors"): "1 baris url kosong"})
    fn(run_id="manual__x", ti=ti)
    assert rows[0]["status"] == "failed" and rows[0]["errors"] == "1 baris url kosong"
