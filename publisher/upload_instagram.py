"""
Official Meta Instagram Graph API v21.0 Reels Publisher (Zero Browser Bots — Zero Ban Risk!)
(content-factory/publisher/upload_instagram.py)

Requires:
  - Instagram Professional (Business/Creator) account linked to a Facebook Page
  - Long-lived Graph API Access Token in env var (e.g. IG_TOKEN_FIZIK)
  - Public HTTPS URL serving the MP4 (e.g. Cloudflare R2 free tier or Nginx static path on your VPS)
"""
import time
from typing import Dict

import requests

GRAPH_BASE = "https://graph.facebook.com/v21.0"


def upload_reel(
    ig_user_id: str,
    access_token: str,
    public_video_url: str,
    caption: str,
    share_to_feed: bool = True,
    poll_timeout_sec: int = 180,
) -> Dict[str, str]:
    if not ig_user_id or not access_token:
        raise ValueError("Missing ig_user_id or Instagram Graph API access token.")
    if not public_video_url.startswith("https://"):
        raise ValueError(
            "Instagram Graph API requires a public https:// URL for video_url "
            "(set public_media_base_url in config/channels.json)."
        )

    # 1) Create Reels container
    r = requests.post(
        f"{GRAPH_BASE}/{ig_user_id}/media",
        data={
            "media_type": "REELS",
            "video_url": public_video_url,
            "caption": caption.strip()[:2150],
            "share_to_feed": "true" if share_to_feed else "false",
            "access_token": access_token,
        },
        timeout=30,
    )
    data = r.json()
    if r.status_code != 200 or "id" not in data:
        raise RuntimeError(f"Instagram container creation failed: {data}")
    creation_id = data["id"]

    # 2) Poll official processing status until FINISHED
    t0 = time.time()
    while time.time() - t0 < poll_timeout_sec:
        sr = requests.get(
            f"{GRAPH_BASE}/{creation_id}",
            params={"fields": "status_code,status", "access_token": access_token},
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
        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
        data={"creation_id": creation_id, "access_token": access_token},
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
