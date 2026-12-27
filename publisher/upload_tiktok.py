"""
Official TikTok Content Posting API v2 Uploader — Inbox / Draft Mode (Zero Shadowban Risk!)
(content-factory/publisher/upload_tiktok.py)

Supports BOTH:
  - Raw Bearer access_token string
  - Full JSON token object (with client_key, client_secret, refresh_token) -> automatically refreshes
    the short-lived access_token using TikTok's rotating refresh_token AND immediately persists the
    rotated refresh_token back to local tokens/ and GitHub Actions Secrets (`TIKTOK_TOKEN_FIZIK`)
    so the refresh chain NEVER breaks!
"""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Dict

import requests

TIKTOK_INBOX_INIT = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
TIKTOK_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
FACTORY_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TOKEN_FILE = FACTORY_DIR / "tokens" / "tiktok_kanal_1_fizik.json"


def _persist_rotated_token(obj: dict, secret_name: str = "TIKTOK_TOKEN_FIZIK") -> None:
    """Atomically persists rotated TikTok OAuth token (never logs secret values)."""
    payload_str = json.dumps(obj, indent=2)
    os.environ[secret_name] = payload_str

    # 1) Local persistence if token file exists
    tok_file = Path(os.environ.get("TIKTOK_TOKEN_FILE", str(DEFAULT_TOKEN_FILE)))
    if tok_file.exists():
        try:
            tmp = tok_file.with_suffix(".tmp")
            tmp.write_text(payload_str, encoding="utf-8")
            tmp.replace(tok_file)
            print("[TIKTOK AUTH] Saved rotated refresh_token to local token file.", flush=True)
        except Exception as ex:
            print(f"[TIKTOK AUTH WARN] Could not save local token file: {ex}", flush=True)

    # 2) GitHub Actions Secret persistence (critical because TikTok invalidates old refresh_tokens!)
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    gh_pat = (
        os.environ.get("ACTIONS_SECRETS_PAT")
        or os.environ.get("MEDIA_STAGE_PAT")
        or os.environ.get("GH_TOKEN")
        or ""
    ).strip()
    if gh_repo and gh_pat and shutil.which("gh"):
        try:
            env = dict(os.environ)
            env["GH_TOKEN"] = gh_pat
            res = subprocess.run(
                ["gh", "secret", "set", secret_name, "--repo", gh_repo],
                input=payload_str,
                text=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=25,
                env=env,
            )
            if res.returncode == 0:
                print(f"[TIKTOK AUTH] Persisted rotated refresh_token to GitHub Secret ({secret_name}).", flush=True)
            else:
                print(f"[TIKTOK AUTH WARN] GitHub Secret update failed (rc={res.returncode}).", flush=True)
        except Exception as ex:
            print(f"[TIKTOK AUTH WARN] GitHub Secret update exception: {ex}", flush=True)


def _resolve_fresh_access_token(token_or_json: str) -> str:
    raw = token_or_json.strip()
    if not raw.startswith("{"):
        return raw
    obj = json.loads(raw)

    # Reuse still-fresh access_token when clearly within validity window (>10 min remaining)
    updated_at = int(obj.get("updated_at") or 0)
    expires_in = int(obj.get("expires_in") or 0)
    if obj.get("access_token") and updated_at > 0 and expires_in > 0:
        if time.time() < (updated_at + expires_in - 600):
            return obj["access_token"]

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
            obj["access_token"] = r["access_token"]
            if r.get("refresh_token"):
                obj["refresh_token"] = r["refresh_token"]
            if r.get("expires_in"):
                obj["expires_in"] = int(r["expires_in"])
            if r.get("refresh_expires_in"):
                obj["refresh_expires_in"] = int(r["refresh_expires_in"])
            if r.get("open_id"):
                obj["open_id"] = r["open_id"]
            obj["updated_at"] = int(time.time())
            _persist_rotated_token(obj)
            return obj["access_token"]
        else:
            err_code = r.get("error", "unknown")
            err_desc = r.get("error_description", "")
            print(f"[TIKTOK AUTH WARN] Refresh failed ({err_code}: {err_desc}); falling back to cached access_token.", flush=True)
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
