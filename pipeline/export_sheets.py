"""Tahap 5: menyiapkan tabel ringkasan dan menulisnya ke Google Sheets.

Sheets ini menjadi sumber data dashboard Looker Studio yang dibuka publik,
jadi sebelum menulis selalu dicek: tidak ada kolom akun komentator
dan tidak ada teks artikel penuh.
"""
import json

import pandas as pd

from pipeline import cluster

TAB_ORDER = ["komentar", "artikel", "tren_harian", "sentimen_klaster",
             "framing_media", "kpi", "log_kualitas"]


def _pct(x: float) -> float:
    return round(float(x) * 100, 1)


def build_tables(comments: pd.DataFrame, articles: pd.DataFrame,
                 eval_result: dict, clean_log: list[dict]) -> dict[str, pd.DataFrame]:
    c = comments.copy()
    c["tanggal"] = c["published_at"].astype(str).str[:10]
    c["klaster"] = c["text_norm"].map(lambda t: ", ".join(cluster.assign_clusters(t)))
    # comment_id tidak diekspor: bisa dipakai membuka komentar asli dan penulisnya.
    komentar = c[["video_title", "channel", "tanggal",
                  "like_count", "sentimen", "klaster", "text"]]

    a = articles.copy()
    a["tanggal"] = a["published_at"].astype(str).str[:10]
    a["klaster"] = a["text_norm"].map(lambda t: ", ".join(cluster.assign_clusters(t)))
    artikel = a[["title", "media", "tanggal", "url", "klaster"]]  # tanpa teks penuh

    tren = (pd.DataFrame({"n_komentar": c.groupby("tanggal").size(),
                          "n_artikel": a.groupby("tanggal").size()})
            .fillna(0).astype(int).rename_axis("tanggal").reset_index()
            .sort_values("tanggal", ignore_index=True))

    kpi = pd.DataFrame([{
        "total_komentar": len(c), "total_artikel": len(a),
        "persen_negatif": _pct((c["sentimen"] == "negatif").mean()) if len(c) else 0.0,
        "akurasi_indobert": _pct(eval_result["accuracy"]),
    }])

    return {
        "komentar": komentar,
        "artikel": artikel,
        "tren_harian": tren,
        "sentimen_klaster": cluster.sentiment_by_cluster(c),
        "framing_media": cluster.article_framing(a),
        "kpi": kpi,
        "log_kualitas": pd.DataFrame(clean_log),
    }


def assert_no_private(tables: dict[str, pd.DataFrame]) -> None:
    for name, df in tables.items():
        bad = [col for col in df.columns if "author" in col.lower()]
        if bad:
            raise ValueError(f"Tab {name!r} memuat kolom akun komentator: {bad}")
    if "text" in tables["artikel"].columns:
        raise ValueError("Tab 'artikel' tidak boleh memuat teks artikel penuh.")


def write_tables(tables: dict[str, pd.DataFrame], spreadsheet_name: str, gc) -> str:
    """Tulis tiap tabel ke satu worksheet (ditimpa setiap run). gc = client gspread."""
    assert_no_private(tables)
    import gspread
    try:
        sh = gc.open(spreadsheet_name)
    except gspread.SpreadsheetNotFound:  # error lain (jaringan, izin) dibiarkan terlihat
        sh = gc.create(spreadsheet_name)
    existing = {ws.title: ws for ws in sh.worksheets()}
    for name in TAB_ORDER:
        df = tables[name]
        # Lewat JSON supaya angka tetap int/float Python (bukan teks, bukan numpy) dan NaN jadi null.
        # Ditulis RAW: teks komentar yang diawali "=" tidak dijalankan sebagai formula.
        rows = [["" if v is None else v for v in r] for r in json.loads(df.to_json(orient="values"))]
        ws = existing.get(name) or sh.add_worksheet(name, rows=len(df) + 1, cols=len(df.columns))
        ws.clear()
        ws.resize(len(df) + 1, len(df.columns))
        ws.update([[str(c) for c in df.columns]] + rows)
    if "Sheet1" in existing:  # lembar kosong bawaan spreadsheet baru; 7 tab sudah ada
        sh.del_worksheet(existing["Sheet1"])
    return sh.url
