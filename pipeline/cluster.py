"""Tahap 4: klaster topik dan framing berita.

Setiap teks dicocokkan dengan kata kunci tiap klaster (config.CLUSTERS),
per kata utuh: "dpr" cocok di "dpr harus", tidak cocok di "kudpro".
Satu teks bisa masuk beberapa klaster; tanpa kecocokan -> "lainnya".
Framing berita = klaster yang muncul di tiap artikel, dihitung per media.
"""
import re

import pandas as pd

from pipeline import config

# Dikompilasi sekali saat modul dimuat.
_PATTERNS = {
    name: re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b")
    for name, words in config.CLUSTERS.items()
}


def assign_clusters(text_norm: str) -> list[str]:
    hits = [name for name, pat in _PATTERNS.items() if pat.search(str(text_norm))]
    return hits or ["lainnya"]


def explode_clusters(df: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per (item, klaster), untuk menghitung."""
    out = df.copy()
    out["klaster"] = out["text_norm"].map(assign_clusters)
    return out.explode("klaster", ignore_index=True)


def sentiment_by_cluster(df: pd.DataFrame) -> pd.DataFrame:
    return (explode_clusters(df).groupby(["klaster", "sentimen"]).size()
            .reset_index(name="n"))


def article_framing(df: pd.DataFrame) -> pd.DataFrame:
    df = df.assign(media=df["media"].fillna("(tanpa media)"))
    return (explode_clusters(df).groupby(["media", "klaster"]).size()
            .reset_index(name="n"))
