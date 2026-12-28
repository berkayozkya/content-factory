"""
Viral 20.5-Second Suspense-and-Reveal Turkish VS Comparison Duel Engine v3
(content-factory/channels/bar_race/vs_card_pro.py)

Engineered for maximum watch-time, anticipation & comment debates:
  - 60 Curated High-Debate Matchups (Countries, Super Lig & UEFA Derbies, Cars, Tech, Gaming, Cities & NBA)
  - Parameter-by-Parameter Suspense Flow (~2.73s per stat x 6 rows + Final Verdict = 20.45s @ 132 BPM):
      1. Metric drops in FIRST with bouncing '? vs ?' left-right scanner + suspense ticks (1.36s "acaba hangisi?!")
      2. Both values SLAM in with impact chime + emerald winner flash + LIVE TOP SCOREBOARD ticking up (1-0 -> 3-2!)
      3. 1.36s clean reading beat before next parameter begins
      4. Final Score Verdict banner + golden halo on winning badge + triumphant chord drop!
  - Dual rotating themes: 'cream' (Warm Editorial Light) & 'neon' (Midnight Studio Dark)
  - ZERO progress bar (invisible seamless loop) + 100% Universal Safe Zone (x=64..924, y=136..1394)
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
from typing import List, Tuple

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
    """Detects square full-bleed brand tiles (Samsung, Amazon, etc.) so they fill the circular badge cleanly."""
    w, h = im_rgba.size
    if w < 16 or h < 16:
        return False
    corners = [
        im_rgba.getpixel((2, 2)),
        im_rgba.getpixel((w - 3, 2)),
        im_rgba.getpixel((2, h - 3)),
        im_rgba.getpixel((w - 3, h - 3)),
    ]
    for r, g, b, a in corners:
        if a < 210:
            return False
        if r > 240 and g > 240 and b > 240:
            return False
    return True


def _make_badge(label: str, spec: str, rgb: Tuple[int, int, int], diam: int = 114, dark_mode: bool = False) -> Image.Image:
    kind, p = resolve_badge_path(spec)
    if kind == "flag":
        im = Image.open(p).convert("RGB")
        sw, sh = im.size
        s = min(sw, sh)
        im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((diam, diam), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        logo = Image.open(p).convert("RGBA")
        if _is_solid_tile_icon(logo):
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
    """Pixel-exact horizontal & vertical centering using actual glyph bbox."""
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


def synth_vs_suspense_audio(
    duration: float,
    beat_sec: float,
    row_appear_times: List[float],
    row_reveal_times: List[float],
    verdict_t: float,
    seed: int,
) -> np.ndarray:
    """
    20.45s 132 BPM Phonk-Trap Beat + Per-Row Suspense Ticks + Dramatic Reveal Hits + Final Verdict Chord!
    """
    n = int((duration + 0.25) * SR)
    out = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(seed + 19)
    step_16 = beat_sec * 0.25

    # 1) Clean punchy rhythmic synth-bass pluck (>= 146 Hz, crisp decay, ZERO murky sub-bass drone!)
    bass_seq = [146.83, 174.61, 164.81, 130.81, 146.83, 164.81, 174.61, 146.83]
    for bi in range(int(duration / (beat_sec * 2.0)) + 1):
        bt = bi * beat_sec * 2.0
        s0 = int(bt * SR)
        bn = min(n - s0, int(0.45 * SR))
        if bn <= 0:
            break
        tb = np.linspace(0, bn / SR, bn, endpoint=False)
        bf = bass_seq[bi % len(bass_seq)]
        b_raw = 0.72 * np.sin(2 * np.pi * bf * tb) + 0.28 * np.sin(2 * np.pi * bf * 2.0 * tb) * np.exp(-tb * 9.0)
        b_env = (1.0 - np.exp(-tb * 240.0)) * np.exp(-tb * 6.5)
        out[s0 : s0 + bn] += b_raw * b_env * 0.16

    # 2) Crisp Phonk Cowbell / Pluck lead hook (gentle energy so ticks & reveals cut cleanly through!)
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
            cn = min(n - s0, int(0.15 * SR))
            if cn <= 0:
                break
            tc = np.linspace(0, cn / SR, cn, endpoint=False)
            sig = np.tanh((0.62 * np.sin(2 * np.pi * nf * tc) + 0.38 * np.sin(2 * np.pi * (nf * 1.485) * tc)) * 1.35)
            env = (1.0 - np.exp(-tc * 420.0)) * np.exp(-tc * 21.0)
            out[s0 : s0 + cn] += sig * env * 0.115

    # 3) Trap Kick + Snare/Clap on beats 2 & 4 + rolling hi-hats
    for k in range(int(duration / step_16) + 1):
        bt = k * step_16
        s0 = int(bt * SR)
        if s0 >= n:
            break
        beat_pos = k % 16
        if beat_pos in (0, 6, 8, 10):
            kn = min(n - s0, int(0.055 * SR))
            tk = np.linspace(0, kn / SR, kn, endpoint=False)
            fk = 240.0 * np.exp(-tk * 48.0) + 155.0
            out[s0 : s0 + kn] += np.sin(2 * np.pi * np.cumsum(fk) / SR) * np.exp(-tk * 46.0) * 0.18
        if beat_pos in (4, 12):
            sn = min(n - s0, int(0.10 * SR))
            ts = np.linspace(0, sn / SR, sn, endpoint=False)
            snap = rng.normal(0.0, 1.0, sn) * np.exp(-ts * 34.0) * 0.17 + np.sin(2 * np.pi * 210.0 * ts) * np.exp(-ts * 44.0) * 0.14
            out[s0 : s0 + sn] += snap
        if k % 2 == 0 or beat_pos in (13, 15):
            hn = min(n - s0, int(0.026 * SR))
            th = np.linspace(0, hn / SR, hn, endpoint=False)
            amp_h = 0.055 if (k % 4 == 2) else 0.032
            out[s0 : s0 + hn] += rng.normal(0.0, 1.0, hn) * np.exp(-th * 138.0) * amp_h

    # 4) Per-Row Suspense Audio Cues (soft whoosh on metric appear + rising double tick + dramatic reveal slam!)
    reveal_notes = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    for ri, (ta, tr) in enumerate(zip(row_appear_times, row_reveal_times)):
        # Soft slide-in whoosh when parameter card enters
        s_w = int(ta * SR)
        wn = min(n - s_w, int(0.16 * SR))
        if wn > 0:
            tw = np.linspace(0, wn / SR, wn, endpoint=False)
            fw = 220.0 + 360.0 * (tw / (wn / SR))
            out[s_w : s_w + wn] += np.sin(2 * np.pi * np.cumsum(fw) / SR) * (np.sin(np.pi * tw / (wn / SR)) ** 1.5) * 0.18

        # Five rising suspense ticks across the full 3.0s "? vs ?" window ("acaba hangisi?!")
        for ti_k, tf in enumerate((620.0, 690.0, 760.0, 840.0, 940.0)):
            s_tk = int((ta + (ti_k + 1) * beat_sec) * SR)
            tn = min(n - s_tk, int(0.08 * SR))
            if tn > 0:
                tt = np.linspace(0, tn / SR, tn, endpoint=False)
                amp_tk = 0.20 + 0.03 * ti_k
                tick = (0.75 * np.sin(2 * np.pi * tf * tt) + 0.25 * np.sin(2 * np.pi * tf * 1.5 * tt)) * (1.0 - np.exp(-tt * 420.0)) * np.exp(-tt * 42.0) * amp_tk
                out[s_tk : s_tk + tn] += tick

        # Dramatic REVEAL IMPACT + ascending chime right when the two values slam in!
        s_r = int(tr * SR)
        rn = min(n - s_r, int(0.32 * SR))
        if rn > 0:
            t_r = np.linspace(0, rn / SR, rn, endpoint=False)
            nf = reveal_notes[ri % len(reveal_notes)]
            punch = np.sin(2 * np.pi * (240.0 * np.exp(-t_r * 28.0) + 160.0) * t_r) * np.exp(-t_r * 24.0) * 0.22
            bell = (
                0.55 * np.sin(2 * np.pi * nf * t_r)
                + 0.28 * np.sin(2 * np.pi * nf * 1.5 * t_r)
                + 0.17 * np.sin(2 * np.pi * nf * 2.0 * t_r)
            ) * (1.0 - np.exp(-t_r * 360.0)) * np.exp(-t_r * 10.5) * 0.42
            out[s_r : s_r + rn] += punch + bell

    # 5) Grand Final Verdict triumphant chord drop!
    s_v = int(verdict_t * SR)
    vn = min(n - s_v, int(1.10 * SR))
    if vn > 0:
        tv = np.linspace(0, vn / SR, vn, endpoint=False)
        sub_v = np.sin(2 * np.pi * (220.0 * np.exp(-tv * 10.0) + 150.0) * tv) * np.exp(-tv * 7.5) * 0.24
        env = (1.0 - np.exp(-tv * 220.0)) * np.exp(-tv * 2.8)
        chord = (
            0.36 * np.sin(2 * np.pi * 293.66 * tv)
            + 0.30 * np.sin(2 * np.pi * 440.00 * tv)
            + 0.28 * np.sin(2 * np.pi * 587.33 * tv)
            + 0.24 * np.sin(2 * np.pi * 880.00 * tv)
        ) * env * 0.48
        out[s_v : s_v + vn] += sub_v + chord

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

    # 120 BPM Suspense-and-Reveal Timeline (exact 3.00s suspense per parameter = 31.00s total, ZERO progress bar!):
    #   Intro (2 beats = 1.00s) ->
    #   6 rows x 9 beats (4.50s each: 3.00s '? vs ?' suspense -> REVEAL SLAM + 1.50s read beat!) ->
    #   Verdict finale hold (6 beats = 3.00s)
    beat_sec = 60.0 / 120.0  # 0.50s exact per beat
    intro_beats = 2.0
    row_beats = 9.0
    suspense_beats = 6.0  # Exact 3.00s of "Acaba hangisi?!" suspense per parameter!
    row_appear_times = [round((intro_beats + ri * row_beats) * beat_sec, 3) for ri in range(6)]
    row_reveal_times = [round((intro_beats + ri * row_beats + suspense_beats) * beat_sec, 3) for ri in range(6)]
    verdict_t = round((intro_beats + 6 * row_beats) * beat_sec, 3)  # 28.00s
    duration = round((intro_beats + 6 * row_beats + 6.0) * beat_sec, 2)  # 31.00s
    n_frames = int(round(duration * FPS))
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    l_pts = sum(1 for _, _, _, w in m["rows"] if w == 0)
    r_pts = sum(1 for _, _, _, w in m["rows"] if w == 1)
    l_name, l_spec, l_rgb = m["left"]
    r_name, r_spec, r_rgb = m["right"]
    winner_side = 0 if l_pts > r_pts else (1 if r_pts > l_pts else -1)
    if winner_side == 0:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  KAZANAN: {l_name}"
        verdict_rgb = l_rgb
    elif winner_side == 1:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  KAZANAN: {r_name}"
        verdict_rgb = r_rgb
    else:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  BERABERE — SEN SEÇ!"
        verdict_rgb = (24, 34, 54) if is_dark else (24, 28, 36)

    # Theme Palettes (Symmetrically Centered Optical-Balance Safe-Zone: x=110..970 -> cx=540 exact, y=236..1486!)
    card_x, card_w = 110, 860
    cx = card_x + card_w // 2
    yellow = (255, 212, 42)
    yellow_bgr = (yellow[2], yellow[1], yellow[0])

    if is_dark:
        base = make_studio_canvas(W, H, orb1_rgb=l_rgb, orb2_rgb=r_rgb, dot_grid=True, seed=idx * 91 + 7)
        row_fill = (18, 24, 38, 242)
        row_edge = (72, 86, 118, 225)
        susp_edge = (*yellow, 235)
        mid_fill = (28, 36, 56, 255)
        mid_edge = (96, 114, 152, 235)
        mid_txt = (204, 214, 234, 255)
        q_bg = (30, 38, 60, 220)
        q_bd = (92, 108, 146, 180)
        q_txt = (*yellow, 235)
        win_txt = (72, 255, 176, 255)
        win_bg = (36, 232, 148, 38)
        win_bd = (62, 246, 166, 155)
        lose_txt = (224, 230, 244, 210)
        cta_fill = (16, 22, 36, 248)
        cta_edge = (*yellow, 240)
        hdr_fill = (*yellow, 255)
        hdr_edge = (255, 255, 255, 230)
        hdr_txt = (14, 18, 28, 255)
        vs_fill = (14, 18, 28, 255)
        sc_fill = (16, 22, 38, 250)
        sc_edge = (*yellow, 240)
        sc_txt = (255, 255, 255, 255)
    else:
        rng = np.random.default_rng(idx * 91 + 7)
        arr = np.full((H, W, 3), (247, 243, 234), dtype=np.float32)
        arr += rng.normal(0, 1.5, (H, W, 1)).astype(np.float32)
        base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        row_fill = (255, 255, 255, 252)
        row_edge = (214, 208, 196, 255)
        susp_edge = (212, 148, 20, 255)
        mid_fill = (242, 237, 226, 255)
        mid_edge = (204, 196, 182, 255)
        mid_txt = (68, 66, 62, 255)
        q_bg = (244, 239, 228, 255)
        q_bd = (214, 204, 186, 255)
        q_txt = (182, 128, 16, 255)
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
        sc_fill = (20, 22, 28, 255)
        sc_edge = (*yellow, 255)
        sc_txt = (*yellow, 255)

    ov0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(ov0)

    # 1) Top Pill Header (y=236..290)
    d0.rounded_rectangle([cx - 262, 236, cx + 262, 290], radius=27, fill=hdr_fill, outline=hdr_edge, width=3)
    f_sub = _fit_font(d0, m["sub"], "ui_bold", 22, 488, min_sz=15)
    _draw_centered_in_box(d0, cx, 263, m["sub"], f_sub, hdr_txt)

    # 2) Team Badges + VS Circle + Wide Name Plates (leaving center 136px clean for LIVE SCOREBOARD!)
    b_left = _make_badge(l_name, l_spec, l_rgb, diam=114, dark_mode=is_dark)
    b_right = _make_badge(r_name, r_spec, r_rgb, diam=114, dark_mode=is_dark)
    lx_c, rx_c = card_x + 172, card_x + card_w - 172
    badge_cy = 306 + b_left.height // 2
    base.alpha_composite(b_left, dest=(lx_c - b_left.width // 2, 306))
    base.alpha_composite(b_right, dest=(rx_c - b_right.width // 2, 306))

    # Left & Right Name Plates cleanly flanking the center Live Scoreboard (x=cx-66..cx+66)!
    d0.rounded_rectangle([card_x + 12, 444, cx - 78, 492], radius=16, fill=(*l_rgb, 255), outline=(255, 255, 255, 90) if is_dark else None, width=2 if is_dark else 0)
    f_ln = _fit_font(d0, l_name, "display", 25, (cx - 78) - (card_x + 12) - 24, min_sz=15)
    _draw_centered_in_box(d0, (card_x + 12 + cx - 78) // 2, 468, l_name, f_ln, (255, 255, 255, 255))

    d0.rounded_rectangle([cx + 78, 444, card_x + card_w - 12, 492], radius=16, fill=(*r_rgb, 255), outline=(255, 255, 255, 90) if is_dark else None, width=2 if is_dark else 0)
    f_rn = _fit_font(d0, r_name, "display", 25, (card_x + card_w - 12) - (cx + 78) - 24, min_sz=15)
    _draw_centered_in_box(d0, (cx + 78 + card_x + card_w - 12) // 2, 468, r_name, f_rn, (255, 255, 255, 255))

    d0.ellipse([cx - 44, 336, cx + 44, 424], fill=vs_fill, outline=(*yellow, 255), width=4)
    _draw_centered_in_box(d0, cx, 380, "VS", font("display", 35), (*yellow, 255))

    # 3) Bottom Viral CTA Pill inside Safe Zone (y=1406..1486, ZERO progress bar!)
    d0.rounded_rectangle([card_x, 1406, card_x + card_w, 1486], radius=40, fill=cta_fill, outline=cta_edge, width=3)
    f_cta = _fit_font(d0, m["cta"], "ui_bold", 22, card_w - 48, min_sz=15)
    _draw_centered_in_box(d0, cx, 1446, m["cta"], f_cta, (*yellow, 255))
    base.alpha_composite(ov0)

    base_bgr = np.asarray(base.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()

    # 4) Pre-render LIVE SCOREBOARD sprites for every intermediate (ls, rs) state!
    score_cache = {}
    def get_score_sprite(ls: int, rs: int, highlight: bool = False):
        key = (ls, rs, highlight)
        if key not in score_cache:
            im_s = Image.new("RGBA", (136, 56), (0, 0, 0, 0))
            ds = ImageDraw.Draw(im_s)
            bg_c = (*yellow, 255) if highlight else sc_fill
            fg_c = (16, 20, 28, 255) if highlight else sc_txt
            ds.rounded_rectangle([4, 4, 131, 51], radius=16, fill=bg_c, outline=sc_edge, width=3)
            _draw_centered_in_box(ds, 68, 28, f"{ls} – {rs}", font("display", 28), fg_c)
            score_cache[key] = _pil_to_premul(im_s)
        return score_cache[key]

    # 5) Pre-render TWO sprites per stat row:
    #    - suspense_spr : Metric highlighted + '? vs ?' mystery pills ("Acaba hangisi?!")
    #    - reveal_spr   : Both values revealed + soft emerald highlight pill on winner!
    row_sprites = []
    row_h = 112
    row_pitch = 126
    for ri, (metric, lv, rv, win_i) in enumerate(m["rows"]):
        ry = 514 + ri * row_pitch
        rcx = (card_w + 8) // 2
        rcy = (row_h + 8) // 2

        # A) Suspense sprite (values hidden behind '?')
        sim = Image.new("RGBA", (card_w + 8, row_h + 8), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sim)
        ds.rounded_rectangle([4, 4, card_w + 4, row_h + 4], radius=22, fill=row_fill, outline=susp_edge, width=3)
        ds.rounded_rectangle([14, 14, rcx - 134, row_h - 6], radius=16, fill=q_bg, outline=q_bd, width=2)
        ds.rounded_rectangle([rcx + 134, 14, card_w - 6, row_h - 6], radius=16, fill=q_bg, outline=q_bd, width=2)
        _draw_centered_in_box(ds, 4 + 150, rcy, "?", font("display", 42), q_txt)
        _draw_centered_in_box(ds, card_w + 4 - 150, rcy, "?", font("display", 42), q_txt)
        # Highlighted Metric Pill in center
        ds.rounded_rectangle([rcx - 122, 26, rcx + 122, row_h - 18], radius=14, fill=(*yellow, 255), outline=(20, 22, 28, 255), width=2)
        f_met_s = _fit_font(ds, metric, "ui_bold", 20, 224, min_sz=13)
        _draw_centered_in_box(ds, rcx, rcy, metric, f_met_s, (20, 22, 28, 255))

        # B) Reveal sprite (both numbers + green winning highlight cell)
        rim = Image.new("RGBA", (card_w + 8, row_h + 8), (0, 0, 0, 0))
        dr = ImageDraw.Draw(rim)
        dr.rounded_rectangle([4, 4, card_w + 4, row_h + 4], radius=22, fill=row_fill, outline=row_edge, width=2)
        if win_i == 0:
            dr.rounded_rectangle([14, 14, rcx - 134, row_h - 6], radius=16, fill=win_bg, outline=win_bd, width=2)
        elif win_i == 1:
            dr.rounded_rectangle([rcx + 134, 14, card_w - 6, row_h - 6], radius=16, fill=win_bg, outline=win_bd, width=2)
        dr.rounded_rectangle([rcx - 122, 28, rcx + 122, row_h - 20], radius=14, fill=mid_fill, outline=mid_edge, width=2)
        f_met = _fit_font(dr, metric, "ui_bold", 20, 224, min_sz=13)
        _draw_centered_in_box(dr, rcx, rcy, metric, f_met, mid_txt)

        lc = win_txt if win_i == 0 else lose_txt
        rc = win_txt if win_i == 1 else lose_txt
        f_lv = _fit_font(dr, lv, "display", 32, 256, min_sz=19)
        f_rv = _fit_font(dr, rv, "display", 32, 256, min_sz=19)
        _draw_centered_in_box(dr, 4 + 150, rcy, lv, f_lv, lc)
        _draw_centered_in_box(dr, card_w + 4 - 150, rcy, rv, f_rv, rc)

        row_sprites.append((ry, win_i, _pil_to_premul(sim), _pil_to_premul(rim)))

    # 6) Final Score Verdict Pill sprite (y=1190..1274)
    verd_h = 84
    verdict_im = Image.new("RGBA", (card_w + 8, verd_h + 8), (0, 0, 0, 0))
    dv = ImageDraw.Draw(verdict_im)
    dv.rounded_rectangle([4, 4, card_w + 4, verd_h + 4], radius=24, fill=(*verdict_rgb, 255), outline=(*yellow, 255), width=4)
    f_verd = _fit_font(dv, verdict_txt, "display", 30, card_w - 52, min_sz=18)
    _draw_centered_in_box(dv, (card_w + 8) // 2, (verd_h + 8) // 2, verdict_txt, f_verd, (255, 255, 255, 255))
    verdict_spr = _pil_to_premul(verdict_im)
    verd_y = 1290

    raw_mp4 = WORK_DIR / f"vs_{m['id']}_{theme}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[VS Duel v3 | {m['id']} | {theme.upper()}] Rendering 60 FPS ({duration:.2f}s, {verdict_txt})...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            frame = base_bgr.copy()

            # Compute live scoreboard based on how many rows have revealed so far!
            cur_l, cur_r = 0, 0
            recent_score_pop = False
            for ri, (_, win_i, _, _) in enumerate(row_sprites):
                if t_s >= row_reveal_times[ri]:
                    if win_i == 0:
                        cur_l += 1
                    elif win_i == 1:
                        cur_r += 1
                    if (t_s - row_reveal_times[ri]) < 0.24 and win_i in (0, 1):
                        recent_score_pop = True
            _blit_premul_alpha(frame, get_score_sprite(cur_l, cur_r, highlight=recent_score_pop), cx - 68, 440, 1.0)

            # Render each of the 6 stat rows in its current state (Hidden -> Suspense '? vs ?' -> Revealed!)
            for ri, (ry, win_i, susp_spr, rev_spr) in enumerate(row_sprites):
                ta = row_appear_times[ri]
                tr = row_reveal_times[ri]
                if t_s < ta:
                    continue

                if t_s < tr:
                    # STAGE A: SUSPENSE PHASE ("Acaba hangisi?!")
                    st_dt = t_s - ta
                    p = min(1.0, st_dt / 0.24)
                    e = 1.0 - (1.0 - p) ** 3
                    y_off = int((1.0 - e) * 26)
                    _blit_premul_alpha(frame, susp_spr, card_x - 4, ry + y_off - 4, mult=e)

                    # Accelerating left <-> right golden spotlight across 3.0s weighing Left '?' vs Right '?'!
                    if e >= 0.92:
                        u_s = min(1.0, st_dt / 3.0)
                        phase_s = st_dt * (5.5 + 4.5 * u_s)
                        osc = math.sin(phase_s)
                        bx1 = (card_x + 12) if osc >= 0 else (cx + 132)
                        bx2 = (cx - 132) if osc >= 0 else (card_x + card_w - 12)
                        glow_a = (0.16 + 0.14 * u_s) * abs(osc)
                        roi_q = frame[ry + 12 : ry + row_h - 12, bx1:bx2].astype(np.float32)
                        frame[ry + 12 : ry + row_h - 12, bx1:bx2] = np.clip(
                            roi_q * (1.0 - glow_a) + np.array([42.0, 212.0, 255.0]) * glow_a, 0, 255
                        ).astype(np.uint8)
                else:
                    # STAGE B: REVEAL SLAM + EMERALD WINNER IMPACT FLASH!
                    rev_dt = t_s - tr
                    _blit_premul_alpha(frame, rev_spr, card_x - 4, ry - 4, mult=1.0)
                    if rev_dt < 0.30 and win_i in (0, 1):
                        fl = ((1.0 - rev_dt / 0.30) ** 2) * 0.45
                        wx1 = (card_x + 12) if win_i == 0 else (cx + 132)
                        wx2 = (cx - 132) if win_i == 0 else (card_x + card_w - 12)
                        roi_w = frame[ry + 12 : ry + row_h - 12, wx1:wx2].astype(np.float32)
                        frame[ry + 12 : ry + row_h - 12, wx1:wx2] = np.clip(
                            roi_w * (1.0 - fl) + np.array([175.0, 255.0, 190.0]) * fl, 0, 255
                        ).astype(np.uint8)

            # STAGE C: FINAL VERDICT SLAM + GOLDEN SHEEN + WINNING BADGE HALO!
            vt = t_s - verdict_t
            if vt > 0:
                vp = min(1.0, vt / 0.26)
                ve = 1.0 - (1.0 - vp) ** 3
                vy_off = int((1.0 - ve) * 26)
                _blit_premul_alpha(frame, verdict_spr, card_x - 4, verd_y + vy_off - 4, mult=ve)

                # Pulsing golden champion halo around the winning side's top circular badge!
                if winner_side in (0, 1):
                    wcx = lx_c if winner_side == 0 else rx_c
                    pulse = 0.5 + 0.5 * math.sin(vt * 8.0)
                    r_halo = int(68 + 6 * pulse)
                    cv2.circle(frame, (wcx, badge_cy), r_halo, yellow_bgr, 4, cv2.LINE_AA)
                    cv2.circle(frame, (wcx, badge_cy), r_halo + 8, (140, 228, 255), 2, cv2.LINE_AA)

                if ve >= 0.99:
                    sweep_u = ((vt - 0.26) * 0.78) % 1.45
                    if sweep_u <= 1.05:
                        sx_c = int(card_x + sweep_u * card_w)
                        sx1 = max(card_x + 12, sx_c - 52)
                        sx2 = min(card_x + card_w - 12, sx_c + 52)
                        if sx2 > sx1:
                            roi_s = frame[verd_y + 6 : verd_y + verd_h - 6, sx1:sx2].astype(np.float32)
                            frame[verd_y + 6 : verd_y + verd_h - 6, sx1:sx2] = np.clip(roi_s * 0.78 + 255.0 * 0.22, 0, 255).astype(np.uint8)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = synth_vs_suspense_audio(duration, beat_sec, row_appear_times, row_reveal_times, verdict_t, idx)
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
    hooks = [
        "Sonuç Şaşırtacak!",
        "Hangisi Daha Güçlü?",
        "6 Kritere Göre Kazanan Kim?",
    ]
    dyn_title = f"{m['title']} — {hooks[idx % len(hooks)]} #shorts"[:96]
    dyn_caption = f"{m['title']} karşılaştırması! {m['cta']}\n\n{tags}"
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "matchup": m["id"], "category": m.get("category", ""), "theme": theme}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[VS Duel v3 | {m['id']} | {theme.upper()}] DONE ({duration:.2f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
