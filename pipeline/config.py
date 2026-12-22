"""Satu tempat untuk semua nilai yang dipakai pipeline.

Ubah kata kunci atau batas di sini, bukan di dalam skrip lain.
"""
from pathlib import Path

# Kata kunci pencarian YouTube dan Google News.
KEYWORDS = [
    "tentara bayaran rusia wni",
    "wni tentara rusia",
    "wni direkrut militer rusia",
    "tppo tentara rusia",
]

# Rentang data: dari tanggal ini sampai hari crawling.
DATE_FROM = "2026-11-01"

# Batas crawling YouTube (menjaga kuota API tetap di bawah 10.000 unit/hari).
MAX_VIDEOS = 20
MAX_COMMENTS_PER_VIDEO = 300

# Sampel untuk label manual. Seed tetap supaya sampel bisa diulang persis.
SAMPLE_SIZE = 200
SEED = 42

# Label sentimen = nada keseluruhan komentar.
LABELS = ("positif", "negatif", "netral")

# Klaster topik: kata kunci huruf kecil, dicocokkan per kata utuh.
# Urutan kunci menentukan urutan klaster di hasil.
CLUSTERS = {
    "penipuan_tppo": [
        "lowongan", "loker", "tertipu", "ditipu", "penipuan", "tipu", "tppo",
        "perdagangan orang", "calo", "agen", "iming", "gaji", "kontrak",
        "satpam", "pabrik",
    ],
    "korban_keluarga": [
        "keluarga", "ibu", "ayah", "anak", "istri", "jenazah", "meninggal",
        "tewas", "gugur", "korban", "kasihan", "pulang", "doa",
    ],
    "respons_pemerintah": [
        "kemlu", "kemenlu", "imigrasi", "polri", "polisi", "polda", "bareskrim",
        "dpr", "pemerintah", "negara", "presiden", "kp2mi", "bp2mi", "p2mi",
        "pemulangan", "kewarganegaraan", "paspor",
    ],
    "garis_depan": [
        "perang", "drone", "garis depan", "medan perang", "front", "artileri",
        "senjata", "pmc", "pertempuran", "ukraina", "ura",
    ],
    "kritik_ekonomi": [
        "pengangguran", "nganggur", "lapangan kerja", "cari kerja",
        "susah kerja", "ekonomi", "miskin", "kemiskinan", "phk", "mbg",
        "kabur aja dulu", "kaburajadulu",
    ],
}

# Folder data lokal (tidak masuk git).
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
