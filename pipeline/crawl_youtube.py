"""Tahap 1a: mengambil komentar YouTube lewat YouTube Data API v3.

Alur: cari video per kata kunci -> ambil jumlah tonton -> pilih video
paling banyak ditonton -> ambil komentar utama tiap video.
Nama dan id akun komentator sengaja TIDAK diambil (privasi).
"""
import html
import json
from pathlib import Path

import pandas as pd
from googleapiclient.errors import HttpError

from pipeline import config
from pipeline.clean import is_relevant

# Biaya kuota per panggilan API (YouTube memberi 10.000 unit/hari gratis).
COST_SEARCH = 100
COST_LIST = 1


def build_client(api_key: str):
    """Membuat client YouTube. Dipisah supaya bisa diganti tiruan saat tes."""
    from googleapiclient.discovery import build
    return build("youtube", "v3", developerKey=api_key, cache_discovery=False)


def search_videos(youtube, keywords: list[str], published_after: str,
                  max_videos: int) -> pd.DataFrame:
    """Cari video per kata kunci, buang duplikat, urutkan dari tonton terbanyak."""
    found = {}
    for q in keywords:
        res = youtube.search().list(
            q=q, part="snippet", type="video", maxResults=50,
            publishedAfter=f"{published_after}T00:00:00Z",
            relevanceLanguage="id", regionCode="ID",
        ).execute()
        for item in res.get("items", []):
            vid = item["id"]["videoId"]
            sn = item["snippet"]
            found.setdefault(vid, {
                "video_id": vid, "title": html.unescape(sn["title"]),
                "channel": html.unescape(sn["channelTitle"]), "published_at": sn["publishedAt"],
            })

    # Video populer tapi tidak membahas isu (mis. berita perang umum) dibuang
    # sebelum diurutkan, supaya tidak mendominasi komentar.
    n_all = len(found)
    found = {k: v for k, v in found.items() if is_relevant(v["title"])}
    dropped = n_all - len(found)

    ids = list(found)
    # videos.list menerima maksimal 50 id per panggilan.
    for i in range(0, len(ids), 50):
        res = youtube.videos().list(part="statistics", id=",".join(ids[i:i + 50])).execute()
        for item in res.get("items", []):
            found[item["id"]]["view_count"] = int(item["statistics"].get("viewCount", 0))

    cols = ["video_id", "title", "channel", "published_at", "view_count"]
    df = pd.DataFrame(found.values(), columns=cols)
    df["view_count"] = df["view_count"].fillna(0).astype(int)
    df = df.sort_values("view_count", ascending=False).head(max_videos).reset_index(drop=True)
    df.attrs["dropped_irrelevant"] = dropped
    df.attrs["videos_list_calls"] = -(-len(ids) // 50) or 1
    return df


def _reason(err: HttpError) -> str:
    """Alasan error dari respons API YouTube, mis. 'commentsDisabled', 'quotaExceeded'."""
    try:
        return json.loads(err.content)["error"]["errors"][0].get("reason", "unknown")
    except (ValueError, KeyError, TypeError, IndexError):
        return f"http{getattr(err.resp, 'status', '?')}"


def fetch_comments(youtube, video_id: str, max_comments: int) -> list[dict]:
    """Ambil komentar utama satu video, halaman demi halaman, sampai max_comments.

    Error API (komentar dimatikan, video dihapus, kuota habis) diteruskan ke main().
    """
    rows, token = [], None
    while len(rows) < max_comments:
        res = youtube.commentThreads().list(
            part="snippet", videoId=video_id, maxResults=100,
            order="relevance", textFormat="plainText", pageToken=token,
        ).execute()
        for item in res.get("items", []):
            sn = item["snippet"]["topLevelComment"]["snippet"]
            rows.append({
                "comment_id": item["id"], "video_id": video_id,
                "text": sn["textOriginal"], "like_count": int(sn.get("likeCount", 0)),
                "published_at": sn["publishedAt"],
            })
        token = res.get("nextPageToken")
        if not token:
            break
    return rows[:max_comments]


def main(api_key: str, out_csv: Path) -> dict:
    """Jalankan crawling lengkap dan tulis CSV komentar + info videonya."""
    yt = build_client(api_key)
    videos = search_videos(yt, config.KEYWORDS, config.DATE_FROM, config.MAX_VIDEOS)
    quota = COST_SEARCH * len(config.KEYWORDS) + COST_LIST * videos.attrs.get("videos_list_calls", 1)

    rows, skipped = [], []
    for vid in videos["video_id"]:
        try:
            got = fetch_comments(yt, vid, config.MAX_COMMENTS_PER_VIDEO)
        except HttpError as err:
            quota += 1
            reason = _reason(err)
            if reason in ("quotaExceeded", "dailyLimitExceeded"):
                _write(rows, videos, out_csv)  # simpan yang sudah terkumpul dulu
                raise
            skipped.append(f"{vid} ({reason})")  # mis. komentar dimatikan, video dihapus
            continue
        quota += max(1, -(-len(got) // 100))
        if not got:
            skipped.append(f"{vid} (tanpa komentar)")
        rows.extend(got)

    comments = _write(rows, videos, out_csv)
    return {"videos": len(videos), "videos_tidak_relevan": videos.attrs.get("dropped_irrelevant", 0),
            "comments": len(comments),
            "skipped_videos": skipped, "quota_used": quota}


def _write(rows: list[dict], videos: pd.DataFrame, out_csv: Path) -> pd.DataFrame:
    cols = ["comment_id", "video_id", "text", "like_count", "published_at"]
    comments = pd.DataFrame(rows, columns=cols).merge(
        videos[["video_id", "title", "channel"]].rename(columns={"title": "video_title"}),
        on="video_id", how="left",
    )
    comments = comments[["comment_id", "video_id", "video_title", "channel",
                         "text", "like_count", "published_at"]]
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    comments.to_csv(out_csv, index=False)
    videos.to_csv(out_csv.with_name("videos.csv"), index=False)
    return comments
