"""
Official Meta Instagram Reels Publisher (Multi-Tier Zero-Cost Staging + Faststart Remux!)
(content-factory/publisher/upload_instagram.py)

Automatically ensures Instagram-compliant MP4 (-movflags +faststart, 48 kHz stereo AAC) and
publishes via Meta's official Graph API v21.0 Reels pipeline using:
  1) Explicit `public_video_url` (if configured)
  2) `MEDIA_STAGE_REPO` temporary GitHub Release (auto-deleted immediately after publish)
  3) 1-hour auto-expiring `litterbox.catbox.moe` direct HTTPS MP4 URL (`video_url` route)
  4) Direct binary fallback via Meta `rupload.facebook.com` (`upload_type=resumable`)
"""
import os
import secrets
import shutil
import subprocess
import tempfile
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


def _prepare_ig_mp4(src: Path) -> tuple[Path, Optional[Path]]:
    """Fast lossless video copy + 48kHz stereo AAC + faststart moov atom for 100% Meta compatibility."""
    if not shutil.which("ffmpeg"):
        return src, None
    tmp_dir = Path(tempfile.mkdtemp(prefix="ig_remux_"))
    out = tmp_dir / src.name
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src),
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart",
                str(out),
            ],
            check=True,
            timeout=60,
        )
        if out.exists() and out.stat().st_size > 1024:
            return out, tmp_dir
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return src, None


def _gh_env() -> dict:
    env = dict(os.environ)
    pat = (env.get("ACTIONS_SECRETS_PAT") or env.get("MEDIA_STAGE_PAT") or "").strip()
    if pat:
        env["GH_TOKEN"] = pat
    return env


def _try_stage_github(video_path: Path, stage_repo: str) -> tuple[str, str]:
    tag = f"tmp-ig-{int(time.time())}-{secrets.token_hex(4)}"
    subprocess.run(
        ["gh", "release", "create", tag, str(video_path), "--repo", stage_repo, "--title", tag, "--notes", "temp ig stage"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        timeout=90,
        env=_gh_env(),
    )
    return f"https://github.com/{stage_repo}/releases/download/{tag}/{video_path.name}", tag


def _cleanup_github_release(tag: str, stage_repo: str) -> None:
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


def _stage_litterbox(video_path: Path) -> str:
    """Uploads MP4 to 1-hour auto-expiring direct HTTPS URL for Meta async ingestion."""
    with video_path.open("rb") as f:
        r = requests.post(
            "https://litterbox.catbox.moe/resources/internals/api.php",
            data={"reqtype": "fileupload", "time": "1h"},
            files={"fileToUpload": (video_path.name, f, "video/mp4")},
            timeout=120,
        )
    url = r.text.strip()
    if r.status_code == 200 and url.startswith("https://"):
        return url
    raise RuntimeError(f"Litterbox staging failed (HTTP {r.status_code}): {url[:200]}")


def _poll_and_publish(base: str, target_id: str, creation_id: str, tok: str, poll_timeout_sec: int) -> Dict[str, str]:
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


def _probe_cover_offset_ms(video_path: Optional[Path]) -> int:
    """Picks an energetic mid-video cover frame (~35% duration, clamped 1.5s..14s) so Reels never show a blank fade-in."""
    if not video_path or not video_path.exists() or not shutil.which("ffprobe"):
        return 2500
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
            capture_output=True, text=True, timeout=10,
        )
        dur = float(r.stdout.strip())
        if dur > 2.5:
            return int(max(1500, min(14000, round(dur * 0.35 * 1000))))
    except Exception:
        pass
    return 2500


def post_first_comment(media_id: str, access_token: str, comment_text: str) -> Dict[str, str]:
    """Best-effort automated first engagement comment on an uploaded Reel (requires instagram_manage_comments)."""
    tok = access_token.strip()
    msg = comment_text.strip()
    if not tok or not media_id or not msg:
        return {"status": "skipped"}
    base = _graph_base(tok)
    try:
        r = requests.post(
            f"{base}/{media_id}/comments",
            data={"message": msg[:2000], "access_token": tok},
            timeout=20,
        )
        data = r.json() if r.content else {}
        if r.status_code == 200 and data.get("id"):
            return {"status": "posted", "comment_id": str(data["id"])}
        err = data.get("error", {}) if isinstance(data, dict) else {}
        code = err.get("code")
        if r.status_code in (400, 403) and code in (10, 190, 200, 2200, None):
            return {"status": "skipped_scope", "reason": str(err.get("message") or f"HTTP {r.status_code}")[:160]}
        return {"status": "error", "reason": str(err.get("message") or data)[:160]}
    except Exception as ex:
        return {"status": "error", "reason": str(ex)[:160]}


