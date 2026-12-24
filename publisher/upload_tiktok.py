"""
Official TikTok Content Posting API v2 Uploader — Inbox / Draft Mode (Zero Shadowban Risk!)
(content-factory/publisher/upload_tiktok.py)

Uses TikTok's official FILE_UPLOAD Inbox endpoint (/v2/post/publish/inbox/video/init/).
Videos land cleanly in each TikTok account's official Inbox/Drafts so you can tap "Post"
from your mobile device with 0% datacenter-IP shadowban risk!
"""
from pathlib import Path
from typing import Dict

import requests

TIKTOK_INBOX_INIT = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"


def upload_to_tiktok_inbox(video_path: Path, access_token: str) -> Dict[str, str]:
    if not access_token:
        raise ValueError("Missing TikTok OAuth access token.")
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    size = video_path.stat().st_size
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
    }
    payload = {
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": size,
            "chunk_size": size,
            "total_chunk_count": 1,
        }
    }

    r = requests.post(TIKTOK_INBOX_INIT, headers=headers, json=payload, timeout=30)
    data = r.json()
    err = data.get("error", {})
    if r.status_code != 200 or err.get("code", "ok") != "ok":
        raise RuntimeError(f"TikTok inbox init failed: {data}")

    upload_url = data["data"]["upload_url"]
    publish_id = data["data"]["publish_id"]

    # Stream raw MP4 bytes to TikTok's signed upload URL
    with video_path.open("rb") as f:
        mp4_bytes = f.read()

    put_headers = {
        "Content-Type": "video/mp4",
        "Content-Length": str(size),
        "Content-Range": f"bytes 0-{size - 1}/{size}",
    }
    ur = requests.put(upload_url, headers=put_headers, data=mp4_bytes, timeout=180)
    if ur.status_code not in (200, 201, 206):
        raise RuntimeError(f"TikTok binary upload failed (HTTP {ur.status_code}): {ur.text[:300]}")

    return {
        "platform": "tiktok",
        "mode": "inbox_draft",
        "publish_id": publish_id,
    }
