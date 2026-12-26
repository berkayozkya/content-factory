"""
Physics Format #8 (PRO Viral Optical Challenge): "Can You Spot The Still One?"
(content-factory/channels/physics/08_spot_the_still.py)

High-Rewatch & High-Comment Visual Challenge for KineticSim Lab (Global English | 60 FPS):
  - Dense hypnotic kinetic grid (48-63 precision moving/spinning geometric shapes) where
    EXACTLY ONE shape is frozen completely still — identical color, size & lighting!
  - Crisp A-F / 1-8 coordinate labels along the grid margins so viewers flood comments
    with their exact answer & time ("Found D5 in 3 seconds!").
  - 6 Distinct Kinetic Illusion Modes (auto-rotating):
      1) spinning_gears   : 48 interlocking neon precision gears (6x8) — 1 gear is frozen!
      2) rotating_squares : 63 nested glowing geometric squares (7x9) — 1 square isn't spinning!
      3) clock_hands      : 48 minimalist studio clock dials (6x8) — 1 clock has stopped!
      4) orbiting_dots    : 48 miniature neon orbital rings (6x8) — 1 orb isn't moving!
      5) pulsing_hexagons : 48 luminous nested hexagons (6x8) — 1 hexagon is frozen!
      6) oscillating_bars : 63 kinetic pendulum bars (7x9) — 1 bar isn't rocking!
  - 10.0s live countdown tension -> 3.6s dramatic spotlight reveal with golden target reticle & coordinate badge!
"""
import argparse
import colorsys
import math
import random
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

from physics_core import (
    FPS,
    H,
    OUTPUT_DIR,
    SR,
    W,
    WORK_DIR,
    apply_fast_bloom,
    build_theme_backdrop,
    draw_centered_text,
    font,
    next_episode,
    open_nvenc_pipe,
    synth_marimba_note,
    synth_pop_click,
    synth_victory_fanfare,
    write_video_meta,
    write_wav_and_mux,
)

ALL_MODES = [
    "spinning_gears",
    "rotating_squares",
    "clock_hands",
    "orbiting_dots",
    "pulsing_hexagons",
    "oscillating_bars",
]

MODE_META: Dict[str, dict] = {
    "spinning_gears": {
        "cols": 6, "rows": 8,
        "hook_l1": "FIND THE FROZEN GEAR!",
        "hook_l2": "ONLY 1 ISN'T SPINNING — 10 SECONDS!",
        "title": "Only 1 Gear Isn't Spinning — Can You Spot It in 10s? #shorts",
        "caption": "Pause if you need to — drop the exact coordinate (like D5) & your time in the comments!\n\n#shorts #opticalillusion #braingames #satisfying #puzzle",
    },
    "rotating_squares": {
        "cols": 7, "rows": 9,
        "hook_l1": "SPOT THE STILL SQUARE!",
        "hook_l2": "62 ARE SPINNING • 1 IS FROZEN!",
        "title": "62 Squares Are Spinning, 1 Is Frozen — Spot It in 10s! #shorts",
        "caption": "Did you find the frozen square before the timer hit zero? Comment the coordinate!\n\n#shorts #opticalillusion #puzzle #satisfying #eyeexam",
    },
    "clock_hands": {
        "cols": 6, "rows": 8,
        "hook_l1": "WHICH CLOCK STOPPED?",
        "hook_l2": "47 ARE TICKING • FIND THE 1 FROZEN!",
        "title": "47 Clocks Are Ticking, Only 1 Stopped — Can You Spot It? #shorts",
        "caption": "Comment the coordinate & how many seconds it took you to find the stopped clock!\n\n#shorts #opticalillusion #braingames #puzzle #shorts",
    },
    "orbiting_dots": {
        "cols": 6, "rows": 8,
        "hook_l1": "FIND THE STILL DOT!",
        "hook_l2": "47 ARE ORBITING • 1 ISN'T MOVING!",
        "title": "Can You Spot the 1 Orb That Isn't Moving in 10 Seconds? #shorts",
        "caption": "99% miss it on the first try — drop the coordinate in the comments if you found it!\n\n#shorts #opticalillusion #satisfying #puzzle #brainteaser",
    },
    "pulsing_hexagons": {
        "cols": 6, "rows": 8,
        "hook_l1": "FIND THE STILL HEXAGON!",
        "hook_l2": "ONLY 1 ISN'T MOVING — COMMENT IT!",
        "title": "Only 1 Hexagon Isn't Moving — Can Your Eyes Catch It? #shorts",
        "caption": "Don't blink! Comment the row & column (e.g. C4) before the reveal!\n\n#shorts #opticalillusion #geometry #satisfying #puzzle",
    },
    "oscillating_bars": {
        "cols": 7, "rows": 9,
        "hook_l1": "FIND THE ONE NOT MOVING!",
        "hook_l2": "62 ARE ROCKING • 1 IS DEAD STILL!",
        "title": "62 Bars Are Moving, Only 1 Is Frozen — Spot It in 10s! #shorts",
        "caption": "How fast did you find the still one? Drop the coordinate in the comments!\n\n#shorts #opticalillusion #satisfying #puzzle #visualtest",
    },
}

