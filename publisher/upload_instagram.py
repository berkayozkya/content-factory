"""
Official Meta Instagram Reels Publisher (Supports BOTH Instagram Login API & Classic Graph API!)
(content-factory/publisher/upload_instagram.py)

Automatically routes:
  - Instagram Login tokens (IGAA... / IGQ...) -> https://graph.instagram.com/v21.0 (NO Facebook Page needed!)
  - Classic Facebook Graph tokens (EAA...)    -> https://graph.facebook.com/v21.0

Also supports automatic zero-cost temporary HTTPS staging via a tiny public GitHub helper repo
(env `MEDIA_STAGE_REPO`, e.g. `berkayozkya/media-stage`) so Instagram can fetch the MP4 and we
immediately delete the temporary release right after publishing!
"""
import os
import subprocess
import time
from pathlib import Path
from typing import Dict, Optional

import requests


def _graph_base(access_token: str) -> str:
    tok = access_token.strip()
    if tok.startswith("IG"):
        return "https://graph.instagram.com/v21.0"
    return "https://graph.facebook.com/v21.0"


def _gh_env() -> dict:
    env = dict(os.environ)
    pat = env.get("MEDIA_STAGE_PAT", "").strip()
    if pat:
        env["GH_TOKEN"] = pat
    return env


def stage_temp_github_url(video_path: Path, stage_repo: str) -> tuple[str, str]:
    """Uploads MP4 to a temporary GitHub release asset for 2 minutes so Meta can fetch it via HTTPS."""
    tag = f"tmp-ig-{int(time.time())}"
    subprocess.run(
        ["gh", "release", "create", tag, str(video_path), "--repo", stage_repo, "--title", tag, "--notes", "temp ig stage"],
        check=True,
        env=_gh_env(),
    )
    url = f"https://github.com/{stage_repo}/releases/download/{tag}/{video_path.name}"
    return url, tag


def cleanup_temp_github_release(tag: str, stage_repo: str) -> None:
    try:
        subprocess.run(
            ["gh", "release", "delete", tag, "--repo", stage_repo, "--yes", "--cleanup-tag"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            env=_gh_env(),
        )
    except Exception:
        pass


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
    poll_timeout_sec: int = 180,
    local_video_path: Optional[Path] = None,
) -> Dict[str, str]:
    if not access_token:
        raise ValueError("Missing Instagram Graph API access token.")

    base = _graph_base(access_token)
    _try_extend_ig_token(base, access_token)
    target_id = _resolve_ig_user_id(base, ig_user_id, access_token)
    if not target_id:
        raise ValueError("Missing ig_user_id for classic Facebook Graph token.")

    temp_tag = ""
    stage_repo = os.environ.get("MEDIA_STAGE_REPO", "").strip()
    if not public_video_url.startswith("https://"):
        if stage_repo and local_video_path and local_video_path.exists():
            public_video_url, temp_tag = stage_temp_github_url(local_video_path, stage_repo)
        else:
            raise ValueError(
                "Instagram API requires a public https:// URL for video_url "
                "(set public_media_base_url in config/channels.json or MEDIA_STAGE_REPO env)."
            )

    try:
        # 1) Create Reels container
        r = requests.post(
            f"{base}/{target_id}/media",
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
                f"{base}/{creation_id}",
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
            f"{base}/{target_id}/media_publish",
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
    finally:
        if temp_tag and stage_repo:
            cleanup_temp_github_release(temp_tag, stage_repo)

