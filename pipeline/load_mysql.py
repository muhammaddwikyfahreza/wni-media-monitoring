"""Tahap 2: memuat artikel dan klaster ke MySQL.

Modul ini tidak membuat koneksi sendiri: `conn` (objek PyMySQL) diberikan DAG.
INSERT IGNORE + kunci unik membuat run ulang tidak menambah duplikat.
"""
import pandas as pd

_TABLE_OPTS = "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"

SCHEMA_SQL = [
    # Kunci memakai hash URL: URL Google News bisa >680 karakter, terlalu panjang
    # untuk kunci utf8mb4 (batas 3072 byte).
    f"""CREATE TABLE IF NOT EXISTS articles (
        url VARCHAR(2048) NOT NULL,
        url_hash CHAR(64) AS (SHA2(url, 256)) STORED,
        title TEXT,
        media VARCHAR(255),
        published_at DATE,
        text MEDIUMTEXT NULL,
        first_seen DATE,
        PRIMARY KEY (url_hash)
    ) {_TABLE_OPTS}""",
    f"""CREATE TABLE IF NOT EXISTS article_clusters (
        url VARCHAR(2048) NOT NULL,
        url_hash CHAR(64) AS (SHA2(url, 256)) STORED,
        klaster VARCHAR(64),
        PRIMARY KEY (url_hash, klaster)
    ) {_TABLE_OPTS}""",
    f"""CREATE TABLE IF NOT EXISTS pipeline_runs (
        run_id VARCHAR(250) PRIMARY KEY,
        run_date DATE,
        crawled INT,
        after_clean INT,
        inserted INT NULL,
        errors TEXT NULL,
        warnings TEXT NULL,
        status VARCHAR(16),
        logged_at DATETIME DEFAULT CURRENT_TIMESTAMP
    ) {_TABLE_OPTS}""",
]

_INSERT_ARTICLE = ("INSERT IGNORE INTO articles (url, title, media, published_at, text, first_seen) "
                   "VALUES (%s, %s, %s, %s, %s, %s)")
_INSERT_CLUSTER = "INSERT IGNORE INTO article_clusters (url, klaster) VALUES (%s, %s)"
_RUN_COLS = ["run_id", "run_date", "crawled", "after_clean", "inserted", "errors", "warnings", "status"]
_REPLACE_RUN = (f"REPLACE INTO pipeline_runs ({', '.join(_RUN_COLS)}) "
                f"VALUES ({', '.join(f'%({c})s' for c in _RUN_COLS)})")


def article_rows(df: pd.DataFrame, first_seen: str) -> list[tuple]:
    cols = ["url", "title", "media", "published_at", "text"]
    # PyMySQL tidak mengenal NaN; NaN harus jadi None supaya tersimpan sebagai NULL.
    clean = df[cols].astype(object).where(df[cols].notna(), None)
    return [(*row, first_seen) for row in clean.itertuples(index=False, name=None)]


def cluster_rows(df: pd.DataFrame) -> list[tuple]:
    return list(df[["url", "klaster"]].drop_duplicates().itertuples(index=False, name=None))


def ensure_schema(conn) -> None:
    with conn.cursor() as cur:
        for sql in SCHEMA_SQL:
            cur.execute(sql)


def load(conn, articles: pd.DataFrame, clusters: pd.DataFrame, first_seen: str) -> int:
    """Muat artikel dan klaster; kembalikan jumlah artikel baru."""
    with conn.cursor() as cur:
        cur.executemany(_INSERT_ARTICLE, article_rows(articles, first_seen))
        inserted = cur.rowcount
        cur.executemany(_INSERT_CLUSTER, cluster_rows(clusters))
    conn.commit()
    return inserted


def log_run(conn, row: dict) -> None:
    with conn.cursor() as cur:
        cur.execute(_REPLACE_RUN, {c: row.get(c) for c in _RUN_COLS})
    conn.commit()
