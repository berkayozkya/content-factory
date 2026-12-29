"""
Unified Ban-Safe 3-Channel x 3-Platform Daily Publisher
(content-factory/publisher/publish_daily.py)

Reads output/daily_ready/YYYY-MM-DD/manifest.json + config/channels.json and publishes
each brand channel's video ONLY to its own isolated official accounts:
  - YouTube Shorts : Official YouTube Data API v3 (per-channel isolated OAuth token)
  - Instagram Reels: Official Meta Graph API v21.0 (per-account isolated token)
  - TikTok         : Official Content Posting API v2 Inbox/Draft mode (0% shadowban risk)
  - Telegram       : Optional per-channel mobile delivery (video + copy-paste caption)

Built-in Anti-Ban & Safety Safeguards:
  - Strictly ZERO browser bots / ZERO Selenium / ZERO password scraping
  - Strict duplicate-upload guard (output/logs/published_history.json)
  - Human-like randomized delay jitter between channels (configurable in channels.json)
  - Per-platform error isolation (1 platform hiccup never blocks the others)

Usage:
  python publisher/publish_daily.py --dry-run                 # Inspect channel/API readiness
  python publisher/publish_daily.py --date 2026-12-23         # Publish today's manifest
  python publisher/publish_daily.py --date 2026-12-23 --no-jitter
"""
import argparse
import datetime
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

FACTORY_DIR = Path(__file__).resolve().parent.parent
PUB_DIR = Path(__file__).resolve().parent
CONFIG_FILE = FACTORY_DIR / "config" / "channels.json"
ENV_FILE = FACTORY_DIR / "config" / ".env"
HISTORY_FILE = FACTORY_DIR / "output" / "logs" / "published_history.json"
LOG_DIR = FACTORY_DIR / "output" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

if str(PUB_DIR) not in sys.path:
    sys.path.insert(0, str(PUB_DIR))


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


def _load_history() -> Dict[str, dict]:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_history(hist: Dict[str, dict]) -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")


_SHORTS_TAG_RE = re.compile(r"(?<!\w)#(?:youtube)?shorts?\b", re.IGNORECASE)

PLATFORM_NATIVE_TAGS = {
    "instagram": {
        "kanal_1_fizik": ["#reels", "#satisfying", "#physics", "#simulation"],
        "kanal_2_bilgi_soru": ["#reels", "#keşfet", "#bilgi", "#istatistik"],
        "kanal_3_ingilizce": ["#reels", "#keşfet", "#ingilizce", "#ingilizceöğreniyorum"],
    },
    "tiktok": {
        "kanal_1_fizik": ["#fyp", "#satisfying", "#physics", "#simulation"],
        "kanal_2_bilgi_soru": ["#keşfet", "#bilgi", "#türkiye", "#istatistik"],
        "kanal_3_ingilizce": ["#keşfet", "#ingilizce", "#ingilizceöğreniyorum", "#dil"],
    },
}


def format_platform_copy(platform: str, ch_key: str, title: str, caption: str) -> Tuple[str, str]:
    """Strips YouTube-specific `#shorts` from Instagram/TikTok copy and injects clean native hashtags."""
    if platform == "youtube":
        return title.strip(), caption.strip()

    clean_title = re.sub(r"\s{2,}", " ", _SHORTS_TAG_RE.sub("", title or "")).strip(" —-|")
    clean_lines = []
    for ln in (caption or "").splitlines():
        s = re.sub(r"\s{2,}", " ", _SHORTS_TAG_RE.sub("", ln)).strip()
        if s or (clean_lines and clean_lines[-1] != ""):
            clean_lines.append(s)
    clean_cap = "\n".join(clean_lines).strip()

    existing = {t.lower() for t in re.findall(r"#[\wçğıöşüÇĞİÖŞÜ]+", clean_cap)}
    add_tags = [t for t in PLATFORM_NATIVE_TAGS.get(platform, {}).get(ch_key, []) if t.lower() not in existing]
    if add_tags:
        sep = " " if (clean_cap and clean_cap.splitlines()[-1].startswith("#")) else "\n\n"
        clean_cap = f"{clean_cap}{sep}{' '.join(add_tags)}".strip()
    return clean_title, clean_cap


