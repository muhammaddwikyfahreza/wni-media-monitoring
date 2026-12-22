"""Tahap 3: sentimen.

1. draw_sample  -> 200 komentar acak (seed tetap) untuk dilabeli manual.
2. predict      -> IndoBERT memberi label ke semua komentar.
3. evaluate     -> seberapa sering IndoBERT sama dengan label manual.

Sentimen = NADA KESELURUHAN komentar (lihat docs/PEDOMAN_CODING.md).
"""
from pathlib import Path

import pandas as pd

from pipeline import config

# Model RoBERTa bahasa Indonesia yang dilatih untuk sentimen 3 kelas (dataset SmSA).
# Label keluarannya: positive / neutral / negative.
MODEL_NAME = "w11wo/indonesian-roberta-base-sentiment-classifier"

_ALIASES = {
    "positif": "positif", "positive": "positif", "pos": "positif",
    "negatif": "negatif", "negative": "negatif", "neg": "negatif",
    "netral": "netral", "neutral": "netral", "net": "netral", "neu": "netral",
}


def draw_sample(df: pd.DataFrame, n: int = config.SAMPLE_SIZE,
                seed: int = config.SEED) -> pd.DataFrame:
    s = df.sample(n=min(n, len(df)), random_state=seed)[["comment_id", "text"]].copy()
    s["label_manual"] = ""
    return s.reset_index(drop=True)


def normalize_label(raw) -> str | None:
    """Rapikan label manual ('Negatif', ' neg ') ke salah satu LABELS; selain itu None."""
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    return _ALIASES.get(str(raw).strip().lower())


def map_model_label(raw: str) -> str:
    label = _ALIASES.get(str(raw).strip().lower())
    if label is None:
        raise ValueError(f"Label model tidak dikenal: {raw!r}. Cek id2label checkpoint.")
    return label


def _hf_pipeline(task: str, model: str):
    """Muat pipeline Hugging Face. Import di dalam fungsi: transformers berat dan
    hanya dibutuhkan saat prediksi (tes tidak perlu menginstalnya)."""
    import torch
    from transformers import pipeline
    return pipeline(task, model=model, device=0 if torch.cuda.is_available() else -1)


def predict(texts: list[str], model_name: str = MODEL_NAME, batch_size: int = 32) -> list[str]:
    clf = _hf_pipeline("text-classification", model_name)
    # truncation: komentar sangat panjang dipotong ke 512 token, bukan error.
    out = clf(list(texts), batch_size=batch_size, truncation=True, max_length=512)
    return [map_model_label(o["label"]) for o in out]


def evaluate(manual: pd.Series, predicted: pd.Series) -> dict:
    """Akurasi dan confusion matrix, hanya dari baris yang label manualnya valid."""
    from sklearn.metrics import accuracy_score, confusion_matrix

    m = manual.reset_index(drop=True).map(normalize_label)
    p = predicted.reset_index(drop=True)
    ok = m.notna()
    labels = list(config.LABELS)
    cm = confusion_matrix(m[ok], p[ok], labels=labels)
    return {
        "n_valid": int(ok.sum()), "n_invalid": int((~ok).sum()),
        "accuracy": float(accuracy_score(m[ok], p[ok])) if ok.any() else float("nan"),
        "confusion": pd.DataFrame(cm, index=labels, columns=labels),
    }


def read_labels(path: Path) -> pd.DataFrame:
    """Baca CSV label manual yang mungkin disimpan Excel (pemisah ';', encoding ANSI)."""
    for enc in ("utf-8-sig", "cp1252"):
        try:
            df = pd.read_csv(path, sep=None, engine="python", encoding=enc,
                             dtype={"comment_id": str})
            break
        except UnicodeDecodeError:
            continue
    missing = {"comment_id", "label_manual"} - set(df.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ada di {path}: {sorted(missing)}. "
                         "Unduh dari Google Sheets: File > Download > CSV.")
    return df


def main_sample(clean_csv: Path, out_csv: Path) -> None:
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    draw_sample(pd.read_csv(clean_csv)).to_csv(out_csv, index=False)


def main_predict(clean_csv: Path, labeled_csv: Path, out_csv: Path) -> dict:
    """Label semua komentar, lalu bandingkan dengan sampel manual yang sudah diisi."""
    df = pd.read_csv(clean_csv)
    df["sentimen"] = predict(df["text_norm"].astype(str).tolist())
    df.to_csv(out_csv, index=False)
    labeled = read_labels(labeled_csv)
    merged = labeled.merge(df.astype({"comment_id": str})[["comment_id", "sentimen"]],
                           on="comment_id", how="inner")
    result = evaluate(merged["label_manual"], merged["sentimen"])
    # Label yang komentarnya tidak ditemukan lagi (mis. data di-crawl ulang).
    result["n_unmatched"] = len(labeled) - len(merged)
    return result
