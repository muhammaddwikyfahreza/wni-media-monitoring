import numpy as np
import pandas as pd
import pytest

from pipeline.quality import check_articles

RUN, FROM = "2026-12-25", "2026-11-01"


@pytest.fixture
def df():
    return pd.DataFrame({
        "title": ["Kemlu pulangkan WNI", "Imigrasi cegah 48 WNI"],
        "media": ["Kompas.com", "detikNews"],
        "published_at": ["2026-12-20", "2026-12-21"],
        "url": ["https://a", "https://b"],
        "text": ["isi a", "isi b"],
        "text_norm": ["kemlu pulangkan wni. isi a", "imigrasi cegah 48 wni. isi b"],
    })


def test_data_valid_tidak_ada_error(df):
    assert check_articles(df, RUN, FROM) == ([], [])


def test_kosong_error(df):
    assert check_articles(df.iloc[0:0], RUN, FROM)[0] == ["0 artikel"]


def test_url_kosong_error(df):
    df.loc[0, "url"] = ""
    assert any("url kosong" in e for e in check_articles(df, RUN, FROM)[0])


def test_title_kosong_error(df):
    df.loc[0, "title"] = None
    assert any("title kosong" in e for e in check_articles(df, RUN, FROM)[0])


def test_media_kosong_error(df):
    df.loc[0, "media"] = ""
    assert any("media kosong" in e for e in check_articles(df, RUN, FROM)[0])


def test_url_duplikat_error(df):
    df.loc[1, "url"] = df.loc[0, "url"]
    assert any("url duplikat" in e for e in check_articles(df, RUN, FROM)[0])


def test_tanggal_sebelum_date_from_error(df):
    df.loc[0, "published_at"] = "2026-10-31"
    assert any("di luar rentang" in e for e in check_articles(df, RUN, FROM)[0])


def test_tanggal_besok_masih_boleh(df):
    # RSS memakai UTC, jadi berita pagi WIB bisa bertanggal sehari lebih maju.
    df.loc[0, "published_at"] = "2026-12-26"
    assert check_articles(df, RUN, FROM)[0] == []


def test_tanggal_lusa_error(df):
    df.loc[0, "published_at"] = "2026-12-27"
    assert any("di luar rentang" in e for e in check_articles(df, RUN, FROM)[0])


def test_tanggal_kosong_error(df):
    df.loc[0, "published_at"] = np.nan
    assert any("di luar rentang" in e for e in check_articles(df, RUN, FROM)[0])


def test_teks_hilang_lebih_dari_separuh_warning(df):
    df["text"] = np.nan
    errors, warnings = check_articles(df, RUN, FROM)
    assert errors == [] and any("tanpa teks" in w for w in warnings)


def test_pesan_menyebut_jumlah_baris(df):
    df["url"] = ""
    assert "2 baris url kosong" in check_articles(df, RUN, FROM)[0]
