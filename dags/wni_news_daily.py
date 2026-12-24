"""DAG harian: berita Google News soal WNI tentara bayaran Rusia -> MySQL.

Alur: crawl -> clean -> cluster -> quality_check -> load -> log_run.
- Antar-task, data dioper lewat CSV di data/airflow/<run_id>/; XCom hanya membawa angka.
- quality_check menghentikan run tanpa retry kalau data rusak.
- log_run selalu jalan (trigger_rule all_done) dan mencatat hasil run ke pipeline_runs.
- Tanggal run diambil dari jam Asia/Jakarta, karena trigger manual di Airflow 3
  bisa tanpa tanggal logis.
"""
import re
from datetime import timedelta
from pathlib import Path

import pandas as pd
import pendulum
from airflow.sdk import Connection, dag, task
from airflow.sdk.exceptions import AirflowFailException

from pipeline import clean as clean_mod
from pipeline import cluster as cluster_mod
from pipeline import config, crawl_news, load_mysql, quality


def _connect():
    import pymysql
    c = Connection.get("mysql_wni")
    return pymysql.connect(host=c.host, port=c.port or 3306, user=c.login,
                           password=c.password, database=c.schema, charset="utf8mb4")


@dag(
    dag_id="wni_news_daily",
    schedule="0 7 * * *",
    start_date=pendulum.datetime(2026, 12, 25, tz="Asia/Jakarta"),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["wni", "tahap2"],
    doc_md=__doc__,
)
def wni_news_daily():
    @task
    def crawl(run_id=None) -> dict:
        folder = config.DATA_DIR / "airflow" / re.sub(r"[^A-Za-z0-9_.-]", "_", run_id)
        stats = crawl_news.main(folder / "raw.csv", config.DATE_FROM)
        return {"run_date": pendulum.now("Asia/Jakarta").to_date_string(),
                "folder": str(folder), "crawled": stats["articles"]}

    @task
    def clean(info: dict) -> int:
        folder = Path(info["folder"])
        df, _ = clean_mod.clean_articles(pd.read_csv(folder / "raw.csv"), config.KEYWORDS)
        # Satu link bisa muncul dengan dua varian judul; tanpa ini quality_check gagal tiap hari.
        df = df.drop_duplicates("url")
        df.to_csv(folder / "clean.csv", index=False)
        return len(df)

    @task
    def cluster(info: dict) -> int:
        folder = Path(info["folder"])
        out = cluster_mod.explode_clusters(pd.read_csv(folder / "clean.csv"))
        out[["url", "klaster"]].to_csv(folder / "clusters.csv", index=False)
        return len(out)

    @task
    def quality_check(info: dict, ti=None) -> list[str]:
        df = pd.read_csv(Path(info["folder"]) / "clean.csv")
        errors, warnings = quality.check_articles(df, info["run_date"], config.DATE_FROM)
        if errors:
            ti.xcom_push("errors", "; ".join(errors))  # dicatat log_run ke pipeline_runs
            # Data rusak tidak membaik dengan retry: gagalkan langsung.
            raise AirflowFailException("; ".join(errors))
        return warnings

    @task
    def load(info: dict) -> int:
        folder = Path(info["folder"])
        conn = _connect()
        try:
            load_mysql.ensure_schema(conn)
            return load_mysql.load(conn, pd.read_csv(folder / "clean.csv"),
                                   pd.read_csv(folder / "clusters.csv"), info["run_date"])
        finally:
            conn.close()

    @task(trigger_rule="all_done")
    def log_run(run_id=None, ti=None) -> None:
        info = ti.xcom_pull(task_ids="crawl") or {}
        inserted = ti.xcom_pull(task_ids="load")
        warnings = ti.xcom_pull(task_ids="quality_check")
        errors = ti.xcom_pull(task_ids="quality_check", key="errors")
        conn = _connect()
        try:
            load_mysql.log_run(conn, {
                "run_id": run_id,
                "run_date": info.get("run_date", pendulum.now("Asia/Jakarta").to_date_string()),
                "crawled": info.get("crawled"),
                "after_clean": ti.xcom_pull(task_ids="clean"),
                "inserted": inserted,
                "errors": errors or (None if inserted is not None
                                     else "lihat log task yang gagal di Airflow"),
                "warnings": "; ".join(warnings) if warnings else None,
                "status": "success" if inserted is not None else "failed",
            })
        finally:
            conn.close()

    info = crawl()
    n_clean = clean(info)
    n_cluster = cluster(info)
    warn = quality_check(info)
    n_load = load(info)
    n_clean >> n_cluster >> warn >> n_load >> log_run()


wni_news_daily()
