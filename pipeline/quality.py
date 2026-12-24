"""Tahap 2: cek kualitas artikel sebelum dimuat ke MySQL.

Hasil: (errors, warnings). Error berarti data rusak dan load harus dihentikan.
Warning hanya dicatat (misalnya banyak artikel yang teksnya gagal diambil).
"""
from datetime import date, timedelta

import pandas as pd


def _blank(s: pd.Series) -> pd.Series:
    """True untuk NaN/None dan string kosong."""
    return s.isna() | (s.astype(str).str.strip() == "")


def check_articles(df: pd.DataFrame, run_date: str, date_from: str) -> tuple[list[str], list[str]]:
    if df.empty:
        return ["0 artikel"], []

    errors: list[str] = []
    for col in ("url", "title", "media"):
        n = int(_blank(df[col]).sum())
        if n:
            errors.append(f"{n} baris {col} kosong")

    urls = df.loc[~_blank(df["url"]), "url"]
    n = int(urls.duplicated().sum())
    if n:
        errors.append(f"{n} baris url duplikat")

    # Batas atas +1 hari: tanggal RSS memakai UTC, bisa lebih maju dari tanggal WIB.
    upper = (date.fromisoformat(run_date) + timedelta(days=1)).isoformat()
    pub = df["published_at"].astype("string")
    n = int((pub.isna() | (pub < date_from) | (pub > upper)).sum())
    if n:
        errors.append(f"{n} baris published_at di luar rentang {date_from}..{upper}")

    warnings: list[str] = []
    n = int(_blank(df["text"]).sum())
    if n / len(df) > 0.5:
        warnings.append(f"{n} dari {len(df)} artikel tanpa teks")
    return errors, warnings
