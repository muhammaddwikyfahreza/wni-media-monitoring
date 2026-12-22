import pandas as pd
import pytest

from pipeline import sentiment as st


def _df(n):
    return pd.DataFrame({"comment_id": [str(i) for i in range(n)],
                         "text": [f"komentar {i}" for i in range(n)]})


def test_sample_reproducible():
    a = st.draw_sample(_df(500), n=200, seed=42)
    b = st.draw_sample(_df(500), n=200, seed=42)
    assert list(a["comment_id"]) == list(b["comment_id"])
    assert len(a) == 200 and list(a.columns) == ["comment_id", "text", "label_manual"]
    assert len(st.draw_sample(_df(50), n=200, seed=42)) == 50


def test_normalize_label_variants():
    assert st.normalize_label("Negatif") == "negatif"
    assert st.normalize_label(" neg ") == "negatif"
    assert st.normalize_label("positive") == "positif"
    assert st.normalize_label("") is None
    assert st.normalize_label(None) is None
    assert st.normalize_label(float("nan")) is None
    assert st.normalize_label("bingung") is None


def test_map_model_label():
    assert st.map_model_label("negative") == "negatif"
    assert st.map_model_label("neutral") == "netral"
    with pytest.raises(ValueError):
        st.map_model_label("LABEL_9")


def test_evaluate_ignores_invalid():
    manual = pd.Series(["negatif", "positif", None, "Netral"])
    pred = pd.Series(["negatif", "negatif", "positif", "netral"])
    r = st.evaluate(manual, pred)
    assert r["n_valid"] == 3 and r["n_invalid"] == 1
    assert r["accuracy"] == pytest.approx(2 / 3)
    assert list(r["confusion"].index) == list(st.config.LABELS)
    assert r["confusion"].loc["positif", "negatif"] == 1


def test_long_text_truncated(monkeypatch):
    seen = {}

    def fake_pipeline(task, model):
        def run(texts, **kw):
            seen.update(kw)
            return [{"label": "negative"} for _ in texts]
        return run

    monkeypatch.setattr(st, "_hf_pipeline", fake_pipeline)
    out = st.predict(["a " * 2000, "b"], "dummy-model", batch_size=8)
    assert out == ["negatif", "negatif"]
    assert seen["truncation"] is True and seen["max_length"] == 512


def test_read_labels_semicolon_and_bom(tmp_path):
    p = tmp_path / "l.csv"
    p.write_bytes("\ufeffcomment_id;text;label_manual\n007;kasihan;Negatif\n".encode("utf-8"))
    df = st.read_labels(p)
    assert df.loc[0, "comment_id"] == "007" and df.loc[0, "label_manual"] == "Negatif"


def test_read_labels_cp1252(tmp_path):
    p = tmp_path / "l.csv"
    p.write_bytes("comment_id,text,label_manual\n1,caf\xe9 rusia,netral\n".encode("cp1252"))
    assert st.read_labels(p).loc[0, "label_manual"] == "netral"


def test_read_labels_missing_column(tmp_path):
    p = tmp_path / "l.csv"
    p.write_text("id,text\n1,a\n", encoding="utf-8")
    with pytest.raises(ValueError, match="label_manual"):
        st.read_labels(p)


def test_main_predict_reports_unmatched(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "predict", lambda texts, *a, **k: ["negatif"] * len(texts))
    clean_csv = tmp_path / "c.csv"
    pd.DataFrame({"comment_id": ["a1", "a2"], "text": ["x", "y"],
                  "text_norm": ["x", "y"]}).to_csv(clean_csv, index=False)
    lab = tmp_path / "l.csv"
    pd.DataFrame({"comment_id": ["a1", "zz"], "text": ["x", "q"],
                  "label_manual": ["negatif", "positif"]}).to_csv(lab, index=False)
    r = st.main_predict(clean_csv, lab, tmp_path / "o.csv")
    assert r["n_valid"] == 1 and r["n_unmatched"] == 1
