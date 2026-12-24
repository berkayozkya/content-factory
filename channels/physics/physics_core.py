"""
PRO Physics Automation Core (content-factory/channels/physics/physics_core.py)
Supports locked-in PRO Brand Themes:
  - 'obsidian' (Theme A: Obsidian Glass — Apple/Linear dark glass, Outfit ExtraBold, JetBrains Mono, Cyan/Magenta HDR)
  - 'cyber'    (Theme C: Cyber Arcade HUD — Tactical lime/cyan brackets, Bebas Neue, scanlines, arcade telemetry)
Zero cv2.putText anywhere — 100% Google Fonts + Frosted Glass + 60 FPS RTX 4070 NVENC!
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import wave
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

PHYSICS_DIR = Path(__file__).resolve().parent
FACTORY_DIR = PHYSICS_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))

from pro_ui import (
    PALETTE,
    draw_centered_text,
    draw_eyebrow_pill,
    draw_glass_card,
    font,
    make_studio_canvas,
)

OUTPUT_DIR = FACTORY_DIR / "output" / "physics_pro"
WORK_DIR = FACTORY_DIR / "work" / "physics_pro"
FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
STATE_FILE = WORK_DIR / "physics_pro_history.json"

for _d in (OUTPUT_DIR, WORK_DIR, FLAGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

COUNTRIES = [
    ("us", "USA",       (60, 110, 235)),
    ("tr", "TURKEY",    (230, 35, 45)),
    ("br", "BRAZIL",    (35, 200, 95)),
    ("jp", "JAPAN",     (245, 70, 90)),
    ("de", "GERMANY",   (255, 200, 20)),
    ("fr", "FRANCE",    (65, 130, 255)),
    ("gb", "UK",        (220, 55, 85)),
    ("it", "ITALY",     (50, 210, 120)),
    ("es", "SPAIN",     (255, 175, 20)),
    ("ar", "ARGENTINA", (105, 195, 255)),
    ("kr", "KOREA",     (120, 165, 255)),
    ("mx", "MEXICO",    (45, 185, 100)),
    ("in", "INDIA",     (255, 155, 40)),
    ("ca", "CANADA",    (245, 55, 65)),
    ("au", "AUSTRALIA", (70, 125, 240)),
    ("pt", "PORTUGAL",  (45, 175, 90)),
]

MELODIES = [
    [220.00, 329.63, 246.94, 329.63, 261.63, 329.63, 293.66, 329.63,
     329.63, 440.00, 392.00, 440.00, 349.23, 440.00, 329.63, 392.00],
    [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25,
     587.33, 523.25, 440.00, 392.00, 329.63, 293.66],
    [293.66, 349.23, 440.00, 523.25, 587.33, 523.25, 440.00, 349.23,
     261.63, 329.63, 392.00, 523.25, 493.88, 392.00, 329.63, 293.66],
]


def parse_theme_arg(default_theme: str = "random") -> str:
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default=default_theme)
    args, _ = parser.parse_known_args()
    return args.theme


def next_episode(format_key: str, theme_arg: str = "random") -> Tuple[int, int, str, str]:
    """Returns (ep_num, seed, timestamp, resolved_theme) randomly choosing obsidian/cyber when random/auto."""
    import random as _rnd
    state = {}
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            state = {}
    ep = int(state.get(format_key, 0)) + 1
    state[format_key] = ep
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    resolved = theme_arg if theme_arg in ("obsidian", "cyber") else _rnd.choice(["obsidian", "cyber"])
    seed = ep * 977 + sum(ord(c) for c in format_key) * 19
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return ep, seed, ts, resolved


# ---------------------------------------------------------------------------
# PRO Theme A (Obsidian Glass) & Theme C (Cyber Arcade HUD) Assets
# ---------------------------------------------------------------------------

def build_theme_backdrop(theme: str, seed: int = 42) -> np.ndarray:
    """Returns a 1080x1920 BGR studio backdrop matching Theme A (Obsidian) or Theme C (Cyber)."""
    if theme == "cyber":
        im = make_studio_canvas(W, H, orb1_rgb=(36, 255, 145), orb2_rgb=(0, 200, 255), dot_grid=False, grain=True, seed=seed)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for sy in range(0, H, 8):
            d.line([(0, sy), (W, sy)], fill=(0, 0, 0, 36), width=2)
        im = Image.alpha_composite(im, ov).convert("RGB")
    else:
        im = make_studio_canvas(W, H, orb1_rgb=(56, 217, 255), orb2_rgb=(255, 92, 118), dot_grid=True, grain=True, seed=seed).convert("RGB")
    return np.asarray(im, dtype=np.uint8)[:, :, ::-1].copy()


def build_theme_hud_overlay(
    theme: str,
    eyebrow: str,
    title_l1: str,
    title_l2: str,
    footer_cta: str,
    show_telemetry: bool = True,
    show_eyebrow: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Pre-renders the crisp PRO Google-Fonts header, optional eyebrow, corner frame (Cyber) /
    optional glass telemetry card shell, and eye-catching footer CTA as (hud_bgr_float32, hud_alpha_01).
    """
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    if theme == "cyber":
        lime = (74, 255, 142)
        cyan = (0, 224, 255)
        d = ImageDraw.Draw(canvas)
        m, L = 44, 52
        for (x, y, sx, sy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
            d.line([(x, y), (x + sx * L, y)], fill=(*lime, 225), width=4)
            d.line([(x, y), (x, y + sy * L)], fill=(*lime, 225), width=4)

        if show_eyebrow and eyebrow:
            draw_centered_text(d, W // 2, 92, f"[ {eyebrow.upper()} ]", font("mono", 23), (*lime, 240))
            t1_y, t2_y = 138, 248
        else:
            t1_y, t2_y = 112, 234

        draw_centered_text(d, W // 2, t1_y, title_l1.upper(), font("condensed", 112 if not show_eyebrow else 104), (255, 255, 255, 255))
        draw_centered_text(d, W // 2, t2_y, title_l2.upper(), font("mono", 27 if not show_eyebrow else 23), (*cyan, 245))

        if show_telemetry:
            d.rectangle([72, 1510, W - 72, 1675], fill=(8, 18, 16, 215), outline=(*lime, 190), width=2)
            d.rectangle([72, 1510, 86, 1675], fill=(*lime, 255))
            d.line([(395, 1538), (395, 1648)], fill=(*lime, 65), width=2)
            d.line([(695, 1538), (695, 1648)], fill=(*lime, 65), width=2)
            draw_centered_text(d, W // 2, 1738, f"{footer_cta.upper()} >>", font("mono", 24), (*lime, 225))
        else:
            # High-impact cyber CTA bar elevated cleanly above Shorts/Reels UI zone
            cta_txt = f">>  {footer_cta.upper()}  <<"
            f_cta = font("mono", 27)
            bb = d.textbbox((0, 0), cta_txt, font=f_cta)
            tw = bb[2] - bb[0]
            bx1 = max(72, W // 2 - tw // 2 - 44)
            bx2 = min(W - 72, W // 2 + tw // 2 + 44)
            by1, by2 = 1522, 1612
            d.rectangle([bx1, by1, bx2, by2], fill=(10, 26, 22, 232), outline=(*lime, 235), width=3)
            d.rectangle([bx1, by1, bx1 + 12, by2], fill=(*lime, 255))
            d.rectangle([bx2 - 12, by1, bx2, by2], fill=(*lime, 255))
            draw_centered_text(d, W // 2, by1 + 29, cta_txt, f_cta, (*lime, 255))
    else:
        if show_eyebrow and eyebrow:
            y_after = draw_eyebrow_pill(canvas, W // 2, 92, eyebrow, PALETTE["cyan"])
            t1_y, t2_y = y_after + 18, y_after + 90
        else:
            t1_y, t2_y = 112, 194

        d = ImageDraw.Draw(canvas)
        f1_sz = 74 if not show_eyebrow else 66
        while f1_sz > 38 and (d.textbbox((0, 0), title_l1, font=font("display", f1_sz))[2]) > W - 110:
            f1_sz -= 4
        f2_sz = 58 if not show_eyebrow else 56
        while f2_sz > 32 and (d.textbbox((0, 0), title_l2, font=font("display", f2_sz))[2]) > W - 110:
            f2_sz -= 4
        draw_centered_text(d, W // 2, t1_y, title_l1, font("display", f1_sz), (*PALETTE["text_primary"], 255))
        draw_centered_text(d, W // 2, t2_y, title_l2, font("display", f2_sz), (*PALETTE["cyan"], 255))

        if show_telemetry:
            draw_glass_card(canvas, (72, 1498, W - 72, 1690), radius=30, accent_rgb=PALETTE["cyan"])
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.line([(390, 1534), (390, 1656)], fill=(255, 255, 255, 34), width=2)
            od.line([(690, 1534), (690, 1656)], fill=(255, 255, 255, 34), width=2)
            draw_centered_text(od, W // 2, 1744, footer_cta, font("ui_semi", 27), (*PALETTE["text_muted"], 235))
            canvas.alpha_composite(ov)
        else:
            # Sleek luminous glass CTA pill cleanly above Shorts/Reels UI zone
            f_cta = font("ui_bold", 30)
            tmp_bb = d.textbbox((0, 0), footer_cta.upper(), font=f_cta)
            tw = tmp_bb[2] - tmp_bb[0]
            bx1 = max(72, W // 2 - tw // 2 - 54)
            bx2 = min(W - 72, W // 2 + tw // 2 + 54)
            by1, by2 = 1520, 1614
            draw_glass_card(canvas, (bx1, by1, bx2, by2), radius=47, fill_rgb=(16, 26, 48), fill_alpha=228, accent_rgb=PALETTE["cyan"])
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            draw_centered_text(od, W // 2, by1 + 28, footer_cta.upper(), f_cta, (*PALETTE["text_primary"], 255))
            canvas.alpha_composite(ov)

    arr = np.asarray(canvas, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def stamp_telemetry_3col(
    frame_bgr: np.ndarray,
    theme: str,
    col1: Tuple[str, str, Tuple[int, int, int]],
    col2: Tuple[str, str, Tuple[int, int, int]],
    col3: Tuple[str, str, Tuple[int, int, int]],
) -> None:
    """
    Renders razor-sharp Google Fonts (JetBrains Mono / Bebas Neue) 3-column live numbers directly into
    the bottom telemetry card crop (only 936x180 px -> <0.6ms/frame, zero cv2.putText!).
    Colors passed as RGB tuples.
    """
    y1, y2 = 1505, 1685
    x1, x2 = 72, W - 72
    roi_rgb = frame_bgr[y1:y2, x1:x2, ::-1]
    pil = Image.fromarray(roi_rgb).convert("RGBA")
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    is_cyber = theme == "cyber"
    lbl_col = (145, 195, 175, 235) if is_cyber else (*PALETTE["text_muted"], 235)
    val_font = font("condensed", 68) if is_cyber else font("mono", 48)
    lbl_font = font("mono", 20) if is_cyber else font("mono", 21)

    centers = [170, 468, 766]
    for xc, (lbl, val, vrgb) in zip(centers, [col1, col2, col3]):
        draw_centered_text(d, xc, 24 if is_cyber else 26, lbl, lbl_font, lbl_col)
        draw_centered_text(d, xc, 64 if is_cyber else 72, val, val_font, (*vrgb, 255))

    out_rgb = np.asarray(Image.alpha_composite(pil, ov).convert("RGB"), dtype=np.uint8)
    frame_bgr[y1:y2, x1:x2] = out_rgb[:, :, ::-1]


def stamp_center_banner(
    frame_bgr: np.ndarray,
    theme: str,
    eyebrow: str,
    big_text: str,
    accent_rgb: Tuple[int, int, int],
    cy: int = 1040,
) -> None:
    """Stamps a crisp PRO frosted-glass or cyber victory banner using Google Fonts."""
    bw, bh = 740, 170
    x1, y1 = (W - bw) // 2, cy - bh // 2
    x2, y2 = x1 + bw, y1 + bh
    roi_rgb = frame_bgr[y1:y2, x1:x2, ::-1]
    pil = Image.fromarray(roi_rgb).convert("RGBA")
    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rad = 6 if theme == "cyber" else 28
    bg_c = (8, 20, 18, 235) if theme == "cyber" else (14, 18, 34, 235)
    d.rounded_rectangle([2, 2, bw - 3, bh - 3], radius=rad, fill=bg_c, outline=(*accent_rgb, 230), width=4)
    draw_centered_text(d, bw // 2, 24, eyebrow.upper(), font("mono", 22), (*accent_rgb, 255))
    big_f = font("condensed", 82) if theme == "cyber" else font("display", 56)
    draw_centered_text(d, bw // 2, 66 if theme == "cyber" else 74, big_text, big_f, (255, 255, 255, 255))
    out_rgb = np.asarray(Image.alpha_composite(pil, ov).convert("RGB"), dtype=np.uint8)
    frame_bgr[y1:y2, x1:x2] = out_rgb[:, :, ::-1]


def apply_fast_bloom(frame_bgr: np.ndarray, strength: float = 0.44) -> np.ndarray:
    small = cv2.resize(frame_bgr, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bright = np.clip(small.astype(np.int16) - 92, 0, 255).astype(np.uint8)
    blurred = cv2.GaussianBlur(bright, (25, 25), 0)
    bloom = cv2.resize(blurred, (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.addWeighted(frame_bgr, 1.0, bloom, strength, 0)


def make_circular_flag_sprite(code: str, radius: int, fallback_rgb: Tuple[int, int, int]) -> Tuple[np.ndarray, np.ndarray]:
    size = radius * 2
    p = FLAGS_DIR / f"{code}.png"
    if p.exists():
        im = Image.open(p).convert("RGB")
        sw, sh = im.size
        s = min(sw, sh)
        im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((size, size), Image.Resampling.LANCZOS)
    else:
        im = Image.new("RGB", (size, size), fallback_rgb)
    rgb = np.asarray(im, dtype=np.uint8)
    bgr = rgb[:, :, ::-1].copy()
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dist = np.sqrt((xx - radius + 0.5) ** 2 + (yy - radius + 0.5) ** 2)
    mask = np.clip((radius - dist) * 1.4, 0.0, 1.0).astype(np.float32)
    rim = (dist >= radius - 3.5) & (dist <= radius)
    bgr[rim] = (245, 248, 255)
    return bgr.astype(np.float32), mask[:, :, None]


def blit_sprite(frame: np.ndarray, sprite_bgr: np.ndarray, mask: np.ndarray, cx: int, cy: int) -> None:
    sh, sw = sprite_bgr.shape[:2]
    x1, y1 = cx - sw // 2, cy - sh // 2
    x2, y2 = x1 + sw, y1 + sh
    fx1, fy1 = max(0, x1), max(0, y1)
    fx2, fy2 = min(frame.shape[1], x2), min(frame.shape[0], y2)
    if fx2 <= fx1 or fy2 <= fy1:
        return
    sx1, sy1 = fx1 - x1, fy1 - y1
    sx2, sy2 = sx1 + (fx2 - fx1), sy1 + (fy2 - fy1)
    roi = frame[fy1:fy2, fx1:fx2].astype(np.float32)
    m = mask[sy1:sy2, sx1:sx2]
    sp = sprite_bgr[sy1:sy2, sx1:sx2]
    frame[fy1:fy2, fx1:fx2] = (roi * (1.0 - m) + sp * m).astype(np.uint8)


# ---------------------------------------------------------------------------
# Musical & Impact Audio Synthesis
# ---------------------------------------------------------------------------

def synth_marimba_note(freq: float, dur: float = 0.55) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 280.0)) * np.exp(-t * 5.8)
    return (
        0.62 * np.sin(2 * np.pi * freq * t)
        + 0.24 * np.sin(2 * np.pi * (freq * 2.0) * t) * np.exp(-t * 10.0)
        + 0.10 * np.sin(2 * np.pi * (freq * 4.0) * t) * np.exp(-t * 18.0)
    ) * env


def synth_pop_click(freq: float = 420.0) -> np.ndarray:
    dur = 0.085
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f = freq * np.exp(-t * 12.0)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * (1.0 - np.exp(-t * 320.0)) * np.exp(-t * 42.0) * 0.65


def synth_explosion_chord(freq: float = 440.0, dur: float = 0.85) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 200.0)) * np.exp(-t * 3.8)
    chord = (
        np.sin(2 * np.pi * freq * t)
        + 0.7 * np.sin(2 * np.pi * (freq * 1.25) * t)
        + 0.6 * np.sin(2 * np.pi * (freq * 1.5) * t)
    ) / 2.3
    rng = np.random.default_rng(int(freq * 10))
    burst = rng.normal(0, 0.18, n) * np.exp(-t * 10.0)
    return (chord * 0.8 + burst) * env


def synth_victory_fanfare() -> np.ndarray:
    dur = 1.6
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    for i, f in enumerate([261.63, 329.63, 392.00, 523.25]):
        s0 = int(i * 0.09 * SR)
        note = synth_marimba_note(f, dur=1.2)
        s1 = min(n, s0 + len(note))
        out[s0:s1] += note[: s1 - s0] * 0.65
    return out


from vps_codec import get_vcodec_args


def write_wav_and_mux(video_raw: Path, audio_arr: np.ndarray, duration_sec: float, out_mp4: Path, work_dir: Path) -> Path:
    peak = float(np.max(np.abs(audio_arr))) + 1e-9
    norm = np.clip((audio_arr / peak) * 0.88 * 32767.0, -32768, 32767).astype(np.int16)
    wav_path = work_dir / f"{out_mp4.stem}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(norm.tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(video_raw), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{duration_sec:.2f}",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


def open_nvenc_pipe(out_raw: Path) -> subprocess.Popen:
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        *get_vcodec_args(),
        "-pix_fmt", "yuv420p",
        str(out_raw),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
