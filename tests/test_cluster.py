import pandas as pd

from pipeline import cluster


def test_multi_cluster():
    got = cluster.assign_clusters("kemlu pulangkan korban penipuan lowongan")
    assert "penipuan_tppo" in got and "respons_pemerintah" in got
    # urutan mengikuti config.CLUSTERS
    assert got.index("penipuan_tppo") < got.index("respons_pemerintah")


def test_no_match_lainnya():
    assert cluster.assign_clusters("mantap bang") == ["lainnya"]


def test_word_boundary():
    assert "respons_pemerintah" not in cluster.assign_clusters("kudpro mantap sekali")
    assert "respons_pemerintah" in cluster.assign_clusters("dpr harus bertindak")


def test_framing_counts():
    arts = pd.DataFrame({"media": ["Kompas", "Kompas", "Detik"],
                         "text_norm": ["korban penipuan lowongan", "lowongan palsu", "kemlu bicara"]})
    f = cluster.article_framing(arts)
    assert list(f.columns) == ["media", "klaster", "n"]
    row = f[(f.media == "Kompas") & (f.klaster == "penipuan_tppo")]
    assert int(row["n"].iloc[0]) == 2
    assert int(f[(f.media == "Detik") & (f.klaster == "respons_pemerintah")]["n"].iloc[0]) == 1


def test_sentiment_by_cluster():
    df = pd.DataFrame({"text_norm": ["korban penipuan lowongan", "mantap bang"],
                       "sentimen": ["negatif", "positif"]})
    s = cluster.sentiment_by_cluster(df)
    assert list(s.columns) == ["klaster", "sentimen", "n"]
    assert set(s["klaster"]) == {"penipuan_tppo", "korban_keluarga", "lainnya"}


def test_framing_keeps_missing_media():  # M7
    arts = pd.DataFrame({"media": ["Kompas", None], "text_norm": ["lowongan palsu", "lowongan palsu"]})
    f = cluster.article_framing(arts)
    assert int(f["n"].sum()) == 2
    assert "(tanpa media)" in set(f["media"])
