"""
Viral 6.8-Second 'Pause-to-Read' Turkish VS Comparison Card Engine v2 (20M @DataStatsOfficial Formula!)
(content-factory/channels/bar_race/vs_card_pro.py)

v2 Upgrades:
  1. Beat-locked staggered row reveals (0.22s..2.49s) + Verdict slam at 3.18s + ZERO progress bar (invisible loop!)
  2. Punchy 132 BPM phonk-trap 808 bassline + cowbell synth hook + synced row chimes + verdict drop!
  3. Soft emerald winner highlight pill per row + pixel-exact vertical centering + full-bleed circular square logos!
  4. Dual locked themes: 'cream' (Editorial Warm Light) & 'neon' (Midnight Studio Dark) rotating automatically!
  5. Blazing-fast NumPy pre-multiplied rendering (~4s per 60 FPS video) + 100% Universal Safe Zone (y=136..1396)!
"""
import argparse
import datetime
import json
import math
import random
import subprocess
import sys
import wave
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))
if str(CHANNEL_DIR) not in sys.path:
    sys.path.insert(0, str(CHANNEL_DIR))

from pro_ui import font, make_studio_canvas
from vps_codec import get_vcodec_args
from vs_matchups_bank import VS_MATCHUPS

FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
PACKS_DIR = FACTORY_DIR / "assets" / "packs"
OUTPUT_DIR = FACTORY_DIR / "output" / "bar_race_pro"
WORK_DIR = FACTORY_DIR / "work" / "bar_race_pro"
STATE_FILE = WORK_DIR / "vs_card_history.json"
for _d in (OUTPUT_DIR, WORK_DIR):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

CAT_HASHTAGS = {
    "ülke": "#shorts #karşılaştırma #türkiye #istatistik #bilgi",
    "futbol": "#shorts #futbol #karşılaştırma #süperlig #spor",
    "otomobil": "#shorts #otomobil #araba #karşılaştırma #bilgi",
    "teknoloji": "#shorts #teknoloji #karşılaştırma #bilgi #yapayzeka",
    "oyun": "#shorts #oyun #gaming #karşılaştırma #teknoloji",
    "şehir": "#shorts #istanbul #şehir #karşılaştırma #bilgi",
    "nba": "#shorts #nba #basketbol #karşılaştırma #spor",
}


def resolve_badge_path(spec: str) -> Tuple[str, Path]:
    """Resolves 'flag:tr' or '<pack>:<id>' to an exact bundled PNG path (fail-fast!)."""
    if not spec or ":" not in spec:
        raise FileNotFoundError(f"STRICT VS ASSET ERROR: Invalid badge spec '{spec}' (expected 'kind:code')")
    kind, code = spec.split(":", 1)
    if kind == "flag":
        p = FLAGS_DIR / f"{code.lower()}.png"
    else:
        p = PACKS_DIR / kind / f"{code.lower()}.png"
    if not p.exists():
        raise FileNotFoundError(f"STRICT VS ASSET ERROR: Missing badge PNG '{p}' for spec '{spec}'")
    return kind, p


def _is_solid_tile_icon(im_rgba: Image.Image) -> bool:
    """Detects square full-bleed brand tiles (like Samsung blue square, Amazon dark tile) so they fill the circle cleanly!"""
    w, h = im_rgba.size
    if w < 16 or h < 16:
        return False
    corners = [
        im_rgba.getpixel((2, 2)),
        im_rgba.getpixel((w - 3, 2)),
        im_rgba.getpixel((2, h - 3)),
        im_rgba.getpixel((w - 3, h - 3)),
    ]
    # All 4 corners opaque AND non-white (colored solid tile)
    for r, g, b, a in corners:
        if a < 210:
            return False
        if r > 240 and g > 240 and b > 240:
            return False
    return True