def build_first_comment(ch_key: str, item: dict) -> str:
    """Builds a natural, non-spammy conversation-starter first comment tailored to the exact format."""
    fmt = str(item.get("format") or item.get("mode") or item.get("generator") or "").lower()
    fname = str(item.get("file_name") or "").lower()
    if ch_key == "kanal_1_fizik":
        if "shell_tracker" in fmt or "shell_tracker" in fname:
            return "Did you actually keep track of the gold orb? Drop the final number (1–25) below! 👇"
        if "motion_hidden" in fmt or "motion_hidden" in fname:
            return "Pause it and it literally disappears 👀 Comment what you saw while it was moving!"
        if "spot" in fmt or "brain_test" in fmt or "08_" in fname:
            return "I spotted it on loop 3 👀 Drop your exact coordinate (like G9) below — let's see who actually found it!"
        if "rings" in fmt or "06_rings" in fname:
            return "Be honest — how many seconds did you think it would take before the final ring shattered? 👇"
        if "marble" in fmt or "03_marble" in fname:
            return "Which marble did you pick before the drop? Comment if yours actually survived! 👇"
        if "battle" in fmt or "01_br" in fname:
            return "Who were you rooting for and what place did they finish? Drop it below! 👇"
        if "breaker" in fmt or "04_labyrinth" in fname:
            return "That moment the balls finally breach the tunnel hits different 🔥 Rate the satisfaction 1–10!"
        return "Did your pick win or get knocked out early? Comment below! 👇"
    if ch_key == "kanal_2_bilgi_soru":
        if "vs_card" in fmt or "vs_card" in fname:
            return "Sence 6 kritere göre gerçek kazanan kim? Sonuca katılıyor musun, yoruma yaz 👇"
        if "bar_race" in fmt or "bar_race" in fname:
            return "Yıllar içindeki değişimde seni en çok hangi sıralama şaşırttı? Yorumlara yaz 👇"
        return "Cevap gelmeden doğru tahmin edebildin mi? Dürüstçe yoruma yaz 👇"
    if ch_key == "kanal_3_ingilizce":
        if "imessage" in fmt or "imessage" in fname:
            return "Bu 4 kalıptan kaç tanesini günlük konuşmada zaten kullanıyordun? Yorumlara yaz 👇"
        if "cheatsheet" in fmt or "cheatsheet" in fname:
            return "10 kelimeden kaçını biliyordun? Bilmediğini yoruma yaz ki aklında kalsın 👇"
        return "3 sorudan kaçını süre bitmeden bildin? Skorunu yoruma yaz 👇"
    return ""


