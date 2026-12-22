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


def test_title_suffix_with_odd_spacing():
    xml = ('<?xml version="1.0"?><rss version="2.0"><channel><title>t</title><item>'
           '<title>WNI Tergiur Gaji Rp100 Juta\u00a0- Koropak.co.id </title>'
           '<link>https://news.google.com/rss/articles/X</link>'
           '<pubDate>Tue, 22 Dec 2026 05:00:00 GMT</pubDate>'
           '<source url="https://koropak.co.id">Koropak.co.id</source></item></channel></rss>')
    assert cn.parse_rss(xml).loc[0, "title"] == "WNI Tergiur Gaji Rp100 Juta"


def test_title_double_suffix():
    xml = ('<?xml version="1.0"?><rss version="2.0"><channel><title>t</title><item>'
           '<title>Judul A - Koropak.co.id - Koropak.co.id</title>'
           '<link>https://news.google.com/rss/articles/Y</link>'
           '<pubDate>Tue, 22 Dec 2026 05:00:00 GMT</pubDate>'
           '<source url="https://koropak.co.id">Koropak.co.id</source></item></channel></rss>')
    assert cn.parse_rss(xml).loc[0, "title"] == "Judul A"