# Balanced Universal Safe Zone Grid Box (100% clear of Shorts/Reels/TikTok top, right & bottom UI!)
GRID_X1, GRID_X2 = 128, 904   # 776px wide; row numbers sit at x=88, right edge clears right UI stack!
GRID_Y1, GRID_Y2 = 318, 1214  # 896px tall; col letters sit at y=282, bottom countdown/CTA at y=1244..1360!
GRID_CX = (GRID_X1 + GRID_X2) // 2


def build_static_hud(theme: str, mode_cfg: dict, cols: int, rows: int, cell_w: float, cell_h: float, accent_rgb: Tuple[int, int, int]) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders crisp Google Fonts top hook, A..G / 1..9 grid coordinates, and outer glass arena frame."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Top Hook (centered dead-over grid at GRID_CX!)
    f1_sz = 56
    while f1_sz > 34 and d.textbbox((0, 0), mode_cfg["hook_l1"], font=font("display", f1_sz))[2] > 840:
        f1_sz -= 2
    draw_centered_text(d, GRID_CX, 146, mode_cfg["hook_l1"], font("display", f1_sz), (255, 255, 255, 255))

    f2_sz = 27
    while f2_sz > 18 and d.textbbox((0, 0), mode_cfg["hook_l2"], font=font("ui_bold", f2_sz))[2] > 840:
        f2_sz -= 2
    draw_centered_text(d, GRID_CX, 218, mode_cfg["hook_l2"], font("ui_bold", f2_sz), (*accent_rgb, 255))

    # Subtle outer arena frame around kinetic grid
    d.rounded_rectangle(
        [GRID_X1 - 12, GRID_Y1 - 12, GRID_X2 + 12, GRID_Y2 + 12],
        radius=24, fill=(10, 16, 28, 130), outline=(*accent_rgb, 115), width=2,
    )

    # Crisp Column Letters (A..G) along top & Row Numbers (1..9) along left for instant comment answers!
    f_coord = font("mono", 22)
    coord_col = (195, 212, 236, 225)
    for c in range(cols):
        cx = int(GRID_X1 + (c + 0.5) * cell_w)
        draw_centered_text(d, cx, GRID_Y1 - 42, chr(ord("A") + c), f_coord, coord_col)
    for r in range(rows):
        cy = int(GRID_Y1 + (r + 0.5) * cell_h) - 13
        draw_centered_text(d, GRID_X1 - 36, cy, str(r + 1), f_coord, coord_col)

    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def build_bottom_banner(text: str, sub_text: str, accent_rgb: Tuple[int, int, int], is_reveal: bool = False) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders crisp bottom Safe-Zone CTA or Reveal pill (y=1246..1366)."""
    im = Image.new("RGBA", (W, 132), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bx1, bx2 = GRID_X1 - 12, GRID_X2 + 12
    fill_c = (28, 22, 10, 240) if is_reveal else (14, 22, 38, 232)
    edge_c = (255, 212, 64, 255) if is_reveal else (*accent_rgb, 235)
    d.rounded_rectangle([bx1, 10, bx2, 118], radius=28, fill=fill_c, outline=edge_c, width=3 if is_reveal else 2)
    t_col = (255, 226, 92, 255) if is_reveal else (255, 255, 255, 255)
    f_main = font("display", 34 if is_reveal else 28)
    draw_centered_text(d, GRID_CX, 24 if sub_text else 42, text, f_main, t_col)
    if sub_text:
        draw_centered_text(d, GRID_CX, 72, sub_text, font("mono", 21), (226, 236, 248, 235))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


# ---------------------------------------------------------------------------
# 6 Crisp Vector Kinetic Cell Renderers (All 100% Identical Color/Size for Still Cell!)
# ---------------------------------------------------------------------------

def _draw_gear(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    n_teeth = 8
    pts = []
    r_in = r * 0.72
    r_out = r * 1.00
    for k in range(n_teeth * 4):
        a = ang_rad + (2.0 * math.pi * k) / (n_teeth * 4)
        rad = r_out if (k % 4) in (0, 1) else r_in
        pts.append([int(cx + math.cos(a) * rad), int(cy + math.sin(a) * rad)])
    poly = np.array(pts, dtype=np.int32)
    dark_c = tuple(int(v * 0.42) for v in col)
    cv2.fillPoly(frame, [poly], dark_c, cv2.LINE_AA)
    cv2.polylines(frame, [poly], True, col, 2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), max(4, int(r * 0.34)), (14, 18, 28), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), max(4, int(r * 0.34)), col, 2, cv2.LINE_AA)
    # Single crisp spoke notch so rotation is unmistakably readable!
    sx = int(cx + math.cos(ang_rad) * r * 0.62)
    sy = int(cy + math.sin(ang_rad) * r * 0.62)
    cv2.line(frame, (cx, cy), (sx, sy), (255, 255, 255), 2, cv2.LINE_AA)


def _draw_rotating_square(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    pts_out = []
    pts_in = []
    for k in range(4):
        a = ang_rad + k * (math.pi * 0.5)
        pts_out.append([int(cx + math.cos(a) * r), int(cy + math.sin(a) * r)])
        pts_in.append([int(cx + math.cos(a + 0.45) * r * 0.56), int(cy + math.sin(a + 0.45) * r * 0.56)])
    p_out = np.array(pts_out, dtype=np.int32)
    p_in = np.array(pts_in, dtype=np.int32)
    cv2.fillPoly(frame, [p_out], tuple(int(v * 0.25) for v in col), cv2.LINE_AA)
    cv2.polylines(frame, [p_out], True, col, 3, cv2.LINE_AA)
    cv2.polylines(frame, [p_in], True, (245, 248, 255), 2, cv2.LINE_AA)


def _draw_clock(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    ri = int(r)
    cv2.circle(frame, (cx, cy), ri, (18, 24, 38), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), ri, col, 3, cv2.LINE_AA)
    # 4 subtle dial ticks (12, 3, 6, 9)
    for k in range(4):
        ka = k * math.pi * 0.5
        cv2.line(
            frame,
            (int(cx + math.cos(ka) * ri * 0.78), int(cy + math.sin(ka) * ri * 0.78)),
            (int(cx + math.cos(ka) * ri * 0.94), int(cy + math.sin(ka) * ri * 0.94)),
            tuple(int(v * 0.75) for v in col), 2, cv2.LINE_AA,
        )
    # Crisp sweeping main hand + short opposite tail
    hx = int(cx + math.cos(ang_rad) * ri * 0.72)
    hy = int(cy + math.sin(ang_rad) * ri * 0.72)
    cv2.line(frame, (cx, cy), (hx, hy), (255, 255, 255), 3, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 4, col, -1, cv2.LINE_AA)


def _draw_orbit_dot(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    ri = int(r * 0.86)
    cv2.circle(frame, (cx, cy), ri, tuple(int(v * 0.45) for v in col), 2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 4, tuple(int(v * 0.7) for v in col), -1, cv2.LINE_AA)
    ox = int(cx + math.cos(ang_rad) * ri)
    oy = int(cy + math.sin(ang_rad) * ri)
    cv2.circle(frame, (ox, oy), 9, col, -1, cv2.LINE_AA)
    cv2.circle(frame, (ox, oy), 9, (255, 255, 255), 2, cv2.LINE_AA)


def _draw_pulsing_hex(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, scale: float, col: Tuple[int, int, int]) -> None:
    rad = r * scale
    pts = [[int(cx + math.cos(ang_rad + k * math.pi / 3.0) * rad), int(cy + math.sin(ang_rad + k * math.pi / 3.0) * rad)] for k in range(6)]
    poly = np.array(pts, dtype=np.int32)
    cv2.fillPoly(frame, [poly], tuple(int(v * 0.28) for v in col), cv2.LINE_AA)
    cv2.polylines(frame, [poly], True, col, 3, cv2.LINE_AA)
    # Crisp inner vertex marker dot so spin/pulse stands out cleanly!
    mx = int(cx + math.cos(ang_rad) * rad * 0.62)
    my = int(cy + math.sin(ang_rad) * rad * 0.62)
    cv2.circle(frame, (mx, my), 4, (255, 255, 255), -1, cv2.LINE_AA)


def _draw_oscillating_bar(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    dx = math.cos(ang_rad) * r * 0.88
    dy = math.sin(ang_rad) * r * 0.88
    p1 = (int(cx - dx), int(cy - dy))
    p2 = (int(cx + dx), int(cy + dy))
    cv2.line(frame, p1, p2, col, 8, cv2.LINE_AA)
    cv2.line(frame, p1, p2, (245, 248, 255), 2, cv2.LINE_AA)
    cv2.circle(frame, p1, 6, col, -1, cv2.LINE_AA)
    cv2.circle(frame, p2, 6, (255, 255, 255), -1, cv2.LINE_AA)


# ---------------------------------------------------------------------------
# Suspense Clockwork Audio + Reveal Chime
# ---------------------------------------------------------------------------

def synth_challenge_audio(challenge_sec: float, total_dur: float) -> np.ndarray:
    n_tot = int((total_dur + 0.4) * SR)
    audio = np.zeros(n_tot, dtype=np.float64)
    t_arr = np.linspace(0.0, total_dur + 0.4, n_tot, endpoint=False)

    # Subtle pulsing ambient tension pad during the 10s search (fades down neatly at reveal!)
    env_pad = np.clip(1.0 - np.maximum(0.0, (t_arr - challenge_sec) / 0.45), 0.0, 1.0)
    pulse = 0.65 + 0.35 * (np.sin(2 * np.pi * 2.0 * t_arr) ** 2)
    pad = (0.55 * np.sin(2 * np.pi * 110.0 * t_arr) + 0.35 * np.sin(2 * np.pi * 164.81 * t_arr)) * pulse * env_pad * 0.14
    audio += pad

    def mix_at(clip: np.ndarray, t_s: float, gain: float) -> None:
        s0 = int(t_s * SR)
        s1 = min(n_tot, s0 + len(clip))
        if 0 <= s0 < n_tot and s1 > s0:
            audio[s0:s1] += clip[: s1 - s0] * gain

    # Crisp hypnotic clockwork ticks every 0.5s (120 BPM) + sharper countdown pings on final 3..2..1!
    n_half = int(round(challenge_sec * 2))
    for k in range(n_half):
        t_tick = k * 0.5
        rem_s = challenge_sec - t_tick
        if rem_s <= 3.05 and (k % 2 == 0):
            # Urgent crisp high countdown chime on 3, 2, 1!
            mix_at(synth_marimba_note(880.0 if rem_s > 1.2 else 1046.5, 0.24), t_tick, 0.65)
        else:
            freq = 640.0 if (k % 2 == 0) else 480.0
            mix_at(synth_pop_click(freq), t_tick, 0.42 if (k % 2 == 0) else 0.24)

    # Bright triumphant reveal chord right at t = challenge_sec!
    mix_at(synth_victory_fanfare(), challenge_sec, 1.15)
    return audio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--mode", choices=ALL_MODES + ["auto", "random"], default="auto")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("spot_the_still", args.theme)
    if args.mode in ALL_MODES:
        mode = args.mode
    elif args.mode == "random":
        mode = random.choice(ALL_MODES)
    else:
        mode = ALL_MODES[(ep - 1) % len(ALL_MODES)]
    mcfg = MODE_META[mode]

    rng = random.Random(seed)
    cols, rows = mcfg["cols"], mcfg["rows"]
    cell_w = (GRID_X2 - GRID_X1) / float(cols)
    cell_h = (GRID_Y2 - GRID_Y1) / float(rows)
    base_r = min(cell_w, cell_h) * 0.37

    # Pick 1 unpredictable hidden still cell (avoid trivial corner (0,0) so eyes must truly scan!)
    cand_cells = [(r, c) for r in range(rows) for c in range(cols) if not (r == 0 and c == 0)]
    still_r, still_c = rng.choice(cand_cells)
    coord_label = f"{chr(ord('A') + still_c)}{still_r + 1}"

    # Pre-generate deterministic cell params (STILL cell gets exact same rich gradient color & random start phase!)
    cells = []
    for r in range(rows):
        for c in range(cols):
            cx = int(GRID_X1 + (c + 0.5) * cell_w)
            cy = int(GRID_Y1 + (r + 0.5) * cell_h)
            frac = (r / float(max(1, rows - 1)) * 0.55) + (c / float(max(1, cols - 1)) * 0.45)
            hue = (0.50 + frac * 0.44) % 1.0 if theme != "cyber" else (0.28 + frac * 0.42) % 1.0
            rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.86, 0.98)
            col_bgr = (int(bf * 255), int(gf * 255), int(rf * 255))
            # Subtle speed & direction variation makes scanning genuinely challenging & hypnotic!
            direction = 1.0 if ((r + c) % 2 == 0) else -1.0
            omega = direction * rng.uniform(1.85, 2.55)
            phase0 = rng.uniform(0.0, 2.0 * math.pi)
            cells.append({
                "r": r, "c": c, "cx": cx, "cy": cy,
                "bgr": col_bgr, "omega": omega, "phase0": phase0,
                "is_still": (r == still_r and c == still_c),
            })

    challenge_sec = 10.0
    reveal_sec = 3.8
    duration = round(challenge_sec + reveal_sec, 2)
    n_frames = int(round(duration * FPS))

    accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_b, hud_a = build_static_hud(theme, mcfg, cols, rows, cell_w, cell_h, accent_rgb)
    # Bake static HUD straight onto bg_base for ultra-fast 60 FPS rendering!
    bg_baked = (bg_base.astype(np.float32) * (1.0 - hud_a) + hud_b * hud_a).astype(np.uint8)

    # Pre-render cached countdown banners (10..1) + golden Reveal banner (example coordinate NEVER spoils answer!)
    ex_coord = "B3" if coord_label != "B3" else "C6"
    cd_banners = {}
    for sec_left in range(1, 11):
        b_bgr, b_a = build_bottom_banner(
            f"TIME LEFT: {sec_left}s",
            f"DROP THE COORDINATE (e.g. {ex_coord}) IN COMMENTS!",
            accent_rgb=(255, 108, 92) if sec_left <= 3 else accent_rgb,
            is_reveal=False,
        )
        cd_banners[sec_left] = (b_bgr * b_a, 1.0 - b_a)
    rev_bgr, rev_a = build_bottom_banner(
        f"IT WAS AT {coord_label}!",
        "DID YOU SPOT IT BEFORE 0? COMMENT YOUR TIME!",
        accent_rgb=(255, 212, 64),
        is_reveal=True,
    )
    rev_banner = (rev_bgr * rev_a, 1.0 - rev_a)

    raw_mp4 = WORK_DIR / f"f08_still_{mode}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS

    print(f"[08 Spot The Still PRO | {mode} | {cols}x{rows} | Answer={coord_label} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt
            in_reveal = (t_sec >= challenge_sec)
            rev_t = max(0.0, t_sec - challenge_sec)

            frame = bg_baked.copy()
            target_cell = None

            for cl in cells:
                if cl["is_still"]:
                    target_cell = cl
                    ang = cl["phase0"]
                    sc = 0.84
                else:
                    if mode == "oscillating_bars":
                        ang = cl["phase0"] + 0.72 * math.sin(cl["omega"] * 1.45 * t_sec + cl["phase0"])
                        sc = 0.84
                    elif mode == "pulsing_hexagons":
                        ang = cl["phase0"] + cl["omega"] * 0.75 * t_sec
                        sc = 0.78 + 0.18 * math.sin(cl["omega"] * 1.6 * t_sec + cl["phase0"])
                    else:
                        ang = cl["phase0"] + cl["omega"] * t_sec
                        sc = 0.84

                if mode == "spinning_gears":
                    _draw_gear(frame, cl["cx"], cl["cy"], base_r, ang, cl["bgr"])
                elif mode == "rotating_squares":
                    _draw_rotating_square(frame, cl["cx"], cl["cy"], base_r, ang, cl["bgr"])
                elif mode == "clock_hands":
                    _draw_clock(frame, cl["cx"], cl["cy"], base_r, ang, cl["bgr"])
                elif mode == "orbiting_dots":
                    _draw_orbit_dot(frame, cl["cx"], cl["cy"], base_r, ang, cl["bgr"])
                elif mode == "pulsing_hexagons":
                    _draw_pulsing_hex(frame, cl["cx"], cl["cy"], base_r, ang, sc, cl["bgr"])
                else:
                    _draw_oscillating_bar(frame, cl["cx"], cl["cy"], base_r, ang, cl["bgr"])

            frame = apply_fast_bloom(frame, strength=0.34)

            # Dramatic Reveal Spotlight on the 1 frozen shape!
            if in_reveal and target_cell is not None:
                dim = min(0.56, rev_t * 2.8)
                frame = (frame.astype(np.float32) * (1.0 - dim)).astype(np.uint8)

                tcx, tcy = target_cell["cx"], target_cell["cy"]
                # Re-draw the exact frozen target brightly in blazing gold on top of dimmed field!
                gold_bgr = (68, 224, 255)
                if mode == "spinning_gears":
                    _draw_gear(frame, tcx, tcy, base_r * 1.12, target_cell["phase0"], gold_bgr)
                elif mode == "rotating_squares":
                    _draw_rotating_square(frame, tcx, tcy, base_r * 1.12, target_cell["phase0"], gold_bgr)
                elif mode == "clock_hands":
                    _draw_clock(frame, tcx, tcy, base_r * 1.12, target_cell["phase0"], gold_bgr)
                elif mode == "orbiting_dots":
                    _draw_orbit_dot(frame, tcx, tcy, base_r * 1.12, target_cell["phase0"], gold_bgr)
                elif mode == "pulsing_hexagons":
                    _draw_pulsing_hex(frame, tcx, tcy, base_r * 1.12, target_cell["phase0"], 0.86, gold_bgr)
                else:
                    _draw_oscillating_bar(frame, tcx, tcy, base_r * 1.12, target_cell["phase0"], gold_bgr)

                # Pulsing golden sniper reticle + expanding shockwave ring!
                ring_r = int(base_r * 1.55 + 7 * math.sin(rev_t * 10.0))
                cv2.circle(frame, (tcx, tcy), ring_r, (64, 220, 255), 6, cv2.LINE_AA)
                cv2.circle(frame, (tcx, tcy), ring_r + 12, (255, 255, 255), 2, cv2.LINE_AA)
                if rev_t < 0.75:
                    sp = rev_t / 0.75
                    sr = int(base_r + sp * 220)
                    al = (1.0 - sp) ** 1.4
                    cv2.circle(frame, (tcx, tcy), sr, (int(70 * al), int(225 * al), int(255 * al)), max(2, int(8 * (1.0 - sp))), cv2.LINE_AA)

            # Bottom Safe-Zone Live Countdown Banner / Reveal Answer Pill (y=1234..1366)
            by0 = 1234
            roi_b = frame[by0 : by0 + 132]
            if not in_reveal:
                sec_left = max(1, min(10, int(math.ceil(challenge_sec - t_sec))))
                b_pre, b_inv = cd_banners[sec_left]
                frame[by0 : by0 + 132] = (roi_b.astype(np.float32) * b_inv + b_pre).astype(np.uint8)
                # Smooth live draining progress bar tucked cleanly along top rim of countdown pill!
                rem_frac = max(0.0, min(1.0, (challenge_sec - t_sec) / challenge_sec))
                px1, px2 = GRID_X1 + 24, GRID_X2 - 24
                bar_col = (92, 108, 255) if sec_left <= 3 else (accent_rgb[2], accent_rgb[1], accent_rgb[0])
                cv2.line(frame, (px1, by0 + 10), (px2, by0 + 10), (35, 48, 72), 6, cv2.LINE_AA)
                cv2.line(frame, (px1, by0 + 10), (int(px1 + (px2 - px1) * rem_frac), by0 + 10), bar_col, 6, cv2.LINE_AA)
            else:
                b_pre, b_inv = rev_banner
                frame[by0 : by0 + 132] = (roi_b.astype(np.float32) * b_inv + b_pre).astype(np.uint8)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = synth_challenge_audio(challenge_sec, duration)
    out_mp4 = OUTPUT_DIR / f"08_spot_still_{mode}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    write_video_meta(
        out_mp4,
        mcfg["title"],
        mcfg["caption"],
        {"format": "08_spot_the_still", "mode": mode, "answer": coord_label, "theme": theme},
    )
    print(f"[08 Spot The Still PRO | {mode} | Answer={coord_label}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
