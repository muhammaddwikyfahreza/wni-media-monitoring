from pathlib import Path

import pandas as pd

from pipeline import crawl_news as cn

XML = (Path(__file__).parent / "fixtures" / "gnews.xml").read_text(encoding="utf-8")


def test_build_rss_url_encodes():
    url = cn.build_rss_url("wni tentara rusia")
    assert "q=wni+tentara+rusia" in url or "q=wni%20tentara%20rusia" in url
    assert "hl=id" in url and "gl=ID" in url


def test_parse_rss_extracts_media():
    df = cn.parse_rss(XML)
    assert list(df.columns) == ["title", "media", "published_at", "url"]
    assert df.loc[0, "title"] == "46 WNI Jadi Tentara Bayaran Rusia"
    assert df.loc[0, "media"] == "detikNews"
    assert df.loc[0, "published_at"] == "2026-12-17"


def test_fetch_failure_keeps_row(tmp_path, monkeypatch):
    monkeypatch.setattr(cn, "_get_feed", lambda url: XML)
    monkeypatch.setattr(cn.config, "KEYWORDS", ["k1", "k2"])  # dua kata kunci -> duplikat
    monkeypatch.setattr(cn, "fetch_text", lambda url: None if url.endswith("AAA") else "isi")
    out = tmp_path / "a.csv"
    summary = cn.main(out, "2026-11-01")
    df = pd.read_csv(out)
    assert len(df) == 2  # artikel Oktober dibuang, duplikat dibuang
    assert summary == {"articles": 2, "with_text": 1,
                       "failed_urls": ["https://news.google.com/rss/articles/AAA"]}
    assert df.loc[df["url"].str.endswith("AAA"), "text"].isna().all()
