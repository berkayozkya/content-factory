"""
Automated Weekly 3-Channel Growth & Winner Analytics Report -> Telegram
(content-factory/publisher/weekly_growth_report.py)

Pulls live read-only YouTube Data API v3 + Meta Instagram Graph API v21.0 stats across
all 3 brand channels for the past N days (default 7), ranks top & weakest videos per channel,
and sends a concise, actionable Turkish growth summary to Telegram.

Usage:
  python publisher/weekly_growth_report.py --dry-run
  python publisher/weekly_growth_report.py --days 7
"""
import argparse
import datetime
import html
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

import requests

FACTORY_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = FACTORY_DIR / "config" / "channels.json"
ENV_FILE = FACTORY_DIR / "config" / ".env"


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def _parse_iso_utc(s: str) -> Optional[datetime.datetime]:
    if not s:
        return None
    try:
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def _fetch_youtube_channel_stats(token_file: Path, days: int) -> dict:
    if not token_file.exists():
        return {"ok": False, "error": "token missing"}
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(str(token_file))
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)
        ch = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()["items"][0]
        st = ch["statistics"]
        uploads_pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
        pl_items = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=25).execute().get("items", [])
        vids = [it["contentDetails"]["videoId"] for it in pl_items]

        cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
        recent: List[dict] = []
        if vids:
            vdata = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(vids)).execute().get("items", [])
            for v in vdata:
                sn = v["snippet"]
                vs = v["statistics"]
                pub_dt = _parse_iso_utc(sn.get("publishedAt", ""))
                entry = {
                    "id": v["id"],
                    "title": sn.get("title", "").strip(),
                    "views": int(vs.get("viewCount", 0) or 0),
                    "likes": int(vs.get("likeCount", 0) or 0),
                    "comments": int(vs.get("commentCount", 0) or 0),
                    "published_at": pub_dt,
                }
                if pub_dt is None or pub_dt >= cutoff:
                    recent.append(entry)

        return {
            "ok": True,
            "name": ch["snippet"]["title"],
            "subs": int(st.get("subscriberCount", 0) or 0),
            "total_views": int(st.get("viewCount", 0) or 0),
            "total_videos": int(st.get("videoCount", 0) or 0),
            "recent": recent,
        }
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:140]}


def _fetch_instagram_channel_stats(ig_user_id: str, token: str, days: int) -> dict:
    tok = (token or "").strip()
    uid = (ig_user_id or "").strip()
    if not tok or not uid:
        return {"ok": False, "error": "missing token/id"}
    base = "https://graph.instagram.com/v21.0" if tok.startswith("IG") else "https://graph.facebook.com/v21.0"
    try:
        info = requests.get(
            f"{base}/{uid}",
            params={"fields": "username,followers_count,media_count", "access_token": tok},
            timeout=15,
        ).json()
        media = requests.get(
            f"{base}/{uid}/media",
            params={"fields": "id,caption,timestamp,like_count,comments_count", "limit": 20, "access_token": tok},
            timeout=15,
        ).json().get("data", [])
        cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
        recent_likes = 0
        recent_cmts = 0
        recent_posts = 0
        for m in media:
            dt = _parse_iso_utc(m.get("timestamp", ""))
            if dt is None or dt >= cutoff:
                recent_posts += 1
                recent_likes += int(m.get("like_count", 0) or 0)
                recent_cmts += int(m.get("comments_count", 0) or 0)
        return {
            "ok": True,
            "username": info.get("username", ""),
            "followers": int(info.get("followers_count", 0) or 0),
            "media_count": int(info.get("media_count", 0) or 0),
            "recent_posts": recent_posts,
            "recent_likes": recent_likes,
            "recent_comments": recent_cmts,
        }
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:140]}


