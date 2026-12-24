"""
Optional Official Telegram Bot Delivery (Zero-Ban Mobile Handoff per Brand Channel!)
(content-factory/publisher/notify_telegram.py)

Sends each brand channel's finished MP4 + ready-to-copy title & hashtags straight to its
dedicated Telegram group/chat on your phone every morning — ideal for warm organic mobile
TikTok/Reels posting during the first 2 weeks!
"""
from pathlib import Path
from typing import Dict

import requests


def send_video_to_telegram(bot_token: str, chat_id: str, video_path: Path, title: str, caption: str) -> Dict[str, str]:
    if not bot_token or not chat_id:
        raise ValueError("Missing TELEGRAM_BOT_TOKEN or chat_id.")
    size_mb = video_path.stat().st_size / (1024 * 1024)
    text = f"{title}\n\n{caption}"[:1000]

    if size_mb <= 49.0:
        with video_path.open("rb") as vf:
            r = requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendVideo",
                data={
                    "chat_id": chat_id,
                    "caption": text,
                    "supports_streaming": "true",
                    "width": "1080",
                    "height": "1920",
                },
                files={"video": (video_path.name, vf, "video/mp4")},
                timeout=120,
            )
    else:
        # Over Telegram's 50 MB bot video limit -> send caption + path notice
        r = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            data={"chat_id": chat_id, "text": f"{text}\n\n[Video > 50MB: {video_path.name}]"},
            timeout=20,
        )

    data = r.json()
    if r.status_code != 200 or not data.get("ok"):
        raise RuntimeError(f"Telegram delivery failed: {data}")
    return {"platform": "telegram", "message_id": str(data["result"]["message_id"])}
