import pandas as pd
import pytest

from pipeline import export_sheets as ex

TABS = ["komentar", "artikel", "tren_harian", "sentimen_klaster",
        "framing_media", "kpi", "log_kualitas"]


def _data():
    comments = pd.DataFrame({
        "comment_id": ["1", "2", "3", "4"], "video_id": ["v"] * 4,
        "video_title": ["judul"] * 4, "channel": ["ch"] * 4,
        "text": ["a", "b", "c", "d"],
        "text_norm": ["korban penipuan lowongan", "mantap bang", "kemlu lambat", "kasihan"],
        "like_count": [5, 1, 2, 3], "sentimen": ["negatif", "positif", "negatif", "netral"],
        "published_at": ["2026-12-01T10:00:00Z", "2026-12-01T11:00:00Z",
                         "2026-12-02T09:00:00Z", "2026-12-02T10:00:00Z"],
    })
    articles = pd.DataFrame({
        "title": ["t1"], "media": ["Kompas"], "published_at": ["2026-12-01"],
        "url": ["u1"], "text": ["isi penuh"], "text_norm": ["lowongan palsu"],
    })
    ev = {"n_valid": 200, "n_invalid": 0, "accuracy": 0.7234, "confusion": None}
    log = [{"data": "komentar", "aturan": "duplikat", "sebelum": 5, "sesudah": 4}]
    return comments, articles, ev, log


def test_tab_names_exact():
    assert list(ex.build_tables(*_data())) == TABS


def test_article_text_rejected():
    tables = ex.build_tables(*_data())
    assert "text" not in tables["artikel"].columns
    tables["artikel"]["text"] = "bocor"
    with pytest.raises(ValueError):
        ex.assert_no_private(tables)


def test_author_column_rejected():
    tables = ex.build_tables(*_data())
    tables["komentar"]["authorDisplayName"] = "x"
    with pytest.raises(ValueError):
        ex.assert_no_private(tables)


def test_kpi_values():
    kpi = ex.build_tables(*_data())["kpi"].iloc[0]
    assert kpi["total_komentar"] == 4 and kpi["total_artikel"] == 1
    assert kpi["persen_negatif"] == 50.0
    assert kpi["akurasi_indobert"] == 72.3


def test_daily_trend_fills_zero():
    tren = ex.build_tables(*_data())["tren_harian"]
    assert list(tren.columns) == ["tanggal", "n_komentar", "n_artikel"]
    day2 = tren[tren.tanggal == "2026-12-02"].iloc[0]
    assert day2["n_komentar"] == 2 and day2["n_artikel"] == 0


def test_komentar_columns():
    k = ex.build_tables(*_data())["komentar"]
    assert list(k.columns) == ["video_title", "channel", "tanggal",
                               "like_count", "sentimen", "klaster", "text"]
    assert k.loc[0, "klaster"] == "penipuan_tppo, korban_keluarga"


class _WS:
    def __init__(self, title):
        self.title, self.calls = title, []

    def clear(self):
        self.calls.append("clear")

    def resize(self, rows, cols):
        self.calls.append(("resize", rows, cols))

    def update(self, values):
        self.calls.append("update")
        self.values = values


class _SH:
    url = "https://sheet"

    def __init__(self):
        self.ws = {"komentar": _WS("komentar")}

    def worksheets(self):
        return list(self.ws.values())

    def add_worksheet(self, title, rows, cols):
        self.ws[title] = _WS(title)
        return self.ws[title]

    def del_worksheet(self, ws):
        pass


class _GC:
    def __init__(self, open_error=None):
        self.open_error, self.created, self.sh = open_error, 0, _SH()

    def open(self, name):
        if self.open_error:
            raise self.open_error
        return self.sh

    def create(self, name):
        self.created += 1
        return self.sh


def test_open_error_does_not_create_duplicate():  # M9
    gc = _GC(open_error=RuntimeError("network down"))
    with pytest.raises(RuntimeError):
        ex.write_tables(ex.build_tables(*_data()), "WNI", gc)
    assert gc.created == 0


def test_not_found_creates_and_existing_resized():  # M9, M10
    import gspread
    gc = _GC(open_error=gspread.SpreadsheetNotFound("x"))
    ex.write_tables(ex.build_tables(*_data()), "WNI", gc)
    assert gc.created == 1
    gc2 = _GC()
    ex.write_tables(ex.build_tables(*_data()), "WNI", gc2)
    assert ("resize", 5, 7) in gc2.sh.ws["komentar"].calls


def test_komentar_has_no_comment_id():  # M13
    assert "comment_id" not in ex.build_tables(*_data())["komentar"].columns


def test_numbers_written_as_numbers():
    """Angka harus terkirim sebagai angka, bukan teks, supaya Looker Studio
    membacanya sebagai Number. NaN jadi sel kosong. JSON-serializable."""
    import json
    gc = _GC()
    ex.write_tables(ex.build_tables(*_data()), "WNI", gc)
    kpi = gc.sh.ws["kpi"].values
    assert all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in kpi[1])
    for ws in gc.sh.ws.values():
        json.dumps(ws.values)
        assert all(v is not None for row in ws.values for v in row)