def run_dry_audit(cfg: dict) -> int:
    print("=== Ban-Safe 3-Channel Publisher Readiness Audit ===")
    base_url = cfg.get("public_media_base_url", "")
    print(f"Public HTTPS Media URL (for IG Reels): {base_url or '(not set — optional until IG enabled)'}")
    for ch_key, cdef in cfg["channels"].items():
        print(f"\n[{ch_key}] {cdef['display_name']}")
        yt = cdef["youtube"]
        yt_tok = FACTORY_DIR / yt["token_file"]
        print(f"  - YouTube   : enabled={yt['enabled']} | token={'READY' if yt_tok.exists() else 'NOT LINKED (' + yt['token_file'] + ')'}")
        ig = cdef["instagram"]
        ig_tok = bool(os.environ.get(ig["access_token_env"], ""))
        print(f"  - Instagram : enabled={ig['enabled']} | ig_user_id={'SET' if ig['ig_user_id'] else 'EMPTY'} | env({ig['access_token_env']})={'SET' if ig_tok else 'EMPTY'}")
        tt = cdef.get("tiktok")
        if tt:
            tt_tok = bool(os.environ.get(tt["access_token_env"], ""))
            z_tok = bool(os.environ.get(tt.get("zernio_api_key_env", "ZERNIO_API_KEY"), ""))
            print(f"  - TikTok    : enabled={tt['enabled']} | mode={tt['mode']} | zernio={'SET' if z_tok else 'EMPTY'} | fallback_inbox={'SET' if tt_tok else 'EMPTY'}")
        else:
            print("  - TikTok    : (kapalı — yalnızca kanal_1_fizik paylaşır)")
        tg = cdef["telegram"]
        tg_ok = bool(os.environ.get(tg["bot_token_env"], "")) and bool(os.environ.get(tg["chat_id_env"], ""))
        print(f"  - Telegram  : enabled={tg['enabled']} | creds={'READY' if tg_ok else 'EMPTY'}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Ban-Safe 3-Channel x 3-Platform Official API Publisher")
    parser.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD folder in output/daily_ready/")
    parser.add_argument("--channel", nargs="+", default=["all"], help="Filter brand channels to publish")
    parser.add_argument("--no-jitter", action="store_true", help="Skip human-like delay between channels")
    parser.add_argument("--dry-run", action="store_true", help="Inspect channel/token readiness without uploading")
    args = parser.parse_args()

    _load_dotenv(ENV_FILE)
    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))

    if args.dry_run:
        sys.exit(run_dry_audit(cfg))

    manifest_path = FACTORY_DIR / "output" / "daily_ready" / args.date / "manifest.json"
    if not manifest_path.exists():
        print(f"ERROR: Daily manifest not found: {manifest_path}")
        sys.exit(1)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    outputs: List[dict] = manifest.get("outputs", [])
    hist = _load_history()
    jitter_min, jitter_max = cfg.get("publish_jitter_sec", [45, 180])
    base_url = cfg.get("public_media_base_url", "").rstrip("/")

    for idx, item in enumerate(outputs):
        ch_key = item.get("brand_channel", "")
        if "all" not in args.channel and ch_key not in args.channel:
            continue
        cdef = cfg["channels"].get(ch_key)
        if not cdef:
            print(f"[SKIP] Unknown brand_channel in manifest: {ch_key}")
            continue

        video_path = Path(item["video_path"])
        if not video_path.exists():
            print(f"[SKIP] Video missing on disk: {video_path}")
            continue

        if idx > 0 and not args.no_jitter:
            wait_s = random.randint(int(jitter_min), int(jitter_max))
            print(f"[ANTI-SPAM JITTER] Waiting {wait_s}s before publishing next channel ({ch_key})...", flush=True)
            time.sleep(wait_s)

        title = item["title"]
        caption = item["caption"]
        privacy = cdef.get("default_privacy", "public")
        first_comment = (item.get("first_comment") or build_first_comment(ch_key, item)).strip()

        # 1) Official YouTube Shorts API v3
        yt_cfg = cdef["youtube"]
        if yt_cfg.get("enabled"):
            hkey = f"youtube::{video_path.name}"
            if hkey in hist:
                print(f"[SKIP DUPLICATE] Already uploaded to YouTube: {video_path.name}")
            else:
                try:
                    from upload_youtube import post_first_comment as yt_comment, upload_short
                    tok_path = FACTORY_DIR / yt_cfg["token_file"]
                    res = upload_short(
                        video_path=video_path,
                        title=title,
                        description=caption,
                        tags=yt_cfg.get("default_tags", []),
                        category_id=yt_cfg.get("category_id", "27"),
                        privacy_status=privacy,
                        token_file=tok_path,
                        made_for_kids=yt_cfg.get("made_for_kids", False),
                    )
                    if first_comment and res.get("video_id"):
                        cres = yt_comment(res["video_id"], first_comment, tok_path)
                        res["first_comment_status"] = cres.get("status", "")
                        if cres.get("status") == "posted":
                            print(f"[YOUTUBE COMMENT OK] {ch_key} -> id={cres.get('comment_id')}")
                    hist[hkey] = {"at": datetime.datetime.now().isoformat(), "channel": ch_key, **res}
                    _save_history(hist)
                    print(f"[YOUTUBE OK] {ch_key} -> {res.get('url')}")
                except Exception as ex:
                    print(f"[YOUTUBE ERROR] {ch_key}: {ex}")

        # 2) Official Meta Instagram Graph API v21.0 (Native Reels caption — ZERO #shorts + smart cover!)
        ig_cfg = cdef["instagram"]
        if ig_cfg.get("enabled"):
            hkey = f"instagram::{video_path.name}"
            if hkey in hist:
                print(f"[SKIP DUPLICATE] Already uploaded to Instagram: {video_path.name}")
            else:
                try:
                    from upload_instagram import post_first_comment as ig_comment, upload_reel
                    pub_url = f"{base_url}/{args.date}/{ch_key}/{video_path.name}" if base_url else ""
                    ig_title, ig_cap = format_platform_copy("instagram", ch_key, title, caption)
                    ig_tok = os.environ.get(ig_cfg["access_token_env"], "")
                    res = upload_reel(
                        ig_user_id=ig_cfg.get("ig_user_id", ""),
                        access_token=ig_tok,
                        public_video_url=pub_url,
                        caption=f"{ig_title}\n\n{ig_cap}".strip(),
                        share_to_feed=ig_cfg.get("share_to_feed", True),
                        local_video_path=video_path,
                    )
                    if first_comment and res.get("media_id"):
                        cres = ig_comment(res["media_id"], ig_tok, first_comment)
                        res["first_comment_status"] = cres.get("status", "")
                        if cres.get("status") == "posted":
                            print(f"[INSTAGRAM COMMENT OK] {ch_key} -> id={cres.get('comment_id')}")
                    hist[hkey] = {"at": datetime.datetime.now().isoformat(), "channel": ch_key, **res}
                    _save_history(hist)
                    print(f"[INSTAGRAM OK] {ch_key} -> media_id={res.get('media_id')}")
                except Exception as ex:
                    print(f"[INSTAGRAM ERROR] {ch_key}: {ex}")

        # 3) Official TikTok Publishing (Native TikTok caption — ZERO #shorts! Direct Public via Zernio -> Inbox fallback)
        tt_cfg = cdef.get("tiktok") or {}
        if tt_cfg.get("enabled"):
            hkey = f"tiktok::{video_path.name}"
            if hkey in hist:
                print(f"[SKIP DUPLICATE] Already published to TikTok: {video_path.name}")
            else:
                z_key = os.environ.get(tt_cfg.get("zernio_api_key_env", "ZERNIO_API_KEY"), "").strip()
                z_acc = str(tt_cfg.get("zernio_account_id", "")).strip()
                tt_title, tt_cap = format_platform_copy("tiktok", ch_key, title, caption)
                tt_done = False
                if z_key:
                    try:
                        from upload_tiktok import upload_to_tiktok_zernio_direct
                        res = upload_to_tiktok_zernio_direct(
                            video_path=video_path,
                            api_key=z_key,
                            account_id=z_acc,
                            title=tt_title,
                            caption=tt_cap,
                        )
                        hist[hkey] = {"at": datetime.datetime.now().isoformat(), "channel": ch_key, **res}
                        _save_history(hist)
                        print(f"[TIKTOK DIRECT OK] {ch_key} -> post_id={res.get('post_id')} status={res.get('status')}")
                        tt_done = True
                    except Exception as ex:
                        print(f"[TIKTOK ZERNIO ERROR] {ch_key}: {ex} — trying Inbox Draft fallback...")
                if not tt_done:
                    try:
                        from upload_tiktok import upload_to_tiktok_inbox
                        res = upload_to_tiktok_inbox(
                            video_path=video_path,
                            access_token=os.environ.get(tt_cfg["access_token_env"], ""),
                        )
                        hist[hkey] = {"at": datetime.datetime.now().isoformat(), "channel": ch_key, **res}
                        _save_history(hist)
                        print(f"[TIKTOK INBOX OK] {ch_key} -> publish_id={res.get('publish_id')}")
                    except Exception as ex:
                        print(f"[TIKTOK ERROR] {ch_key}: {ex}")

        # 4) Optional Official Telegram Bot Delivery (Mobile handoff per channel!)
        tg_cfg = cdef["telegram"]
        if tg_cfg.get("enabled"):
            hkey = f"telegram::{video_path.name}"
            if hkey in hist:
                print(f"[SKIP DUPLICATE] Already delivered to Telegram: {video_path.name}")
            else:
                try:
                    from notify_telegram import send_video_to_telegram
                    res = send_video_to_telegram(
                        bot_token=os.environ.get(tg_cfg["bot_token_env"], ""),
                        chat_id=os.environ.get(tg_cfg["chat_id_env"], ""),
                        video_path=video_path,
                        title=title,
                        caption=caption,
                    )
                    hist[hkey] = {"at": datetime.datetime.now().isoformat(), "channel": ch_key, **res}
                    _save_history(hist)
                    print(f"[TELEGRAM OK] {ch_key} -> msg={res.get('message_id')}")
                except Exception as ex:
                    print(f"[TELEGRAM ERROR] {ch_key}: {ex}")

    print("\n=== Daily Publisher Finished ===")


if __name__ == "__main__":
    main()
