from tools import make_notebook


def _sources():
    return ["".join(c["source"]) for c in make_notebook.build()["cells"]]


def test_drive_mounted_before_crawl():
    src = _sources()
    drive = next(i for i, s in enumerate(src) if "drive.mount" in s)
    crawl = next(i for i, s in enumerate(src) if "crawl_youtube.main" in s)
    assert drive < crawl
    assert "config.DATA_DIR" in src[drive]


def test_unmatched_printed():
    assert any("n_unmatched" in s for s in _sources())
