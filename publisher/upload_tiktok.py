"""
Official TikTok Content Posting API v2 Uploader — Inbox / Draft Mode (Zero Shadowban Risk!)
(content-factory/publisher/upload_tiktok.py)

Supports BOTH:
  - Raw Bearer access_token string
  - Full JSON token object (with client_key, client_secret, refresh_token) -> automatically refreshes
    the 24h access_token using the 365-day refresh_token before uploading!
"""
import json
from pathlib import Path
from typing import Dict

import requests

TIKTOK_INBOX_INIT = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
TIKTOK_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"


def _resolve_fresh_access_token(token_or_json: str) -> str:
    raw = token_or_json.strip()
    if not raw.startswith("{"):
        return raw
    obj = json.loads(raw)
    rtok = obj.get("refresh_token", "")
    ck = obj.get("client_key", "")
    cs = obj.get("client_secret", "")
    if rtok and ck and cs:
        r = requests.post(
            TIKTOK_TOKEN_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": ck,
                "client_secret": cs,
                "grant_type": "refresh_token",
                "refresh_token": rtok,
            },
            timeout=20,
        ).json()
        if "access_token" in r:
            return r["access_token"]
    return obj.get("access_token", "")


def upload_to_tiktok_inbox(video_path: Path, access_token: str) -> Dict[str, str]:
    if not access_token:
        raise ValueError("Missing TikTok OAuth access token.")
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    bearer = _resolve_fresh_access_token(access_token)
    if not bearer:
        raise ValueError("Could not resolve valid TikTok Bearer access token.")

    size = video_path.stat().st_size
    headers = {
        "Authorization": f"Bearer {bearer}",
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