def upload_reel(
    ig_user_id: str,
    access_token: str,
    public_video_url: str,
    caption: str,
    share_to_feed: bool = True,
    poll_timeout_sec: int = 240,
    local_video_path: Optional[Path] = None,
    thumb_offset_ms: Optional[int] = None,
) -> Dict[str, str]:
    tok = access_token.strip()
    if not tok:
        raise ValueError("Missing Instagram Graph API access token.")

    base = _graph_base(tok)
    _try_extend_ig_token(base, tok)
    target_id = _resolve_ig_user_id(base, ig_user_id, tok)
    if not target_id:
        raise ValueError("Missing ig_user_id for Meta Graph API token.")

    remux_dir: Optional[Path] = None
    work_video = local_video_path
    if local_video_path and local_video_path.exists():
        work_video, remux_dir = _prepare_ig_mp4(local_video_path)
    cover_ms = int(thumb_offset_ms) if thumb_offset_ms is not None else _probe_cover_offset_ms(work_video)

    temp_tag = ""
    stage_repo = os.environ.get("MEDIA_STAGE_REPO", "").strip()
    staged_url = public_video_url.strip()

    try:
        # Resolve a hosted https:// video_url if not explicitly supplied
        if not staged_url.startswith("https://") and work_video and work_video.exists():
            if stage_repo:
                try:
                    staged_url, temp_tag = _try_stage_github(work_video, stage_repo)
                    print(f"[IG STAGE] GitHub Release ready -> {staged_url}", flush=True)
                except Exception as ex:
                    print(f"[IG STAGE WARN] GitHub stage failed: {ex}", flush=True)
                    staged_url = ""
            if not staged_url:
                try:
                    staged_url = _stage_litterbox(work_video)
                    print(f"[IG STAGE] Ephemeral HTTPS ready -> {staged_url}", flush=True)
                except Exception as ex:
                    print(f"[IG STAGE WARN] Litterbox stage failed: {ex}", flush=True)
                    staged_url = ""

        # Route A: Preferred Hosted video_url flow (bypasses rupload 35s ProcessingFailedError bug!)
        if staged_url.startswith("https://"):
            r = requests.post(
                f"{base}/{target_id}/media",
                data={
                    "media_type": "REELS",
                    "video_url": staged_url,
                    "caption": caption.strip()[:2150],
                    "share_to_feed": "true" if share_to_feed else "false",
                    "thumb_offset": str(cover_ms),
                    "access_token": tok,
                },
                timeout=30,
            )
            data = r.json()
            if r.status_code != 200 or "id" not in data:
                raise RuntimeError(f"Instagram container creation failed: {data}")
            return _poll_and_publish(base, target_id, data["id"], tok, poll_timeout_sec)

        # Route B: Direct binary resumable upload fallback
        if not work_video or not work_video.exists():
            raise ValueError("No valid video_url or local_video_path available for Instagram Reels.")

        r = requests.post(
            f"{base}/{target_id}/media",
            data={
                "media_type": "REELS",
                "upload_type": "resumable",
                "caption": caption.strip()[:2150],
                "share_to_feed": "true" if share_to_feed else "false",
                "thumb_offset": str(cover_ms),
                "access_token": tok,
            },
            timeout=30,
        )
        data = r.json()
        if r.status_code != 200 or "id" not in data:
            raise RuntimeError(f"Instagram resumable init failed: {data}")
        creation_id = data["id"]
        upload_uri = data.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v21.0/{creation_id}"
        mp4_bytes = work_video.read_bytes()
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
        if ur.status_code != 200:
            raise RuntimeError(f"Instagram binary upload failed (HTTP {ur.status_code}): {ur.text[:300]}")
        return _poll_and_publish(base, target_id, creation_id, tok, poll_timeout_sec)
    finally:
        if temp_tag and stage_repo:
            _cleanup_github_release(temp_tag, stage_repo)
        if remux_dir and remux_dir.exists():
            shutil.rmtree(remux_dir, ignore_errors=True)

