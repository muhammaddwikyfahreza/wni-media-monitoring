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


def test_clone_cell_idempotent():  # M12
    src = _sources()
    clone = next(s for s in src if "git clone" in s)
    assert "[ -d /content/repo ]" in clone and "%cd /content/repo" in clone


def test_news_summary_not_dumping_urls():  # M2
    cell = next(s for s in _sources() if "crawl_news.main" in s)
    assert "len(" in cell and "failed_urls" in cell
