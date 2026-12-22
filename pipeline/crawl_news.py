"""Tahap 1b: mengambil berita online lewat Google News RSS.

Alur: RSS per kata kunci -> daftar artikel (judul, media, tanggal, URL)
-> buang duplikat dan artikel di luar rentang -> ambil teks artikel.
Artikel yang teksnya gagal diambil tetap disimpan (text kosong) dan dicatat.
"""
import re
import time
from pathlib import Path
from urllib.parse import quote_plus

import feedparser
import pandas as pd

from pipeline import config


def build_rss_url(keyword: str) -> str:
    return (f"https://news.google.com/rss/search?q={quote_plus(keyword)}"
            "&hl=id&gl=ID&ceid=ID:id")


def _get_feed(url: str) -> str:
    """Unduh teks RSS. Dipisah supaya bisa diganti tiruan saat tes."""
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def parse_rss(xml_text: str) -> pd.DataFrame:
    """Ubah RSS jadi tabel. Judul Google News berakhiran ' - Media', jadi dibuang."""
    feed = feedparser.parse(xml_text)
    rows = []
    for e in feed.entries:
        media = e.get("source", {}).get("title", "")
        title = e.get("title", "")
        if media:
            # Bisa muncul dua kali ("... - Media - Media") dan dengan spasi aneh.
            title = re.sub(rf"(?:\s*[-\u2013|]\s*{re.escape(media)}\s*)+$", "", title)
        published = (time.strftime("%Y-%m-%d", e.published_parsed)
                     if e.get("published_parsed") else None)
        rows.append({"title": title.strip(), "media": media,
                     "published_at": published, "url": e.get("link", "")})
    return pd.DataFrame(rows, columns=["title", "media", "published_at", "url"])


def fetch_text(url: str) -> str | None:
    """Ambil teks utama artikel. Kembalikan None kalau gagal (diblokir, redirect, dll)."""
    try:
        import trafilatura
        html = trafilatura.fetch_url(url)
        return trafilatura.extract(html) if html else None
    except Exception:  # situs berita sering menolak; satu artikel gagal tidak boleh hentikan run
        return None


def _norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", t.lower()).strip()


def main(out_csv: Path, date_from: str) -> dict:
    frames = [parse_rss(_get_feed(build_rss_url(k))) for k in config.KEYWORDS]
    df = pd.concat(frames, ignore_index=True)
    df = df[df["published_at"].notna() & (df["published_at"] >= date_from)]
    df = df.loc[~df["title"].map(_norm_title).duplicated()].reset_index(drop=True)

    df["text"] = [fetch_text(u) for u in df["url"]]
    failed = df.loc[df["text"].isna(), "url"].tolist()

    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return {"articles": len(df), "with_text": int(df["text"].notna().sum()),
            "failed_urls": failed}
