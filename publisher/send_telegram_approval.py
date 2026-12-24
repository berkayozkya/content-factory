"""
Telegram In-Chat 1-Tap Approval Sender (Zero-Cost Human-in-the-Loop Gate!)
(content-factory/publisher/send_telegram_approval.py)

Sends each newly generated daily video from output/daily_ready/YYYY-MM-DD/manifest.json
to the owner's Telegram chat with inline buttons right below the video:
  [ ✅ ONAYLA & PAYLAŞ ]   [ ❌ REDDET ]

When the owner taps ✅ inside Telegram, the free Cloudflare Worker catches the callback
and triggers GitHub Actions `publish_approved.yml` for ONLY that specific channel!
"""
import argparse
import datetime
import json
import os
import sys
from pathlib import Path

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


def send_approval_card(
    bot_token: str,
    chat_id: str,
    run_id: str,
    brand_channel: str,
    display_name: str,
    video_path: Path,
    title: str,
    caption: str,
    duration_sec: float,
    size_mb: float,
) -> None:
    # Callback data max is 64 bytes in Telegram -> compact format: a|<run_id>|<ch_code>
    short_map = {
        "kanal_1_fizik": "k1",
        "kanal_2_bilgi_soru": "k2",
        "kanal_3_ingilizce": "k3",
    }
    ch_code = short_map.get(brand_channel, brand_channel[:8])
    reply_markup = json.dumps({
        "inline_keyboard": [
            [
                {"text": "✅ ONAYLA & PAYLAŞ", "callback_data": f"a|{run_id}|{ch_code}"},
                {"text": "❌ REDDET", "callback_data": f"r|{run_id}|{ch_code}"},
            ],
            [
                {"text": "🔄 YENİSİNİ ÜRET", "callback_data": f"n|{run_id}|{ch_code}"},
            ],
        ]
    })

    msg_text = (
        f"🎬 *{display_name}*\n"
        f"⏱ {duration_sec:.0f} sn  •  📦 {size_mb:.1f} MB\n\n"
        f"*{title}*\n"
        f"{caption[:520]}\n\n"
        f"👇 Beğendiysen tek tıkla onayla, tüm bağlı platformlarda paylaşılsın:"
    )[:1000]

    if size_mb <= 49.0 and video_path.exists():
        with video_path.open("rb") as vf:
            r = requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendVideo",
                data={
                    "chat_id": chat_id,
                    "caption": msg_text,
                    "parse_mode": "Markdown",
                    "supports_streaming": "true",
                    "width": "1080",
                    "height": "1920",
                    "duration": str(max(1, int(round(duration_sec)))),
                    "reply_markup": reply_markup,
                },
                files={"video": (video_path.name, vf, "video/mp4")},
                timeout=120,
            )
    else:
        r = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            data={
                "chat_id": chat_id,
                "text": f"{msg_text}\n\n(Video > 49 MB — Artifact: daily-videos-{run_id})",
                "parse_mode": "Markdown",
                "reply_markup": reply_markup,
            },
            timeout=30,
        )

    data = r.json()
    if r.status_code != 200 or not data.get("ok"):
        raise RuntimeError(f"Telegram approval card failed: {data}")
    print(f"[TELEGRAM APPROVAL SENT] {brand_channel} -> msg_id={data['result']['message_id']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Send daily videos to Telegram with 1-tap Approve/Reject buttons")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    parser.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", "local"))
    args = parser.parse_args()

    _load_dotenv(ENV_FILE)
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    default_chat = os.environ.get("TELEGRAM_OWNER_CHAT_ID", "").strip()
    if not bot_token:
        print("[TELEGRAM APPROVAL] Skipped: TELEGRAM_BOT_TOKEN not set.")
        return

    manifest_path = FACTORY_DIR / "output" / "daily_ready" / args.date / "manifest.json"
    if not manifest_path.exists():
        print(f"[TELEGRAM APPROVAL] Manifest not found: {manifest_path}")
        return

    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    for item in manifest.get("outputs", []):
        ch_key = item.get("brand_channel", "")
        cdef = cfg["channels"].get(ch_key, {})
        tg_cfg = cdef.get("telegram", {})
        chat_id = os.environ.get(tg_cfg.get("chat_id_env", ""), "").strip() or default_chat
        if not chat_id:
            print(f"[TELEGRAM APPROVAL] Skipping {ch_key}: no chat_id configured.")
            continue
        send_approval_card(
            bot_token=bot_token,
            chat_id=chat_id,
            run_id=str(args.run_id),
            brand_channel=ch_key,
            display_name=cdef.get("display_name", ch_key),
            video_path=Path(item["video_path"]),
            title=item.get("title", ""),
            caption=item.get("caption", ""),
            duration_sec=float(item.get("duration_sec", 0.0)),
            size_mb=float(item.get("size_mb", 0.0)),
        )


if __name__ == "__main__":
    main()
