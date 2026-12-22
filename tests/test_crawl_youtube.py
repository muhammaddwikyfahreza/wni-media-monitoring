import json

import httplib2
from googleapiclient.errors import HttpError

from pipeline import crawl_youtube as cy


class _Req:
    def __init__(self, fn, kw):
        self.fn, self.kw = fn, kw

    def execute(self):
        return self.fn(**self.kw)


class _Res:
    def __init__(self, fn):
        self.fn = fn

    def list(self, **kw):
        return _Req(self.fn, kw)


class FakeYT:
    """Tiruan client YouTube: search(), videos(), commentThreads()."""

    def __init__(self, search=None, videos=None, comments=None):
        self._s, self._v, self._c = search, videos, comments

    def search(self):
        return _Res(self._s)

    def videos(self):
        return _Res(self._v)

    def commentThreads(self):
        return _Res(self._c)


def _search(q, **kw):
    # video "a" muncul dari dua kata kunci
    ids = {"k1": ["a", "b"], "k2": ["a", "c"]}[q]
    return {"items": [{"id": {"videoId": i},
                       "snippet": {"title": f"WNI tentara bayaran Rusia {i}", "channelTitle": f"ch {i}",
                                   "publishedAt": "2026-12-01T00:00:00Z"}} for i in ids]}


def _videos(id, **kw):
    views = {"a": 10, "b": 300, "c": 50}
    return {"items": [{"id": i, "statistics": {"viewCount": str(views[i])}}
                      for i in id.split(",")]}


def _thread(cid):
    return {"id": cid, "snippet": {"topLevelComment": {"snippet": {
        "textOriginal": f"teks {cid}", "likeCount": 3,
        "publishedAt": "2026-12-02T00:00:00Z",
        "authorDisplayName": "rahasia", "authorChannelId": {"value": "x"}}}}}


def test_search_dedups_and_sorts():
    df = cy.search_videos(FakeYT(search=_search, videos=_videos), ["k1", "k2"], "2026-11-01", 2)
    assert list(df["video_id"]) == ["b", "c"]
    assert list(df.columns) == ["video_id", "title", "channel", "published_at", "view_count"]


def test_fetch_comments_paginates():
    pages = {None: {"items": [_thread("1"), _thread("2")], "nextPageToken": "p2"},
             "p2": {"items": [_thread("3"), _thread("4")]}}

    def comments(pageToken=None, **kw):
        return pages[pageToken]

    out = cy.fetch_comments(FakeYT(comments=comments), "a", 3)
    assert [c["comment_id"] for c in out] == ["1", "2", "3"]
    assert all(not any("author" in k for k in c) for c in out)
    assert set(out[0]) == {"comment_id", "video_id", "text", "like_count", "published_at"}


def _disabled(**kw):
    resp = httplib2.Response({"status": 403})
    body = json.dumps({"error": {"errors": [{"reason": "commentsDisabled"}]}}).encode()
    raise HttpError(resp, body)


def test_comments_disabled_skipped(tmp_path, monkeypatch):
    yt = FakeYT(search=_search, videos=_videos, comments=_disabled)
    assert cy.fetch_comments(yt, "a", 10) == []
    monkeypatch.setattr(cy, "build_client", lambda key: yt)
    monkeypatch.setattr(cy.config, "KEYWORDS", ["k1"])
    summary = cy.main("dummy", tmp_path / "c.csv")
    assert sorted(summary["skipped_videos"]) == ["a", "b"]
    assert summary["comments"] == 0


def test_irrelevant_videos_filtered_and_unescaped():
    def search(q, **kw):
        items = [("a", "WNI jadi tentara bayaran Rusia &quot;viral&quot;"),
                 ("b", "Perang Rusia Ukraina hari ini")]
        return {"items": [{"id": {"videoId": i}, "snippet": {"title": t, "channelTitle": "ch",
                "publishedAt": "2026-12-01T00:00:00Z"}} for i, t in items]}
    df = cy.search_videos(FakeYT(search=search, videos=_videos), ["k1"], "2026-11-01", 20)
    assert list(df["video_id"]) == ["a"]
    assert df.loc[0, "title"] == 'WNI jadi tentara bayaran Rusia "viral"'
    assert df.attrs["dropped_irrelevant"] == 1
