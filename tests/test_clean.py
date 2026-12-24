import pandas as pd

from pipeline import clean


def _comments(texts, titles=None):
    return pd.DataFrame({"comment_id": [str(i) for i in range(len(texts))], "text": texts,
                         "video_title": titles or ["WNI jadi tentara bayaran Rusia"] * len(texts)})


def test_spam_promo_removed():
    assert clean.is_spam("slot gacor daftar sekarang wa 081234567890")
    assert clean.is_spam("cek bio buat link")


def test_slang_not_spam():
    assert not clean.is_spam("Lebih gacor dari tni ini mah")


def test_emoji_only_dropped():
    df, _ = clean.clean_comments(_comments(["😹😹😹", "", "kasihan banget keluarganya"]))
    assert list(df["text"]) == ["kasihan banget keluarganya"]


def test_log_counts_consistent():
    texts = ["kasihan banget keluarganya", "kasihan banget keluarganya", "ok",
             "slot gacor daftar sekarang wa 081234567890", "pemerintah harus tegas soal ini"]
    df, log = clean.clean_comments(_comments(texts))
    assert [r["aturan"] for r in log] == ["video_tidak_relevan", "duplikat", "kosong_emoji",
                                            "terlalu_pendek", "spam"]
    for a, b in zip(log, log[1:]):
        assert a["sesudah"] == b["sebelum"]
    assert log[0]["sebelum"] == 5 and log[-1]["sesudah"] == len(df) == 2
    assert "text_norm" in df.columns


def test_irrelevant_article_dropped():
    arts = pd.DataFrame({
        "title": ["WNI jadi tentara bayaran Rusia", "Admin judol di Kamboja ditangkap",
                  "WNI jadi tentara bayaran Rusia"],
        "media": ["A", "B", "C"], "published_at": ["2026-12-01"] * 3,
        "url": ["u1", "u2", "u3"], "text": [None, "teks", None],
    })
    df, log = clean.clean_articles(arts, ["wni tentara rusia"])
    assert list(df["url"]) == ["u1"]
    assert [r["aturan"] for r in log] == ["duplikat", "tidak_relevan", "teks_tersedia"]


def test_normalize_text():
    assert clean.normalize_text("  Cek  https://x.co/a  ITU!! ") == "cek itu!!"


def test_is_relevant_requires_indonesia_angle():
    assert clean.is_relevant("Tangis Warga Tegal Dijebak Jadi Tentara Bayaran di Rusia")
    assert clean.is_relevant("PENGAKUAN WNI YANG JADI TENTARA RUSIA")
    assert not clean.is_relevant("Tentara Rusia rebut kota di Donetsk")
    assert not clean.is_relevant("Admin judol WNI di Kamboja ditangkap")


def test_news_domain_citation_not_spam():  # M1
    assert not clean.is_spam("baca di detik.com soal wni ini")
    assert not clean.is_spam("kompas.com sudah memberitakan")
    assert clean.is_spam("main di gacor88.vip sekarang")


def test_emoji_not_counted_as_words():  # M4
    df, _ = clean.clean_comments(_comments(["👍 👍 mantap", "kasihan banget keluarganya"]))
    assert list(df["text"]) == ["kasihan banget keluarganya"]


def test_article_text_coverage_logged():  # M2
    arts = pd.DataFrame({"title": ["WNI jadi tentara bayaran Rusia", "Warga Tegal dijebak tentara bayaran Rusia"],
                         "media": ["A", "B"], "published_at": ["2026-12-01"] * 2,
                         "url": ["u1", "u2"], "text": [None, "isi berita"]})
    _, log = clean.clean_articles(arts, [])
    assert log[-1] == {"aturan": "teks_tersedia", "sebelum": 2, "sesudah": 1}


def test_foreign_nationals_not_relevant():
    assert not clean.is_relevant(
        "Keluarga meminta pemulangan warga Filipina yang meninggal dalam perang Rusia-Ukraina | ANC")
    assert clean.is_relevant("WNI dan warga Filipina direkrut tentara Rusia")


def test_comments_from_irrelevant_video_dropped():
    df, log = clean.clean_comments(_comments(
        ["kasihan banget keluarganya", "semoga cepat pulang ke rumah"],
        ["WNI jadi tentara bayaran Rusia", "Keluarga warga Filipina tewas di perang Rusia"]))
    assert list(df["text"]) == ["kasihan banget keluarganya"]
    assert log[0] == {"aturan": "video_tidak_relevan", "sebelum": 2, "sesudah": 1}


def test_clean_articles_kosong_tidak_crash():  # review Tahap 2: RSS kosong
    empty = pd.DataFrame(columns=["title", "media", "published_at", "url", "text"])
    out, _ = clean.clean_articles(empty, [])
    assert out.empty and "text_norm" in out.columns

