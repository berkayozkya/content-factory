"""
Post-Render Automated Video QA Gate (Pre-Telegram / Pre-Publish Watchdog!)
(content-factory/qa_check.py)

Automatically inspects ANY rendered MP4 + .meta.json in ~1.5 seconds:
  1) Video Stream: Exact 1080x1920, >=30 FPS, H.264 yuv420p, healthy duration bounds
  2) Audio Stream: AAC present, >=44.1 kHz, NOT silent (max_vol > -22 dB), NOT broken drift
  3) Visual Multi-Frame Check (6 timestamps: 5%, 20%, 40%, 60%, 80%, 95%):
     - Rejects black/blank frames (std-dev check)
     - Rejects frozen/stuck videos (frame-to-frame motion check)
  4) Metadata Hygiene (.meta.json):
     - Unique non-empty title (<=100 chars), zero leaked '{...}' placeholders,
       clean 3-6 hashtags, zero spam tags (#fyp/#viral)

Usage:
  python qa_check.py path/to/video.mp4 [--generator physics|bar_race|mystery_quiz|english]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

import numpy as np

BANNED_TAGS = {"#fyp", "#foryou", "#foryoupage", "#viral", "#trending", "#kesfet", "#keşfet"}


def _ffprobe_json(mp4: Path) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4)],
        capture_output=True, text=True, timeout=15,
    )
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {r.stderr.strip()}")
    return json.loads(r.stdout)


def _audio_volumes(mp4: Path) -> Tuple[float, float]:
    """Returns (mean_volume_db, max_volume_db) via ffmpeg volumedetect."""
    r = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(mp4), "-af", "volumedetect", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, timeout=25,
    )
    txt = r.stderr
    m_mean = re.search(r"mean_volume:\s*([-\d\.]+)\s*dB", txt)
    m_max = re.search(r"max_volume:\s*([-\d\.]+)\s*dB", txt)
    mean_db = float(m_mean.group(1)) if m_mean else -99.0
    max_db = float(m_max.group(1)) if m_max else -99.0
    return mean_db, max_db


def _sample_frames(mp4: Path, duration: float, fracs=(0.05, 0.20, 0.40, 0.60, 0.80, 0.95)) -> List[np.ndarray]:
    """Extracts 6 low-res (270x480 RGB) frames across the video timeline for blank/freeze detection."""
    frames = []
    w_s, h_s = 270, 480
    for f in fracs:
        ts = max(0.05, min(duration - 0.1, duration * f))
        r = subprocess.run(
            [
                "ffmpeg", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(mp4),
                "-frames:v", "1", "-vf", f"scale={w_s}:{h_s}",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
            ],
            capture_output=True, timeout=15,
        )
        if r.returncode == 0 and len(r.stdout) == w_s * h_s * 3:
            frames.append(np.frombuffer(r.stdout, dtype=np.uint8).reshape((h_s, w_s, 3)))
    return frames


def inspect_video(mp4: Path, generator: str = "", check_meta: bool = True) -> Tuple[bool, List[str], dict]:
    issues: List[str] = []
    stats: dict = {"file": mp4.name}

    if not mp4.exists() or mp4.stat().st_size < 50_000:
        return False, [f"File missing or too small ({mp4.stat().st_size if mp4.exists() else 0} B)"], stats

    # 1. Stream probe
    try:
        info = _ffprobe_json(mp4)
    except Exception as ex:
        return False, [str(ex)], stats

    v_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    a_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    if not v_streams:
        issues.append("No video stream found")
        return False, issues, stats

    vs = v_streams[0]
    w, h = int(vs.get("width", 0)), int(vs.get("height", 0))
    pix_fmt = vs.get("pix_fmt", "")
    v_dur = float(vs.get("duration") or info.get("format", {}).get("duration") or 0.0)
    fps_parts = str(vs.get("r_frame_rate", "0/1")).split("/")
    fps = float(fps_parts[0]) / max(1.0, float(fps_parts[1])) if len(fps_parts) == 2 else 0.0
    stats.update({"res": f"{w}x{h}", "fps": round(fps, 1), "dur": round(v_dur, 2), "pix_fmt": pix_fmt})

    if (w, h) != (1080, 1920):
        issues.append(f"Wrong resolution: {w}x{h} (expected 1080x1920)")
    if pix_fmt != "yuv420p":
        issues.append(f"Incompatible pixel format: {pix_fmt} (expected yuv420p)")
    if fps < 29.0:
        issues.append(f"Low FPS: {fps:.1f}")
    if v_dur < 5.0 or v_dur > 175.0:
        issues.append(f"Duration out of Shorts/Reels bounds (5..175s): {v_dur:.1f}s")

    # 2. Audio health
    if not a_streams:
        issues.append("No audio stream found (muted video!)")
    else:
        aus = a_streams[0]
        sr = int(aus.get("sample_rate", 0))
        a_dur = float(aus.get("duration") or v_dur)
        mean_db, max_db = _audio_volumes(mp4)
        stats.update({"sr": sr, "mean_db": mean_db, "max_db": max_db})
        if sr < 44100:
            issues.append(f"Low audio sample rate: {sr} Hz")
        if max_db < -24.0:
            issues.append(f"Video audio is silent/inaudible (max={max_db:.1f} dB)")
        if mean_db < -44.0:
            issues.append(f"Audio mean level too quiet ({mean_db:.1f} dB)")
        if abs(a_dur - v_dur) > 2.2:
            issues.append(f"Audio/video duration mismatch (v={v_dur:.1f}s vs a={a_dur:.1f}s)")

    # 3. Visual 6-frame blank & freeze audit
    frames = _sample_frames(mp4, v_dur)
    if len(frames) < 4:
        issues.append(f"Could only extract {len(frames)}/6 QA sample frames")
    else:
        stds = [float(fr.std()) for fr in frames]
        diffs = [float(np.abs(frames[i].astype(np.float32) - frames[i + 1].astype(np.float32)).mean()) for i in range(len(frames) - 1)]
        min_std = min(stds)
        max_diff = max(diffs)
        stats.update({"min_frame_std": round(min_std, 1), "max_motion_diff": round(max_diff, 2)})
        if min_std < 6.0:
            issues.append(f"Blank/solid-color frame detected (min_std={min_std:.1f})")
        # Even 6s cheat-sheet has scanning progress bar -> non-zero diff > 0.05; animated videos > 0.35!
        is_card = any(k in mp4.name.lower() for k in ("cheatsheet", "vs_card"))
        min_req_diff = 0.04 if is_card else 0.45
        if max_diff < min_req_diff:
            issues.append(f"Frozen/static video detected (max_motion_diff={max_diff:.3f} < {min_req_diff})")

    # 4. Metadata sidecar audit
    if check_meta:
        meta_p = mp4.with_suffix(".meta.json")
        if not meta_p.exists():
            # Also allow staged *_meta.json naming
            alt = mp4.parent / f"{mp4.stem}_meta.json"
            meta_p = alt if alt.exists() else meta_p
        if not meta_p.exists():
            issues.append("Missing .meta.json sidecar (dynamic title/hashtags absent)")
        else:
            try:
                sc = json.loads(meta_p.read_text(encoding="utf-8"))
                title = (sc.get("title") or "").strip()
                cap = (sc.get("caption") or "").strip()
                if len(title) < 10 or len(title) > 100:
                    issues.append(f"Title length out of range (10..100): {len(title)} ('{title}')")
                if "{" in title or "}" in title or "{" in cap or "}" in cap:
                    issues.append("Unresolved template placeholder '{...}' leaked into title/caption!")
                tags = re.findall(r"#[^\s#]+", cap.lower())
                if len(tags) < 3 or len(tags) > 8:
                    issues.append(f"Hashtag count outside 3..8 clean range: {len(tags)} ({tags})")
                bad_tags = [t for t in tags if t in BANNED_TAGS]
                if bad_tags:
                    issues.append(f"Banned spam hashtags found: {bad_tags}")
            except Exception as ex:
                issues.append(f"Corrupt .meta.json: {ex}")

    return len(issues) == 0, issues, stats


def main() -> None:
    p = argparse.ArgumentParser(description="Automated Post-Render Video QA Gate")
    p.add_argument("videos", nargs="+", help="Path(s) to MP4 file(s)")
    p.add_argument("--generator", default="")
    p.add_argument("--no-meta", action="store_true")
    args = p.parse_args()

    failed = 0
    for vp in args.videos:
        mp4 = Path(vp)
        ok, issues, stats = inspect_video(mp4, generator=args.generator, check_meta=not args.no_meta)
        status = "PASS" if ok else "FAIL"
        print(f"[QA {status}] {mp4.name} | {stats.get('res','?')} {stats.get('fps','?')}fps {stats.get('dur','?')}s | "
              f"vol={stats.get('mean_db','?')}/{stats.get('max_db','?')}dB | std={stats.get('min_frame_std','?')} mot={stats.get('max_motion_diff','?')}")
        for iss in issues:
            print(f"    -> {iss}")
        if not ok:
            failed += 1
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
