"""Tahap 2: verifikasi dan pembersihan data.

Setiap aturan pembersihan dicatat jumlah data sebelum dan sesudahnya.
Log ini adalah bukti kontrol kualitas data untuk laporan dan dashboard.
Teks asli (`text`) tidak diubah; versi rapi untuk model ada di `text_norm`.
"""
import re
from pathlib import Path

import pandas as pd

from pipeline import config

URL_RE = re.compile(r"https?://\S+|www\.\S+")
# Domain .com/.net TIDAK dianggap spam: warganet sering mengutip "detik.com" dll.
# Spam = pola PROMOSI. Kata slang ("gacor", "slot") sendirian bukan spam,
# karena warganet memakainya secara wajar ("lebih gacor dari tni").
SPAM_RE = re.compile(
    r"https?://|www\.|wa\.me|\b(?:\+?62|0)8\d{8,}\b|daftar sekarang|link di bio|cek bio"
    r"|\b\w+\.(?:xyz|vip|site|online|top|link|club|bet|win)\b",
    re.IGNORECASE,
)
MIN_WORDS = 3
# shortcut: daftar warga negara lain yang muncul di data, tambah kalau crawling baru menemukan yang lain.
FOREIGN_RE = re.compile(r"\b(filipina|nepal|india|kuba|kenya|sri lanka|malaysia|thailand)\b")


def normalize_text(s: str) -> str:
    s = URL_RE.sub(" ", str(s).lower())
    return re.sub(r"\s+", " ", s).strip()


def is_spam(text: str) -> bool:
    return bool(SPAM_RE.search(str(text)))


def _has_words(s: str) -> bool:
    return bool(re.search(r"[a-z0-9]", s))


def _step(df, log, name, keep):
    before = len(df)
    # Series boolean, bukan list: df[[]] pada tabel kosong memilih nol kolom.
    df = df[pd.Series(keep, index=df.index, dtype=bool)].reset_index(drop=True)
    log.append({"aturan": name, "sebelum": before, "sesudah": len(df)})
    return df


def clean_comments(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    df = df.copy()
    df["text"] = df["text"].fillna("").astype(str)
    df["text_norm"] = df["text"].map(normalize_text)
    log: list[dict] = []
    # Komentar dari video yang judulnya tidak membahas WNI (mis. warga Filipina) dibuang.
    df = _step(df, log, "video_tidak_relevan", df["video_title"].map(is_relevant))
    df = _step(df, log, "duplikat", ~df["text_norm"].duplicated())
    df = _step(df, log, "kosong_emoji", df["text_norm"].map(_has_words))
    df = _step(df, log, "terlalu_pendek", df["text_norm"].str.count(r"[a-z0-9]+") >= MIN_WORDS)
    df = _step(df, log, "spam", ~df["text"].map(is_spam))
    return df, log


def is_relevant(text: str) -> bool:
    """Relevan = menyebut Rusia DAN sudut Indonesia (wni/indonesia/warga/tentara bayaran).
    Berita perang umum ("Tentara Rusia rebut kota") tidak lolos, begitu juga
    "warga Filipina" tanpa menyebut WNI/Indonesia."""
    s = normalize_text(text)
    if FOREIGN_RE.search(s) and not re.search(r"\b(wni|indonesia)\b", s):
        return False
    return "rusia" in s and bool(re.search(r"\b(wni|indonesia|warga|tentara bayaran)\b", s))


def _relevant(title: str, text) -> bool:
    return is_relevant(f"{title} {text if isinstance(text, str) else ''}")


def clean_articles(df: pd.DataFrame, keywords: list[str]) -> tuple[pd.DataFrame, list[dict]]:
    # keywords disimpan di signature agar aturan relevansi bisa diperluas di Tahap 2.
    df = df.copy()
    log: list[dict] = []
    title_norm = df["title"].map(lambda t: re.sub(r"[^a-z0-9 ]", "", str(t).lower()).strip())
    df = _step(df, log, "duplikat", ~title_norm.duplicated())
    df = _step(df, log, "tidak_relevan",
               [_relevant(t, x) for t, x in zip(df["title"], df["text"])])
    # Bukan aturan pembuangan: mencatat berapa artikel yang teks penuhnya terambil.
    log.append({"aturan": "teks_tersedia", "sebelum": len(df),
                "sesudah": int(df["text"].notna().sum())})
    df["text_norm"] = (df["title"].astype(str) + ". " + df["text"].fillna("").astype(str)).map(normalize_text)
    return df, log


def main(raw_dir: Path, clean_dir: Path) -> None:
    raw_dir, clean_dir = Path(raw_dir), Path(clean_dir)
    clean_dir.mkdir(parents=True, exist_ok=True)
    comments, log_c = clean_comments(pd.read_csv(raw_dir / "comments.csv"))
    articles, log_a = clean_articles(pd.read_csv(raw_dir / "articles.csv"), config.KEYWORDS)
    comments.to_csv(clean_dir / "comments.csv", index=False)
    articles.to_csv(clean_dir / "articles.csv", index=False)
    log = ([{"data": "komentar", **r} for r in log_c]
           + [{"data": "artikel", **r} for r in log_a])
    pd.DataFrame(log).to_csv(clean_dir / "log_pembersihan.csv", index=False)
