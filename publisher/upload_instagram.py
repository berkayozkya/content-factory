"""
Official Meta Instagram Reels Publisher — Direct Resumable Binary Upload (Zero External Hosting!)
(content-factory/publisher/upload_instagram.py)

Uses Meta's official Resumable Upload API (`upload_type=resumable` -> `rupload.facebook.com`)
to stream local MP4 bytes directly to Meta servers — NO public URL, NO third-party bucket,
NO credit card, and NO extra GitHub repo permissions required!
"""
import time
from pathlib import Path
from typing import Dict, Optional

import requests


def _graph_base(access_token: str) -> str:
    tok = access_token.strip()
    if tok.startswith("IG"):
        return "https://graph.instagram.com/v21.0"
    return "https://graph.facebook.com/v21.0"


def _resolve_ig_user_id(base: str, ig_user_id: str, access_token: str) -> str:
    if ig_user_id.strip():
        return ig_user_id.strip()
    if base.startswith("https://graph.instagram.com"):
        r = requests.get(
            f"{base}/me",
            params={"fields": "user_id,id,username", "access_token": access_token},
            timeout=15,
        )
        if r.status_code == 200:
            d = r.json()
            uid = str(d.get("user_id") or d.get("id") or "").strip()
            if uid:
                return uid
        return "me"
    return ""


def _try_extend_ig_token(base: str, access_token: str) -> None:
    """Best-effort 60-day lifetime extension for Instagram Login long-lived tokens."""
    if not base.startswith("https://graph.instagram.com"):
        return
    try:
        requests.get(
            "https://graph.instagram.com/refresh_access_token",
            params={"grant_type": "ig_refresh_token", "access_token": access_token},
            timeout=10,
        )
    except Exception:
        pass


def upload_reel(
    ig_user_id: str,
    access_token: str,
    public_video_url: str,
    caption: str,
    share_to_feed: bool = True,
    poll_timeout_sec: int = 240,
    local_video_path: Optional[Path] = None,
) -> Dict[str, str]:
    tok = access_token.strip()
    if not tok:
        raise ValueError("Missing Instagram Graph API access token.")

    base = _graph_base(tok)
    _try_extend_ig_token(base, tok)
    target_id = _resolve_ig_user_id(base, ig_user_id, tok)
    if not target_id:
        raise ValueError("Missing ig_user_id for Meta Graph API token.")

    use_resumable = (not public_video_url.startswith("https://")) and local_video_path and local_video_path.exists()
    if not use_resumable and not public_video_url.startswith("https://"):
        raise ValueError("Neither local_video_path nor public https:// video_url provided for Instagram Reels.")

    # 1) Create Reels container (Resumable binary upload OR public URL)
    container_data = {
        "media_type": "REELS",
        "caption": caption.strip()[:2150],
        "share_to_feed": "true" if share_to_feed else "false",
        "access_token": tok,
    }
    if use_resumable:
        container_data["upload_type"] = "resumable"
    else:
        container_data["video_url"] = public_video_url

    r = requests.post(f"{base}/{target_id}/media", data=container_data, timeout=30)
    data = r.json()
    if r.status_code != 200 or "id" not in data:
        raise RuntimeError(f"Instagram container creation failed: {data}")
    creation_id = data["id"]

    # 1b) If resumable, stream raw MP4 bytes directly to Meta's rupload host!
    if use_resumable:
        upload_uri = data.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v21.0/{creation_id}"
        mp4_bytes = local_video_path.read_bytes()
        ur = requests.post(
            upload_uri,
            headers={
                "Authorization": f"OAuth {tok}",
                "offset": "0",
                "file_size": str(len(mp4_bytes)),
                "Content-Type": "application/octet-stream",
            },
            data=mp4_bytes,
            timeout=180,
        )
        try:
            udata = ur.json()
        except Exception:
            udata = {"raw": ur.text[:300]}
        if ur.status_code != 200 or (isinstance(udata, dict) and udata.get("success") is False):
            raise RuntimeError(f"Instagram binary upload failed (HTTP {ur.status_code}): {udata}")

    # 2) Poll official processing status until FINISHED
    t0 = time.time()
    while time.time() - t0 < poll_timeout_sec:
        sr = requests.get(
            f"{base}/{creation_id}",
            params={"fields": "status_code,status", "access_token": tok},
            timeout=15,
        )
        sdata = sr.json()
        code = sdata.get("status_code", "")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram media processing failed: {sdata}")
        time.sleep(5)
    else:
        raise TimeoutError(f"Instagram container {creation_id} timed out after {poll_timeout_sec}s.")

    # 3) Publish the Reel!
    pr = requests.post(
        f"{base}/{target_id}/media_publish",
        data={"creation_id": creation_id, "access_token": tok},
        timeout=30,
    )
    pdata = pr.json()
    if pr.status_code != 200 or "id" not in pdata:
        raise RuntimeError(f"Instagram publish failed: {pdata}")

    return {
        "platform": "instagram",
        "media_id": pdata["id"],
        "creation_id": creation_id,
    }