def _make_badge(label: str, spec: str, rgb: Tuple[int, int, int], diam: int = 116, dark_mode: bool = False) -> Image.Image:
    kind, p = resolve_badge_path(spec)
    if kind == "flag":
        im = Image.open(p).convert("RGB")
        sw, sh = im.size
        s = min(sw, sh)
        im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((diam, diam), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        logo = Image.open(p).convert("RGBA")
        if _is_solid_tile_icon(logo):
            # Full-bleed edge-to-edge circular crop (eliminates ugly square-inside-a-circle!)
            sw, sh = logo.size
            s = min(sw, sh)
            im = logo.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((diam, diam), Image.Resampling.LANCZOS)
        else:
            im = Image.new("RGBA", (diam, diam), (250, 251, 254, 255))
            bbox = logo.getbbox()
            if bbox:
                logo = logo.crop(bbox)
            max_d = int(diam * 0.76)
            lw, lh = logo.size
            sc = min(max_d / max(1, lw), max_d / max(1, lh))
            nw, nh = max(8, int(lw * sc)), max(8, int(lh * sc))
            logo = logo.resize((nw, nh), Image.Resampling.LANCZOS)
            im.alpha_composite(logo, dest=((diam - nw) // 2, (diam - nh) // 2))

    mask = Image.new("L", (diam, diam), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, diam - 1, diam - 1], fill=255)
    im.putalpha(mask)
    rim_fill = (24, 30, 44, 255) if dark_mode else (255, 255, 255, 255)
    rim = Image.new("RGBA", (diam + 14, diam + 14), (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse([0, 0, diam + 13, diam + 13], fill=rim_fill, outline=(*rgb, 255), width=5)
    rim.alpha_composite(im, dest=(7, 7))
    return rim


def _fit_font(d: ImageDraw.ImageDraw, txt: str, role: str, max_sz: int, max_w: int, min_sz: int = 14):
    sz = max_sz
    f = font(role, sz)
    while sz > min_sz:
        bb = d.textbbox((0, 0), txt, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 1
        f = font(role, sz)
    return f


def _draw_centered_in_box(d: ImageDraw.ImageDraw, cx: int, cy: int, txt: str, fnt, fill) -> None:
    """Pixel-exact horizontal & vertical centering using actual glyph bbox (fixes high/low vertical drift!)."""
    bb = d.textbbox((0, 0), txt, font=fnt)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    x = int(round(cx - tw / 2.0 - bb[0]))
    y = int(round(cy - th / 2.0 - bb[1]))
    d.text((x, y), txt, font=fnt, fill=fill)


def _pil_to_premul(im_rgba: Image.Image) -> Tuple[np.ndarray, np.ndarray]:
    arr = np.asarray(im_rgba, dtype=np.float32)
    a = arr[:, :, 3:4] / 255.0
    return arr[:, :, [2, 1, 0]] * a, a


def _blit_premul_alpha(frame: np.ndarray, spr: Tuple[np.ndarray, np.ndarray], x0: int, y0: int, mult: float = 1.0) -> None:
    if mult <= 0.01:
        return
    fg_pre, a = spr
    sh, sw = fg_pre.shape[:2]
    fh, fw = frame.shape[:2]
    dx1, dy1 = max(0, x0), max(0, y0)
    dx2, dy2 = min(fw, x0 + sw), min(fh, y0 + sh)
    if dx2 <= dx1 or dy2 <= dy1:
        return
    sx1, sy1 = dx1 - x0, dy1 - y0
    sx2, sy2 = sx1 + (dx2 - dx1), sy1 + (dy2 - dy1)
    roi = frame[dy1:dy2, dx1:dx2].astype(np.float32)
    a_sub = a[sy1:sy2, sx1:sx2] * mult
    fg_sub = fg_pre[sy1:sy2, sx1:sx2] * mult
    frame[dy1:dy2, dx1:dx2] = np.clip(roi * (1.0 - a_sub) + fg_sub, 0, 255).astype(np.uint8)


def synth_vs_beat(duration: float, row_times: list, verdict_t: float, seed: int) -> np.ndarray:
    """
    Viral 6.8s 132 BPM Phonk-Trap Beat:
      - Warm saturating 808 bassline (Dm Phonk progression)
      - Iconic metallic phonk cowbell/pluck 8th-note hook
      - Punchy trap kick + crisp snare/clap on beats 2 & 4 + rolling hi-hats
      - Synced ascending chimes on every stat row + triumphant brass/chord drop on Verdict!
    """
    n = int((duration + 0.25) * SR)
    out = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(seed + 19)

    beat_sec = 60.0 / 132.0  # 0.4545s per beat
    step_16 = beat_sec * 0.25

    # 1) Deep saturating 808 bassline (changes every 2 beats: D1 -> F1 -> E1 -> C1 -> Bb0 -> A0 -> D1 -> A0)
    bass_seq = [36.71, 43.65, 41.20, 32.70, 29.14, 27.50, 36.71, 27.50]
    for bi in range(int(duration / (beat_sec * 2.0)) + 1):
        bt = bi * beat_sec * 2.0
        s0 = int(bt * SR)
        bn = min(n - s0, int(beat_sec * 1.92 * SR))
        if bn <= 0:
            break
        tb = np.linspace(0, bn / SR, bn, endpoint=False)
        bf = bass_seq[bi % len(bass_seq)]
        # Slight pitch drop attack + warm harmonic saturation for audible punch on phone speakers!
        f_inst = bf * (1.0 + 0.45 * np.exp(-tb * 42.0))
        b_raw = np.sin(2 * np.pi * np.cumsum(f_inst) / SR) + 0.32 * np.sin(2 * np.pi * bf * 2.0 * tb)
        b_env = (1.0 - np.exp(-tb * 180.0)) * np.exp(-tb * 1.65)
        out[s0 : s0 + bn] += np.tanh(b_raw * 1.85) * b_env * 0.34

    # 2) Iconic crisp Phonk Cowbell / Pluck lead hook (8th-note syncopated Dm melody!)
    # D5=587.33, F5=698.46, G5=783.99, A5=880.00, E5=659.25, C5=523.25
    cow_pattern = [
        (0, 587.33), (2, 587.33), (3, 698.46), (5, 783.99), (6, 698.46), (7, 659.25),
        (8, 587.33), (10, 698.46), (11, 880.00), (13, 783.99), (14, 698.46), (15, 659.25),
    ]
    n_bars = int(math.ceil(duration / (beat_sec * 4.0)))
    for bar in range(n_bars):
        bar_t0 = bar * beat_sec * 4.0
        for step_idx, nf in cow_pattern:
            t0 = bar_t0 + step_idx * (beat_sec * 0.25)
            s0 = int(t0 * SR)
            cn = min(n - s0, int(0.16 * SR))
            if cn <= 0:
                break
            tc = np.linspace(0, cn / SR, cn, endpoint=False)
            # Crisp TR-808-inspired dual-partial phonk cowbell/pluck timbre
            sig = 0.62 * np.sin(2 * np.pi * nf * tc) + 0.38 * np.sin(2 * np.pi * (nf * 1.485) * tc)
            sig = np.tanh(sig * 1.4)
            env = (1.0 - np.exp(-tc * 420.0)) * np.exp(-tc * 20.0)
            out[s0 : s0 + cn] += sig * env * 0.145

    # 3) Trap Kick + Snare/Clap on beats 2 & 4 + crisp 16th-note rolling hi-hats
    for k in range(int(duration / step_16) + 1):
        bt = k * step_16
        s0 = int(bt * SR)
        if s0 >= n:
            break
        beat_pos = k % 16
        # Kick on steps 0, 6, 8, 10 (classic bouncy phonk pattern!)
        if beat_pos in (0, 6, 8, 10):
            kn = min(n - s0, int(0.15 * SR))
            tk = np.linspace(0, kn / SR, kn, endpoint=False)
            fk = 155.0 * np.exp(-tk * 34.0) + 46.0
            kick = np.sin(2 * np.pi * np.cumsum(fk) / SR) * np.exp(-tk * 17.0) * 0.44
            out[s0 : s0 + kn] += kick
        # Crisp Snare/Clap on beats 2 & 4 (steps 4, 12)
        if beat_pos in (4, 12):
            sn = min(n - s0, int(0.11 * SR))
            ts = np.linspace(0, sn / SR, sn, endpoint=False)
            snap = (rng.normal(0.0, 1.0, sn) * np.exp(-ts * 32.0) * 0.20 + np.sin(2 * np.pi * 210.0 * ts) * np.exp(-ts * 42.0) * 0.16)
            out[s0 : s0 + sn] += snap
        # Hi-hats every 8th + rapid 16th roll right before beat 4!
        if k % 2 == 0 or beat_pos in (13, 15):
            hn = min(n - s0, int(0.028 * SR))
            th = np.linspace(0, hn / SR, hn, endpoint=False)
            amp_h = 0.065 if (k % 4 == 2) else 0.038
            out[s0 : s0 + hn] += rng.normal(0.0, 1.0, hn) * np.exp(-th * 135.0) * amp_h

    # 4) 6 synced ascending stat-row pop chimes
    notes = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    for ri, (rt, nf) in enumerate(zip(row_times, notes)):
        s0 = int(rt * SR)
        cn = min(n - s0, int(0.22 * SR))
        if cn <= 0:
            continue
        tc = np.linspace(0, cn / SR, cn, endpoint=False)
        ch = (0.65 * np.sin(2 * np.pi * nf * tc) + 0.35 * np.sin(2 * np.pi * nf * 2.0 * tc)) * (1.0 - np.exp(-tc * 380.0)) * np.exp(-tc * 16.0) * 0.30
        out[s0 : s0 + cn] += ch

    # 5) Final Score Verdict dramatic brass/chord impact!
    s_v = int(verdict_t * SR)
    vn = min(n - s_v, int(0.75 * SR))
    if vn > 0:
        tv = np.linspace(0, vn / SR, vn, endpoint=False)
        sub_v = np.sin(2 * np.pi * (110.0 * np.exp(-tv * 6.0) + 44.0) * tv) * np.exp(-tv * 5.0) * 0.42
        env = (1.0 - np.exp(-tv * 240.0)) * np.exp(-tv * 4.2)
        chord = (
            0.38 * np.sin(2 * np.pi * 293.66 * tv)
            + 0.32 * np.sin(2 * np.pi * 440.00 * tv)
            + 0.28 * np.sin(2 * np.pi * 587.33 * tv)
            + 0.22 * np.sin(2 * np.pi * 880.00 * tv)
        ) * env * 0.44
        out[s_v : s_v + vn] += sub_v + chord

    # Seamless short 40ms edge fade so looping has zero audio click!
    fl = min(int(0.04 * SR), n // 8)
    out[:fl] *= np.linspace(0.0, 1.0, fl)
    out[-fl:] *= np.linspace(1.0, 0.0, fl)

    peak = float(np.max(np.abs(out))) + 1e-9
    return (out / peak) * 0.88


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--matchup", default="auto")
    parser.add_argument("--theme", choices=["cream", "neon", "auto", "random"], default="auto")
    args = parser.parse_args()

    st = {}
    if STATE_FILE.exists():
        try:
            st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            st = {}
    idx = int(st.get("idx", 0))
    if args.matchup != "auto":
        found = [i for i, m in enumerate(VS_MATCHUPS) if m["id"] == args.matchup]
        if not found:
            raise ValueError(f"Unknown VS matchup id: '{args.matchup}'")
        idx = found[0]
    m = VS_MATCHUPS[idx % len(VS_MATCHUPS)]
    if args.matchup == "auto":
        st["idx"] = (idx + 1) % len(VS_MATCHUPS)
        STATE_FILE.write_text(json.dumps(st, indent=2), encoding="utf-8")

    if args.theme == "auto":
        theme = "cream" if (idx % 2 == 0) else "neon"
    elif args.theme == "random":
        theme = random.choice(["cream", "neon"])
    else:
        theme = args.theme
    is_dark = (theme == "neon")

    # 15 beats @ 132 BPM = 6.82s seamless invisible loop (ZERO progress bar!)
    beat_sec = 60.0 / 132.0
    duration = round(beat_sec * 15.0, 2)  # 6.82s
    row_times = [round(0.22 + ri * beat_sec, 3) for ri in range(6)]  # 0.22s .. 2.49s
    verdict_t = round(beat_sec * 7.0, 3)  # 3.18s (slams cleanly on Beat 8!)
    n_frames = int(round(duration * FPS))
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    l_pts = sum(1 for _, _, _, w in m["rows"] if w == 0)
    r_pts = sum(1 for _, _, _, w in m["rows"] if w == 1)
    l_name, l_spec, l_rgb = m["left"]
    r_name, r_spec, r_rgb = m["right"]
    if l_pts > r_pts:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  KAZANAN: {l_name}"
        verdict_rgb = l_rgb
    elif r_pts > l_pts:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  KAZANAN: {r_name}"
        verdict_rgb = r_rgb
    else:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  BERABERE — SEN SEÇ!"
        verdict_rgb = (24, 34, 54) if is_dark else (24, 28, 36)

    # Theme Palettes (Universal Safe Zone x=64..924, y=136..1394!)
    card_x, card_w = 64, 860
    cx = card_x + card_w // 2
    yellow = (255, 212, 42)

    if is_dark:
        base = make_studio_canvas(W, H, orb1_rgb=l_rgb, orb2_rgb=r_rgb, dot_grid=True, seed=idx * 91 + 7)
        ink = (246, 250, 255)
        row_fill = (18, 24, 38, 242)
        row_edge = (72, 86, 118, 225)
        mid_fill = (28, 36, 56, 255)
        mid_edge = (96, 114, 152, 235)
        mid_txt = (204, 214, 234, 255)
        win_txt = (72, 255, 176, 255)
        win_bg = (36, 232, 148, 38)
        win_bd = (62, 246, 166, 150)
        lose_txt = (224, 230, 244, 210)
        cta_fill = (16, 22, 36, 248)
        cta_edge = (*yellow, 240)
        hdr_fill = (*yellow, 255)
        hdr_edge = (255, 255, 255, 230)
        hdr_txt = (14, 18, 28, 255)
        vs_fill = (14, 18, 28, 255)
    else:
        rng = np.random.default_rng(idx * 91 + 7)
        arr = np.full((H, W, 3), (247, 243, 234), dtype=np.float32)
        arr += rng.normal(0, 1.5, (H, W, 1)).astype(np.float32)
        base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        ink = (20, 22, 28)
        row_fill = (255, 255, 255, 252)
        row_edge = (214, 208, 196, 255)
        mid_fill = (242, 237, 226, 255)
        mid_edge = (204, 196, 182, 255)
        mid_txt = (68, 66, 62, 255)
        win_txt = (14, 134, 72, 255)
        win_bg = (22, 168, 96, 30)
        win_bd = (22, 168, 96, 128)
        lose_txt = (28, 30, 36, 220)
        cta_fill = (20, 22, 28, 248)
        cta_edge = (*yellow, 220)
        hdr_fill = (*yellow, 255)
        hdr_edge = (20, 22, 28, 255)
        hdr_txt = (20, 22, 28, 255)
        vs_fill = (20, 22, 28, 255)

    ov0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(ov0)

    # 1) Pixel-Centered Top Pill Header (y=136..190)
    d0.rounded_rectangle([cx - 262, 136, cx + 262, 190], radius=27, fill=hdr_fill, outline=hdr_edge, width=3)
    f_sub = _fit_font(d0, m["sub"], "ui_bold", 22, 488, min_sz=15)
    _draw_centered_in_box(d0, cx, 163, m["sub"], f_sub, hdr_txt)

    # 2) Team Badges + VS Emblem + Name Plates (y=204..394)
    b_left = _make_badge(l_name, l_spec, l_rgb, diam=114, dark_mode=is_dark)
    b_right = _make_badge(r_name, r_spec, r_rgb, diam=114, dark_mode=is_dark)
    lx_c, rx_c = card_x + 175, card_x + card_w - 175
    base.alpha_composite(b_left, dest=(lx_c - b_left.width // 2, 206))
    base.alpha_composite(b_right, dest=(rx_c - b_right.width // 2, 206))

    d0.rounded_rectangle([lx_c - 148, 344, lx_c + 148, 392], radius=16, fill=(*l_rgb, 255), outline=(255, 255, 255, 90) if is_dark else None, width=2 if is_dark else 0)
    f_ln = _fit_font(d0, l_name, "display", 25, 272, min_sz=16)
    _draw_centered_in_box(d0, lx_c, 368, l_name, f_ln, (255, 255, 255, 255))

    d0.rounded_rectangle([rx_c - 148, 344, rx_c + 148, 392], radius=16, fill=(*r_rgb, 255), outline=(255, 255, 255, 90) if is_dark else None, width=2 if is_dark else 0)
    f_rn = _fit_font(d0, r_name, "display", 25, 272, min_sz=16)
    _draw_centered_in_box(d0, rx_c, 368, r_name, f_rn, (255, 255, 255, 255))

    d0.ellipse([cx - 44, 236, cx + 44, 324], fill=vs_fill, outline=(*yellow, 255), width=4)
    _draw_centered_in_box(d0, cx, 280, "VS", font("display", 35), (*yellow, 255))

    # 3) Bottom Viral CTA Pill cleanly inside Safe Zone (y=1306..1386, ZERO progress bar!)
    d0.rounded_rectangle([card_x, 1306, card_x + card_w, 1386], radius=40, fill=cta_fill, outline=cta_edge, width=3)
    f_cta = _fit_font(d0, m["cta"], "ui_bold", 22, card_w - 48, min_sz=15)
    _draw_centered_in_box(d0, cx, 1346, m["cta"], f_cta, (*yellow, 255))
    base.alpha_composite(ov0)

    base_bgr = np.asarray(base.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()

    # 4) Pre-render 6 animated stat row sprites with soft emerald winner highlight pill! (y=414..1168)
    row_sprites = []
    row_h = 112
    row_pitch = 126
    for ri, (metric, lv, rv, win_i) in enumerate(m["rows"]):
        ry = 414 + ri * row_pitch
        rim = Image.new("RGBA", (card_w + 8, row_h + 8), (0, 0, 0, 0))
        dr = ImageDraw.Draw(rim)
        rcx = (card_w + 8) // 2
        rcy = (row_h + 8) // 2
        dr.rounded_rectangle([4, 4, card_w + 4, row_h + 4], radius=22, fill=row_fill, outline=row_edge, width=2)

        # Highlight winning cell with soft emerald badge!
        if win_i == 0:
            dr.rounded_rectangle([14, 14, rcx - 134, row_h - 6], radius=16, fill=win_bg, outline=win_bd, width=2)
        elif win_i == 1:
            dr.rounded_rectangle([rcx + 134, 14, card_w - 6, row_h - 6], radius=16, fill=win_bg, outline=win_bd, width=2)

        # Center Metric Pill
        dr.rounded_rectangle([rcx - 122, 28, rcx + 122, row_h - 20], radius=14, fill=mid_fill, outline=mid_edge, width=2)
        f_met = _fit_font(dr, metric, "ui_bold", 20, 224, min_sz=13)
        _draw_centered_in_box(dr, rcx, rcy, metric, f_met, mid_txt)

        lc = win_txt if win_i == 0 else lose_txt
        rc = win_txt if win_i == 1 else lose_txt
        f_lv = _fit_font(dr, lv, "display", 32, 256, min_sz=19)
        f_rv = _fit_font(dr, rv, "display", 32, 256, min_sz=19)
        _draw_centered_in_box(dr, 4 + 150, rcy, lv, f_lv, lc)
        _draw_centered_in_box(dr, card_w + 4 - 150, rcy, rv, f_rv, rc)
        row_sprites.append((ry, _pil_to_premul(rim)))

    # 5) Pre-render Final Score Verdict Pill sprite (y=1190..1278!)
    verd_h = 84
    verdict_im = Image.new("RGBA", (card_w + 8, verd_h + 8), (0, 0, 0, 0))
    dv = ImageDraw.Draw(verdict_im)
    dv.rounded_rectangle([4, 4, card_w + 4, verd_h + 4], radius=24, fill=(*verdict_rgb, 255), outline=(*yellow, 255), width=4)
    f_verd = _fit_font(dv, verdict_txt, "display", 30, card_w - 52, min_sz=18)
    _draw_centered_in_box(dv, (card_w + 8) // 2, (verd_h + 8) // 2, verdict_txt, f_verd, (255, 255, 255, 255))
    verdict_spr = _pil_to_premul(verdict_im)
    verd_y = 1190

    raw_mp4 = WORK_DIR / f"vs_{m['id']}_{theme}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[VS Card v2 | {m['id']} | {theme.upper()}] Rendering 60 FPS ({duration:.2f}s, {verdict_txt})...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            frame = base_bgr.copy()

            # Beat-locked staggered stat row glides!
            for ri, (ry, rspr) in enumerate(row_sprites):
                rt = t_s - row_times[ri]
                if rt <= 0:
                    continue
                p = min(1.0, rt / 0.22)
                e = 1.0 - (1.0 - p) ** 3
                y_off = int((1.0 - e) * 26)
                _blit_premul_alpha(frame, rspr, card_x - 4, ry + y_off - 4, mult=e)

            # Final Score Verdict slam + subtle light sheen sweep!
            vt = t_s - verdict_t
            if vt > 0:
                vp = min(1.0, vt / 0.24)
                ve = 1.0 - (1.0 - vp) ** 3
                vy_off = int((1.0 - ve) * 24)
                _blit_premul_alpha(frame, verdict_spr, card_x - 4, verd_y + vy_off - 4, mult=ve)
                if ve >= 0.99:
                    sweep_u = ((vt - 0.24) * 0.72) % 1.45
                    if sweep_u <= 1.05:
                        sx_c = int(card_x + sweep_u * card_w)
                        sx1 = max(card_x + 12, sx_c - 48)
                        sx2 = min(card_x + card_w - 12, sx_c + 48)
                        if sx2 > sx1:
                            roi_s = frame[verd_y + 6 : verd_y + verd_h - 6, sx1:sx2].astype(np.float32)
                            frame[verd_y + 6 : verd_y + verd_h - 6, sx1:sx2] = np.clip(roi_s * 0.80 + 255.0 * 0.20, 0, 255).astype(np.uint8)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = synth_vs_beat(duration, row_times, verdict_t, idx)
    norm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
    wav_path = WORK_DIR / f"vs_{m['id']}_{theme}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(norm.tobytes())

    out_mp4 = OUTPUT_DIR / f"vs_card_{m['id']}_{theme}_{ts}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(raw_mp4), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{duration:.2f}", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    tags = CAT_HASHTAGS.get(m.get("category", "ülke"), CAT_HASHTAGS["ülke"])
    dyn_title = f"{m['title']} — Hangisi Kazandı? ({l_pts}–{r_pts}) #shorts"[:96]
    dyn_caption = f"{m['title']} karşılaştırması! {m['cta']}\n\n{tags}"
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "matchup": m["id"], "category": m.get("category", ""), "theme": theme}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[VS Card v2 | {m['id']} | {theme.upper()}] DONE ({duration:.2f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
