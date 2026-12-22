from pipeline import config


def test_clusters_complete():
    assert list(config.CLUSTERS) == [
        "penipuan_tppo", "korban_keluarga", "respons_pemerintah",
        "garis_depan", "kritik_ekonomi",
    ]
    for words in config.CLUSTERS.values():
        assert words
        assert all(w == w.lower() for w in words)


def test_keywords_nonempty():
    assert config.KEYWORDS and all(k.strip() for k in config.KEYWORDS)