def build_report_html(cfg: dict, days: int = 7) -> str:
    today_s = datetime.date.today().strftime("%d.%m.%Y")
    sections: List[str] = [f"📊 <b>Haftalık Büyüme &amp; Kazanan Raporu</b> (Son {days} Gün • {today_s})"]

    grand_yt_views = 0
    grand_yt_cmts = 0
    grand_ig_eng = 0

    for ch_key, cdef in cfg.get("channels", {}).items():
        disp = cdef.get("display_name", ch_key)
        yt_cfg = cdef.get("youtube", {})
        ig_cfg = cdef.get("instagram", {})

        yt = _fetch_youtube_channel_stats(FACTORY_DIR / yt_cfg.get("token_file", ""), days)
        ig_tok = os.environ.get(ig_cfg.get("access_token_env", ""), "") or os.environ.get("IG_SYSTEM_USER_TOKEN", "")
        ig = _fetch_instagram_channel_stats(ig_cfg.get("ig_user_id", ""), ig_tok, days)

        lines = [f"\n🎬 <b>{html.escape(disp)}</b>"]
        if yt.get("ok"):
            rec = yt["recent"]
            w_views = sum(v["views"] for v in rec)
            w_likes = sum(v["likes"] for v in rec)
            w_cmts = sum(v["comments"] for v in rec)
            grand_yt_views += w_views
            grand_yt_cmts += w_cmts
            lines.append(
                f"• <b>YouTube:</b> {yt['subs']:,} abone | Son {days}g: <b>{w_views:,} izlenme</b>, {w_likes} beğeni, <b>{w_cmts} yorum</b> ({len(rec)} video)"
            )
            if rec:
                best = max(rec, key=lambda x: (x["views"], x["comments"]))
                worst = min(rec, key=lambda x: x["views"])
                lines.append(f"  🏆 En iyi: <i>{html.escape(best['title'][:52])}</i> ({best['views']:,} izlenme, {best['comments']} yorum)")
                if len(rec) >= 2 and worst["id"] != best["id"]:
                    lines.append(f"  📉 En düşük: <i>{html.escape(worst['title'][:52])}</i> ({worst['views']:,} izlenme)")
        else:
            lines.append(f"• <b>YouTube:</b> veri alınamadı ({html.escape(str(yt.get('error', '')))})")

        if ig.get("ok"):
            grand_ig_eng += ig["recent_likes"] + ig["recent_comments"]
            lines.append(
                f"• <b>Instagram (@{html.escape(ig['username'])}):</b> {ig['followers']:,} takipçi | Son {days}g: {ig['recent_posts']} Reels, {ig['recent_likes']} beğeni, {ig['recent_comments']} yorum"
            )
        else:
            lines.append(f"• <b>Instagram:</b> veri alınamadı ({html.escape(str(ig.get('error', '')))})")

        sections.append("\n".join(lines))

    sections.append(
        f"\n📈 <b>Toplam ({days}g):</b> YouTube <b>{grand_yt_views:,} izlenme</b> + <b>{grand_yt_cmts} yorum</b> | Instagram <b>{grand_ig_eng} etkileşim</b>\n"
        f"💡 <i>En yüksek izlenme + yorum alan formatlara ağırlık vermeye devam et! İstediğin an /rapor yazarak güncel raporu çekebilirsin.</i>"
    )
    return "\n".join(sections)[:4000]


def main() -> None:
    parser = argparse.ArgumentParser(description="Send weekly 3-channel YouTube + Instagram analytics report to Telegram.")
    parser.add_argument("--days", type=int, default=7, help="Lookback window in days (default: 7)")
    parser.add_argument("--dry-run", action="store_true", help="Print HTML report locally without sending to Telegram")
    args = parser.parse_args()

    _load_dotenv(ENV_FILE)
    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    report_html = build_report_html(cfg, days=args.days)

    if args.dry_run:
        print(report_html)
        return

    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    cid = os.environ.get("TELEGRAM_OWNER_CHAT_ID", "").strip()
    if not tok or not cid:
        print("ERROR: TELEGRAM_BOT_TOKEN or TELEGRAM_OWNER_CHAT_ID not configured.")
        sys.exit(1)

    r = requests.post(
        f"https://api.telegram.org/bot{tok}/sendMessage",
        json={"chat_id": cid, "text": report_html, "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=20,
    )
    if r.status_code != 200:
        print(f"ERROR: Telegram sendMessage failed (HTTP {r.status_code}): {r.text[:300]}")
        sys.exit(1)
    print(f"[WEEKLY REPORT OK] Sent {args.days}-day growth report to Telegram chat {cid}.")


if __name__ == "__main__":
    main()
