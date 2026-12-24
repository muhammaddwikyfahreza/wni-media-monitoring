import numpy as np
import pandas as pd

from pipeline.load_mysql import SCHEMA_SQL, article_rows, cluster_rows, ensure_schema, load, log_run


class FakeCursor:
    """Meniru cursor PyMySQL. INSERT IGNORE disimulasikan dengan set kunci."""

    def __init__(self, conn):
        self.conn, self.rowcount = conn, 0

    def execute(self, sql, args=None):
        self.conn.calls.append((sql, args))

    def executemany(self, sql, rows):
        self.conn.calls.append((sql, rows))
        table = sql.split("INTO")[1].split()[0]
        seen = self.conn.keys.setdefault(table, set())
        new = [r for r in rows if (r[0] if table == "articles" else r) not in seen]
        seen.update(r[0] if table == "articles" else r for r in new)
        self.rowcount = len(new)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeConn:
    def __init__(self):
        self.calls, self.keys, self.commits = [], {}, 0

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1


def arts():
    return pd.DataFrame({
        "title": ["Judul", "Judul dua"], "media": ["Kompas.com", "detikNews"],
        "published_at": ["2026-12-20", "2026-12-21"], "url": ["https://a", "https://b"],
        "text": ["isi", np.nan], "text_norm": ["judul. isi", "judul dua."],
    })


def clusters():
    return pd.DataFrame({"url": ["https://a", "https://a", "https://b"],
                         "klaster": ["respons_pemerintah", "respons_pemerintah", "lainnya"]})


def test_article_rows_urutan_kolom():
    assert article_rows(arts(), "2026-12-25")[0] == (
        "https://a", "Judul", "Kompas.com", "2026-12-20", "isi", "2026-12-25")


def test_article_rows_nan_jadi_none():
    assert article_rows(arts(), "2026-12-25")[1][4] is None


def test_cluster_rows_unik():
    assert cluster_rows(clusters()) == [("https://a", "respons_pemerintah"), ("https://b", "lainnya")]


def test_load_pakai_insert_ignore():
    conn = FakeConn()
    load(conn, arts(), clusters(), "2026-12-25")
    inserts = [sql for sql, _ in conn.calls if "INSERT" in sql]
    assert len(inserts) == 2 and all("INSERT IGNORE" in sql for sql in inserts)


def test_load_dua_kali_tidak_menambah():
    conn = FakeConn()
    assert load(conn, arts(), clusters(), "2026-12-25") == 2
    assert load(conn, arts(), clusters(), "2026-12-26") == 0


def test_load_commit_sekali():
    conn = FakeConn()
    load(conn, arts(), clusters(), "2026-12-25")
    assert conn.commits == 1


def test_schema_utf8mb4():
    assert len(SCHEMA_SQL) == 3 and all("utf8mb4" in s for s in SCHEMA_SQL)


def test_kunci_pakai_hash_url_bukan_url_mentah():
    # URL Google News bisa >680 karakter; utf8mb4 x 768 + klaster melebihi batas kunci 3072 byte.
    arts_sql, cl_sql, _ = SCHEMA_SQL
    assert "url_hash CHAR(64) AS (SHA2(url, 256)) STORED" in arts_sql
    assert "PRIMARY KEY (url_hash)" in arts_sql
    assert "PRIMARY KEY (url_hash, klaster)" in cl_sql
    assert "url VARCHAR(2048) NOT NULL" in arts_sql and "url VARCHAR(2048) NOT NULL" in cl_sql


def test_ensure_schema_jalankan_semua():
    conn = FakeConn()
    ensure_schema(conn)
    assert [sql for sql, _ in conn.calls] == SCHEMA_SQL


def test_log_run_replace():
    conn = FakeConn()
    log_run(conn, {"run_id": "manual__1", "run_date": "2026-12-25", "crawled": 10,
                   "after_clean": 8, "inserted": 3, "errors": None, "warnings": None,
                   "status": "success"})
    sql, args = conn.calls[-1]
    assert sql.startswith("REPLACE INTO pipeline_runs") and args["status"] == "success"
    assert conn.commits == 1
