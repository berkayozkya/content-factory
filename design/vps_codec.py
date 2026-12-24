"""
Universal VPS / Local GPU-or-CPU FFmpeg Encoder Helper (content-factory/design/vps_codec.py)

Automatically detects NVIDIA NVENC hardware encoding on local GPU PCs, and seamlessly
falls back to fast multi-threaded CPU libx264 on any Linux or Windows VPS (no GPU required!).
Set environment variable FORCE_CPU_ENCODER=1 to force CPU mode for VPS testing.
"""
import os
import subprocess
from functools import lru_cache
from typing import List


@lru_cache(maxsize=1)
def has_nvenc() -> bool:
    if os.environ.get("FORCE_CPU_ENCODER", "").strip() in ("1", "true", "yes"):
        return False
    try:
        r = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=black:s=256x256:d=0.1",
                "-c:v", "h264_nvenc", "-pix_fmt", "yuv420p", "-f", "null", "-",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        return r.returncode == 0
    except Exception:
        return False


def get_vcodec_args(cq: int = 19) -> List[str]:
    """Returns FFmpeg video encoder args: h264_nvenc if available, else fast VPS-ready libx264."""
    if has_nvenc():
        return ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", str(cq), "-b:v", "0"]
    preset = os.environ.get("VPS_X264_PRESET", "veryfast")
    crf = os.environ.get("VPS_X264_CRF", "20")
    threads = os.environ.get("VPS_FFMPEG_THREADS", "0")
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-threads", str(threads)]


def encoder_label() -> str:
    return "NVENC GPU" if has_nvenc() else f"CPU libx264 ({os.environ.get('VPS_X264_PRESET', 'veryfast')})"
