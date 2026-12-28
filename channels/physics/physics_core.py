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
import math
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
            draw_centered_text(d, W // 2, 226, f"[ {eyebrow.upper()} ]", font("mono", 22), (*lime, 240))
            t1_y, t2_y = 260, 348
        else:
            t1_y, t2_y = 244, 344

        draw_centered_text(d, W // 2, t1_y, title_l1.upper(), font("condensed", 96 if not show_eyebrow else 88), (255, 255, 255, 255))
        draw_centered_text(d, W // 2, t2_y, title_l2.upper(), font("mono", 25 if not show_eyebrow else 22), (*cyan, 245))

        if show_telemetry:
            d.rectangle([102, 1300, W - 102, 1440], fill=(8, 18, 16, 215), outline=(*lime, 190), width=2)
            d.rectangle([102, 1300, 116, 1440], fill=(*lime, 255))
            d.line([(394, 1322), (394, 1418)], fill=(*lime, 65), width=2)
            d.line([(686, 1322), (686, 1418)], fill=(*lime, 65), width=2)
            draw_centered_text(d, W // 2, 1458, f"{footer_cta.upper()} >>", font("mono", 22), (*lime, 225))
        else:
            # Symmetrically centered cyber CTA bar (x=102..978, y=1394..1466 -> clears right buttons & bottom caption!)
            cta_txt = f">>  {footer_cta.upper()}  <<"
            f_sz = 24
            while f_sz > 16 and (d.textbbox((0, 0), cta_txt, font=font("mono", f_sz))[2]) > 790:
                f_sz -= 2
            f_cta = font("mono", f_sz)
            bb = d.textbbox((0, 0), cta_txt, font=f_cta)
            tw = bb[2] - bb[0]
            bx1 = max(102, W // 2 - tw // 2 - 38)
            bx2 = min(W - 102, W // 2 + tw // 2 + 38)
            by1, by2 = 1394, 1466
            d.rectangle([bx1, by1, bx2, by2], fill=(10, 26, 22, 232), outline=(*lime, 235), width=3)
            d.rectangle([bx1, by1, bx1 + 10, by2], fill=(*lime, 255))
            d.rectangle([bx2 - 10, by1, bx2, by2], fill=(*lime, 255))
            draw_centered_text(d, W // 2, by1 + (by2 - by1 - f_sz) // 2 - 1, cta_txt, f_cta, (*lime, 255))
    else:
        if show_eyebrow and eyebrow:
            y_after = draw_eyebrow_pill(canvas, W // 2, 226, eyebrow, PALETTE["cyan"])
            t1_y, t2_y = y_after + 12, y_after + 76
        else:
            t1_y, t2_y = 244, 320

        d = ImageDraw.Draw(canvas)
        f1_sz = 68 if not show_eyebrow else 60
        while f1_sz > 36 and (d.textbbox((0, 0), title_l1, font=font("display", f1_sz))[2]) > W - 200:
            f1_sz -= 4
        f2_sz = 50 if not show_eyebrow else 48
        while f2_sz > 28 and (d.textbbox((0, 0), title_l2, font=font("display", f2_sz))[2]) > W - 200:
            f2_sz -= 4
        draw_centered_text(d, W // 2, t1_y, title_l1, font("display", f1_sz), (*PALETTE["text_primary"], 255))
        draw_centered_text(d, W // 2, t2_y, title_l2, font("display", f2_sz), (*PALETTE["cyan"], 255))

        if show_telemetry:
            draw_glass_card(canvas, (102, 1296, W - 102, 1444), radius=26, accent_rgb=PALETTE["cyan"])
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.line([(394, 1322), (394, 1422)], fill=(255, 255, 255, 34), width=2)
            od.line([(686, 1322), (686, 1422)], fill=(255, 255, 255, 34), width=2)
            draw_centered_text(od, W // 2, 1460, footer_cta, font("ui_semi", 24), (*PALETTE["text_muted"], 235))
            canvas.alpha_composite(ov)
        else:
            # Symmetrically centered glass CTA pill (x=102..978, y=1394..1468 -> clears right buttons & bottom caption!)
            cta_up = footer_cta.upper()
            f_sz = 26
            while f_sz > 16 and (d.textbbox((0, 0), cta_up, font=font("ui_bold", f_sz))[2]) > 784:
                f_sz -= 2
            f_cta = font("ui_bold", f_sz)
            tmp_bb = d.textbbox((0, 0), cta_up, font=f_cta)
            tw = tmp_bb[2] - tmp_bb[0]
            bx1 = max(102, W // 2 - tw // 2 - 44)
            bx2 = min(W - 102, W // 2 + tw // 2 + 44)
            by1, by2 = 1394, 1468
            draw_glass_card(canvas, (bx1, by1, bx2, by2), radius=37, fill_rgb=(16, 26, 48), fill_alpha=228, accent_rgb=PALETTE["cyan"])
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            draw_centered_text(od, W // 2, by1 + (by2 - by1 - f_sz) // 2 - 2, cta_up, f_cta, (*PALETTE["text_primary"], 255))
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
    the bottom telemetry card crop (876x140 px -> <0.6ms/frame, zero cv2.putText!).
    Colors passed as RGB tuples.
    """
    y1, y2 = 1300, 1440
    x1, x2 = 102, W - 102
    roi_rgb = frame_bgr[y1:y2, x1:x2, ::-1]
    pil = Image.fromarray(roi_rgb).convert("RGBA")
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    is_cyber = theme == "cyber"
    lbl_col = (145, 195, 175, 235) if is_cyber else (*PALETTE["text_muted"], 235)
    val_font = font("condensed", 56) if is_cyber else font("mono", 42)
    lbl_font = font("mono", 18) if is_cyber else font("mono", 19)

    centers = [146, 438, 730]
    for xc, (lbl, val, vrgb) in zip(centers, [col1, col2, col3]):
        draw_centered_text(d, xc, 18 if is_cyber else 20, lbl, lbl_font, lbl_col)
        draw_centered_text(d, xc, 52 if is_cyber else 58, val, val_font, (*vrgb, 255))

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


def _synth_brass_chord(freqs: List[float], dur: float, attack: float = 0.03) -> np.ndarray:
    """Rich detuned brass/synth chord with warm shimmer."""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t / max(0.005, attack))) * np.exp(-t * (2.1 / max(0.4, dur)))
    sig = np.zeros(n, dtype=np.float64)
    for f in freqs:
        for det in (-0.004, 0.0, 0.004):
            ff = f * (1.0 + det)
            # Soft band-limited brass harmonics
            sig += (
                0.55 * np.sin(2 * np.pi * ff * t)
                + 0.28 * np.sin(2 * np.pi * (ff * 2.0) * t)
                + 0.14 * np.sin(2 * np.pi * (ff * 3.0) * t)
                + 0.07 * np.sin(2 * np.pi * (ff * 4.0) * t)
            )
    return (sig / max(1.0, len(freqs) * 2.4)) * env


def synth_victory_fanfare() -> np.ndarray:
    """Epic stadium-style victory fanfare: sub-bass impact + heroic brass arpeggio + grand chord + firework crackles!"""
    dur = 3.2
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(777)

    # 1) Big cinematic impact sub-bass drop + cymbal crash at t=0.0
    n_drop = int(0.75 * SR)
    td = np.linspace(0, 0.75, n_drop, endpoint=False)
    f_drop = 125.0 * np.exp(-td * 4.8) + 38.0
    sub = np.sin(2 * np.pi * np.cumsum(f_drop) / SR) * (1.0 - np.exp(-td * 160.0)) * np.exp(-td * 3.6)
    out[:n_drop] += sub * 0.95

    # Bright cymbal/whoosh crash (band-flavored noise)
    n_cr = int(1.35 * SR)
    tc = np.linspace(0, 1.35, n_cr, endpoint=False)
    noise = rng.normal(0, 1.0, n_cr)
    # Simple high-pass difference for shimmering sizzle
    hi = np.diff(noise, prepend=0.0) * 0.65 + noise * 0.35
    crash = hi * (1.0 - np.exp(-tc * 120.0)) * np.exp(-tc * 3.1)
    out[:n_cr] += crash * 0.22

    # 2) Fast triumphant trumpet/marimba fanfare run (Ta-da-da-DAAA!)
    fanfare_notes = [
        (0.00, 392.00, 0.24, 0.55),  # G4
        (0.09, 523.25, 0.24, 0.65),  # C5
        (0.18, 659.25, 0.24, 0.72),  # E5
        (0.28, 783.99, 0.40, 0.80),  # G5
        (0.42, 659.25, 0.22, 0.60),  # E5
        (0.54, 1046.50, 1.60, 0.95), # C6 climax!
    ]
    for start_t, freq, ndur, amp in fanfare_notes:
        s0 = int(start_t * SR)
        note = synth_marimba_note(freq, dur=ndur) * 0.65 + _synth_brass_chord([freq, freq * 0.5], dur=ndur, attack=0.015) * 0.75
        s1 = min(n, s0 + len(note))
        out[s0:s1] += note[: s1 - s0] * amp

    # 3) Grand stadium major chord swell (C4-G4-C5-E5-G5-C6) at 0.52s
    s_ch = int(0.52 * SR)
    grand = _synth_brass_chord([261.63, 392.00, 523.25, 659.25, 783.99, 1046.50], dur=2.5, attack=0.06)
    s1 = min(n, s_ch + len(grand))
    out[s_ch:s1] += grand[: s1 - s_ch] * 0.95

    # 4) Celebratory firework pops + sparkle bursts at 0.55s, 1.05s, 1.55s, 2.05s
    for idx, ft in enumerate([0.55, 1.05, 1.55, 2.05]):
        s0 = int(ft * SR)
        fw_n = int(0.55 * SR)
        tf = np.linspace(0, 0.55, fw_n, endpoint=False)
        pop = np.sin(2 * np.pi * (160.0 * np.exp(-tf * 14.0) + 55.0) * tf) * np.exp(-tf * 18.0) * 0.55
        crackle = rng.normal(0, 1.0, fw_n) * (rng.random(fw_n) > 0.92) * np.exp(-tf * 5.2) * 0.45
        shimmer = np.sin(2 * np.pi * (1318.5 + idx * 220.0) * tf) * np.exp(-tf * 8.5) * 0.18
        fw = pop + crackle + shimmer
        s1 = min(n, s0 + fw_n)
        out[s0:s1] += fw[: s1 - s0] * 0.85

    peak = float(np.max(np.abs(out))) + 1e-9
    return (out / peak) * 1.15


class VictoryCelebration:
    """Reusable high-energy stadium celebration: sunburst rays, shockwaves, golden crown, confetti & multi-wave fireworks."""

    CONFETTI_BGR = [
        (55, 215, 255),   # Gold
        (255, 225, 60),   # Electric Cyan
        (180, 70, 255),   # Hot Magenta
        (110, 255, 130),  # Neon Lime
        (255, 255, 255),  # Pure White
        (60, 140, 255),   # Warm Orange
    ]

    def __init__(self, cx: int, cy: int, seed: int = 42):
        self.cx = cx
        self.cy = cy
        self.rng = np.random.default_rng(seed)
        self.confetti = []
        self.fireworks = []
        self.fw_waves_triggered = set()

        # Spawn 150 colorful tumbling confetti ribbons bursting from center & raining from top
        for i in range(150):
            if i < 80:
                ang = float(self.rng.uniform(0, 2 * math.pi))
                spd = float(self.rng.uniform(220, 1150))
                x, y = float(cx), float(cy)
                vx, vy = math.cos(ang) * spd, math.sin(ang) * spd - 260.0
            else:
                x = float(self.rng.uniform(40, W - 40))
                y = float(self.rng.uniform(-340, 140))
                vx = float(self.rng.uniform(-110, 110))
                vy = float(self.rng.uniform(240, 560))
            col = self.CONFETTI_BGR[i % len(self.CONFETTI_BGR)]
            self.confetti.append([
                x, y, vx, vy,
                float(self.rng.uniform(0, 360)),          # angle
                float(self.rng.uniform(-420, 420)),       # spin speed
                int(self.rng.integers(10, 22)),           # width
                int(self.rng.integers(6, 13)),            # height
                col,
            ])

    def _spawn_firework(self, fx: float, fy: float, col_bgr: Tuple[int, int, int]) -> None:
        for _ in range(58):
            ang = float(self.rng.uniform(0, 2 * math.pi))
            spd = float(self.rng.uniform(140, 760))
            life = float(self.rng.uniform(0.65, 1.35))
            c = col_bgr if self.rng.random() > 0.25 else (190, 240, 255)
            self.fireworks.append([fx, fy, math.cos(ang) * spd, math.sin(ang) * spd, life, life, c])

    def update_and_draw(
        self,
        comp: np.ndarray,
        wt: float,
        dt: float,
        theme: str,
        win_sprite: Tuple[np.ndarray, np.ndarray],
        eyebrow: str,
        winner_name: str,
        accent_rgb: Tuple[int, int, int],
        ring_bgr: Tuple[int, int, int],
        spot_y: int,
        banner_y: int,
        eyebrow_prefix: str = "CHAMPION  •  ",
        headline_override: str = "",
    ) -> None:
        # 1) Subtle stadium spotlight dim so celebration pops!
        dim = min(0.46, wt * 2.2)
        comp[:] = (comp.astype(np.float32) * (1.0 - dim)).astype(np.uint8)

        # 2) Rotating golden sunburst rays behind the champion
        ray_ov = np.zeros_like(comp)
        n_rays = 14
        rot_base = wt * 36.0
        ray_col = (45, 195, 255) if theme != "cyber" else (80, 255, 180)
        for k in range(n_rays):
            a1 = math.radians(rot_base + k * (360.0 / n_rays))
            a2 = a1 + math.radians(11.0)
            r_len = 620.0
            pts = np.array([
                [self.cx, spot_y],
                [int(self.cx + math.cos(a1) * r_len), int(spot_y + math.sin(a1) * r_len)],
                [int(self.cx + math.cos(a2) * r_len), int(spot_y + math.sin(a2) * r_len)],
            ], dtype=np.int32)
            cv2.fillConvexPoly(ray_ov, pts, ray_col, cv2.LINE_AA)
        ray_fade = min(1.0, wt * 3.5) * 0.22
        cv2.addWeighted(comp, 1.0, ray_ov, ray_fade, 0, comp)

        # 3) Three staggered expanding shockwave rings
        for delay, scol in [(0.0, (90, 230, 255)), (0.18, ring_bgr), (0.38, (255, 255, 255))]:
            et = wt - delay
            if 0.0 < et < 0.95:
                prog = et / 0.95
                rr = int(110 + prog * 520)
                thick = max(2, int(14 * (1.0 - prog)))
                al = (1.0 - prog) ** 1.4
                cv2.circle(comp, (self.cx, spot_y), rr, tuple(int(c * al) for c in scol), thick, cv2.LINE_AA)

        # 4) Multi-wave skyrocket fireworks!
        fw_schedule = [
            (0, 0.02, self.cx, spot_y, (65, 215, 255)),
            (1, 0.45, 240, 470, (190, 90, 255)),
            (2, 0.85, W - 240, 510, (90, 255, 150)),
            (3, 1.30, self.cx, 410, (55, 220, 255)),
            (4, 1.80, 280, 620, (255, 220, 75)),
            (5, 2.25, W - 280, 600, (100, 175, 255)),
        ]
        for wid, wtime, fx, fy, fcol in fw_schedule:
            if wt >= wtime and wid not in self.fw_waves_triggered:
                self.fw_waves_triggered.add(wid)
                self._spawn_firework(float(fx), float(fy), fcol)

        alive_fw = []
        for p in self.fireworks:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= (1.0 - 1.6 * dt)
            p[3] = p[3] * (1.0 - 1.6 * dt) + 320.0 * dt
            p[4] -= dt
            if p[4] > 0:
                al = p[4] / p[5]
                px, py = int(p[0]), int(p[1])
                tx, ty = int(p[0] - p[2] * 0.035), int(p[1] - p[3] * 0.035)
                col = tuple(int(c * al) for c in p[6])
                cv2.line(comp, (tx, ty), (px, py), col, max(2, int(6 * al)), cv2.LINE_AA)
                cv2.circle(comp, (px, py), max(2, int(7 * al)), (255, 255, 255) if al > 0.72 else col, -1, cv2.LINE_AA)
                alive_fw.append(p)
        self.fireworks = alive_fw

        # 5) Spring-bounce Champion Emblem + Pulsing Golden Halo + Crisp Vector Crown
        if wt < 0.42:
            p = wt / 0.42
            # Overshoot spring curve (0.2 -> 1.16 -> 1.0)
            scale = 1.0 + 0.24 * math.sin(p * math.pi * 1.45) * (1.0 - p) - (1.0 - p) ** 3 * 0.82
            scale = max(0.25, scale)
        else:
            scale = 1.0 + 0.035 * math.sin((wt - 0.42) * 7.0)

        w_sp, w_m = win_sprite
        sh, sw = w_sp.shape[:2]
        ns = max(32, int(round(sw * scale)))
        sp_scaled = cv2.resize(w_sp, (ns, ns), interpolation=cv2.INTER_LINEAR)
        m_scaled = cv2.resize(w_m, (ns, ns), interpolation=cv2.INTER_LINEAR)
        if m_scaled.ndim == 2:
            m_scaled = m_scaled[:, :, None]

        halo_r = int((ns // 2) + 14 + 6 * math.sin(wt * 9.0))
        cv2.circle(comp, (self.cx, spot_y), halo_r + 12, (35, 145, 215), 5, cv2.LINE_AA)
        cv2.circle(comp, (self.cx, spot_y), halo_r, (70, 225, 255), 9, cv2.LINE_AA)
        blit_sprite(comp, sp_scaled, m_scaled, self.cx, spot_y)

        # Crisp golden crown hovering above the champion!
        bob = int(7 * math.sin(wt * 6.5))
        cr_y = spot_y - (ns // 2) - 24 + bob
        cr_pts = np.array([
            [self.cx - 56, cr_y],
            [self.cx - 68, cr_y - 54],
            [self.cx - 26, cr_y - 26],
            [self.cx,      cr_y - 68],
            [self.cx + 26, cr_y - 26],
            [self.cx + 68, cr_y - 54],
            [self.cx + 56, cr_y],
        ], dtype=np.int32)
        cv2.fillPoly(comp, [cr_pts], (45, 210, 255), cv2.LINE_AA)
        cv2.polylines(comp, [cr_pts], True, (180, 245, 255), 4, cv2.LINE_AA)
        for jx, jy in [(self.cx - 68, cr_y - 54), (self.cx, cr_y - 68), (self.cx + 68, cr_y - 54)]:
            cv2.circle(comp, (jx, jy), 8, (255, 255, 255), -1, cv2.LINE_AA)

        # 6) Tumbling metallic confetti ribbons (drawn in foreground!)
        for c in self.confetti:
            c[0] += c[2] * dt + math.sin(wt * 5.0 + c[4]) * 45.0 * dt
            c[1] += c[3] * dt
            c[2] *= (1.0 - 1.1 * dt)
            c[3] = min(580.0, c[3] + 520.0 * dt)
            c[4] = (c[4] + c[5] * dt) % 360.0
            if c[1] > H + 30:
                c[1] = -20.0
                c[0] = float(self.rng.uniform(40, W - 40))
                c[3] = float(self.rng.uniform(220, 480))
            cx_i, cy_i = int(c[0]), int(c[1])
            if 0 <= cx_i < W and 0 <= cy_i < H:
                rad = math.radians(c[4])
                # 3D flip illusion by squashing height with cos
                hw = c[6] * 0.5
                hh = max(2.0, abs(math.cos(rad * 1.7)) * c[7] * 0.5)
                cs, sn = math.cos(rad), math.sin(rad)
                rect = np.array([
                    [cx_i + int(-hw * cs - -hh * sn), cy_i + int(-hw * sn + -hh * cs)],
                    [cx_i + int( hw * cs - -hh * sn), cy_i + int( hw * sn + -hh * cs)],
                    [cx_i + int( hw * cs -  hh * sn), cy_i + int( hw * sn +  hh * cs)],
                    [cx_i + int(-hw * cs -  hh * sn), cy_i + int(-hw * sn +  hh * cs)],
                ], dtype=np.int32)
                cv2.fillConvexPoly(comp, rect, c[8], cv2.LINE_AA)

        # 7) Golden-bordered Victory Banner with animated shine!
        gold_rgb = (255, 215, 70)
        stamp_center_banner(
            comp,
            theme,
            eyebrow=f"{eyebrow_prefix}{eyebrow}" if eyebrow_prefix else eyebrow,
            big_text=headline_override if headline_override else f"{winner_name} WINS!",
            accent_rgb=gold_rgb,
            cy=banner_y,
        )

        # 8) Brief celebratory impact flash at wt = 0..0.20s
        if wt < 0.20:
            fl = (1.0 - wt / 0.20) ** 2 * 0.52
            white = np.full_like(comp, (210, 242, 255))
            cv2.addWeighted(comp, 1.0 - fl, white, fl, 0, comp)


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


def write_video_meta(mp4_path: Path, title: str, caption: str, extra: dict = None) -> Path:
    """Writes dynamic topic-specific title/caption/hashtags sidecar next to the generated MP4."""
    payload = {"title": title.strip(), "caption": caption.strip(), **(extra or {})}
    meta_p = mp4_path.with_suffix(".meta.json")
    meta_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta_p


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
