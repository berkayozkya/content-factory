"""
Physics Format #8 (PRO Viral Seamless Brain Tests): Visual Brain Tests & Eye Challenges!
(content-factory/channels/physics/08_visual_brain_tests.py)

11 High-Retention, High-Comment Seamless Loop Modes (Global EN | 1080x1920 | 60 FPS):
  - 6 Classic 'Spot The Still' modes (gears, squares, clocks, orbit dots, hexagons, oscillating bars)
  - N1  reverse_spinner : 191 pinwheel fans spin one way, ONLY 1 spins backwards!
  - N5  odd_polygon     : 220 rotating polygons (5/4/6 sides), ONLY 1 has an extra side!
  - N7  closed_ring     : 191 broken/sealed spinning rings, ONLY 1 is different!
  - N9  shell_tracker   : 25-orb Gold Shell-Game Focus Tracker (11 curved swaps -> comment #1-25!)
  - N10 motion_hidden   : Pause It -> It Vanishes! Kinetic camouflage hiding codes, words & shapes!
"""
import argparse
import colorsys
import math
import random
from typing import Dict, Tuple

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
    write_video_meta,
    write_wav_and_mux,
)

ALL_MODES = [
    "reverse_spinner",
    "spinning_gears",
    "motion_hidden",
    "rotating_squares",
    "odd_polygon",
    "clock_hands",
    "closed_ring",
    "orbiting_dots",
    "shell_tracker",
    "pulsing_hexagons",
    "oscillating_bars",
]

MODE_META: Dict[str, dict] = {
    "spinning_gears": {
        "cols": 12, "rows": 16,
        "hook_l1": "FIND THE FROZEN GEAR!",
        "hook_l2": "191 ARE SPINNING • ONLY 1 IS STILL!",
        "cta": "FOUND IT? COMMENT THE COORDINATE!",
        "title": "191 Gears Are Spinning, Only 1 Is Frozen — Can You Spot It? #shorts",
        "caption": "99% can't find it without watching twice — drop the exact coordinate in the comments!\n\n#shorts #opticalillusion #braingames #satisfying #puzzle",
    },
    "reverse_spinner": {
        "cols": 12, "rows": 16,
        "hook_l1": "SPOT THE BACKWARDS FAN!",
        "hook_l2": "191 SPIN ONE WAY • ONLY 1 SPINS REVERSE!",
        "cta": "FOUND THE REVERSE ONE? DROP THE COORDINATE!",
        "title": "191 Fans Spin One Way, Only 1 Spins Backwards — Can You Spot It? #shorts",
        "caption": "Harder than it looks — comment the exact coordinate if you spotted the backwards spinner!\n\n#shorts #opticalillusion #braingames #puzzle #satisfying",
    },
    "rotating_squares": {
        "cols": 13, "rows": 17,
        "hook_l1": "SPOT THE STILL SQUARE!",
        "hook_l2": "220 ARE SPINNING • 1 IS FROZEN!",
        "cta": "FOUND IT? COMMENT THE COORDINATE!",
        "title": "220 Squares Are Spinning, 1 Is Frozen — Can Your Eyes Catch It? #shorts",
        "caption": "Don't blink! Comment the coordinate if you actually spot the frozen square!\n\n#shorts #opticalillusion #puzzle #satisfying #eyeexam",
    },
    "odd_polygon": {
        "cols": 13, "rows": 17,
        "hook_l1": "SPOT THE 1 HEXAGON!",
        "hook_l2": "220 ARE PENTAGONS (5 SIDES) • ONLY 1 HAS 6!",
        "cta": "ONLY 1% SPOT IT WITHOUT PAUSING! COORDINATE?",
        "title": "220 Are Pentagons, Only 1 Is a Hexagon — Can You Spot It? #shorts",
        "caption": "Only 1% spot the odd shape without pausing — drop the coordinate in the comments!\n\n#shorts #opticalillusion #geometry #braingames #puzzle",
    },
    "clock_hands": {
        "cols": 12, "rows": 16,
        "hook_l1": "WHICH CLOCK STOPPED?",
        "hook_l2": "191 ARE TICKING • 1 IS FROZEN!",
        "cta": "FOUND IT? COMMENT THE COORDINATE!",
        "title": "191 Clocks Are Ticking, Only 1 Stopped — Can You Spot It? #shorts",
        "caption": "Comment the exact coordinate if you found the stopped clock!\n\n#shorts #opticalillusion #braingames #puzzle #satisfying",
    },
    "closed_ring": {
        "cols": 12, "rows": 16,
        "hook_l1": "SPOT THE 1 CLOSED RING!",
        "hook_l2": "191 RINGS ARE BROKEN • ONLY 1 IS SEALED!",
        "cta": "COMMENT THE EXACT COORDINATE!",
        "title": "191 Rings Are Broken, Only 1 Is Sealed — Can You Spot It? #shorts",
        "caption": "Drop the exact coordinate if your eyes caught the 1 unbroken ring!\n\n#shorts #opticalillusion #puzzle #eyeexam #satisfying",
    },
    "orbiting_dots": {
        "cols": 12, "rows": 16,
        "hook_l1": "FIND THE STILL DOT!",
        "hook_l2": "191 ARE ORBITING • 1 ISN'T MOVING!",
        "cta": "FOUND IT? COMMENT THE COORDINATE!",
        "title": "Only 1 of These 192 Orbs Isn't Moving — Can You Find It? #shorts",
        "caption": "Only 1% spot it on the first loop — drop the coordinate in the comments!\n\n#shorts #opticalillusion #satisfying #puzzle #brainteaser",
    },
    "shell_tracker": {
        "cols": 5, "rows": 5,
        "hook_l1": "KEEP YOUR EYES ON GOLD!",
        "hook_l2": "DON'T LOSE IT • WHICH NUMBER DOES IT LAND ON?",
        "cta": "COMMENT THE FINAL NUMBER (1–25)!",
        "title": "Can Your Eyes Track the Gold Orb Across 25 Swaps? #shorts",
        "caption": "Don't blink! Comment the final number (1–25) where the gold orb landed!\n\n#shorts #braingames #eyetest #focus #puzzle",
    },
    "motion_hidden": {
        "cols": 0, "rows": 0,
        "hook_l1": "PAUSE IT — IT VANISHES!",
        "hook_l2": "ONLY VISIBLE IN MOTION • WHAT IS HIDING HERE?",
        "cta": "COMMENT WHAT YOU SEE (DON'T PAUSE!)",
        "title": "Pause This Video and the Hidden Secret Disappears! #shorts",
        "caption": "Pause it and it completely vanishes! Comment what you see while it's moving!\n\n#shorts #opticalillusion #braingames #eyetest #puzzle",
    },
    "pulsing_hexagons": {
        "cols": 12, "rows": 16,
        "hook_l1": "FIND THE STILL HEXAGON!",
        "hook_l2": "191 ARE MOVING • 1 IS FROZEN!",
        "cta": "FOUND IT? COMMENT THE COORDINATE!",
        "title": "191 Hexagons Are Moving, Only 1 Is Still — Can You Spot It? #shorts",
        "caption": "Comment the row & column if your eyes caught the still hexagon!\n\n#shorts #opticalillusion #geometry #satisfying #puzzle",
    },
    "oscillating_bars": {
        "cols": 13, "rows": 17,
        "hook_l1": "FIND THE ONE NOT MOVING!",
        "hook_l2": "220 ARE MOVING • 1 IS DEAD STILL!",
        "cta": "FOUND IT? COMMENT THE COORDINATE!",
        "title": "220 Bars Are Moving, Only 1 Is Still — Can You Spot It? #shorts",
        "caption": "Bet you can't find it in one watch — drop the coordinate in the comments!\n\n#shorts #opticalillusion #satisfying #puzzle #visualtest",
    },
}

# Symmetrically Centered Kinetic Field (x=137..943 -> GRID_CX=540 exact, y=392..1416 -> optically centered!)
GRID_X1, GRID_X2 = 137, 943   # 806px wide; row numbers at x=109, right border x=951 clears right UI stack!
GRID_Y1, GRID_Y2 = 392, 1416  # 1,024px tall; col letters at y=361, sleek CTA pill at y=1442..1510!
GRID_CX = (GRID_X1 + GRID_X2) // 2


def build_static_hud(mode_cfg: dict, cols: int, rows: int, cell_w: float, cell_h: float, accent_rgb: Tuple[int, int, int]) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders razor-sharp Google Fonts hook, micro-coordinates (A..M / 1..17) & static loop-seamless CTA pill."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Top Hook (dead-centered above the grid!)
    f1_sz = 56
    while f1_sz > 34 and d.textbbox((0, 0), mode_cfg["hook_l1"], font=font("display", f1_sz))[2] > 840:
        f1_sz -= 2
    draw_centered_text(d, GRID_CX, 228, mode_cfg["hook_l1"], font("display", f1_sz), (255, 255, 255, 255))

    f2_sz = 27
    while f2_sz > 18 and d.textbbox((0, 0), mode_cfg["hook_l2"], font=font("ui_bold", f2_sz))[2] > 840:
        f2_sz -= 2
    draw_centered_text(d, GRID_CX, 298, mode_cfg["hook_l2"], font("ui_bold", f2_sz), (*accent_rgb, 255))

    # Subtle dark glass arena backing behind the 192-221 shapes
    d.rounded_rectangle(
        [GRID_X1 - 8, GRID_Y1 - 8, GRID_X2 + 8, GRID_Y2 + 8],
        radius=20, fill=(10, 15, 26, 138), outline=(*accent_rgb, 105), width=2,
    )

    # Crisp subtle micro-coordinates (A..M / 1..17) so commenters can call out the exact frozen cell!
    f_coord = font("mono", 17)
    coord_col = (182, 202, 228, 210)
    for c in range(cols):
        cx = int(GRID_X1 + (c + 0.5) * cell_w)
        draw_centered_text(d, cx, GRID_Y1 - 31, chr(ord("A") + c), f_coord, coord_col)
    for r in range(rows):
        cy = int(GRID_Y1 + (r + 0.5) * cell_h) - 10
        draw_centered_text(d, GRID_X1 - 28, cy, str(r + 1), f_coord, coord_col)

    # Static timeless CTA pill (ZERO timer, ZERO progress bar -> viewer never notices loop restart!)
    bx1, bx2 = GRID_X1 - 8, GRID_X2 + 8
    by1, by2 = 1442, 1510
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=34, fill=(14, 22, 38, 232), outline=(*accent_rgb, 230), width=2)
    cta_txt = mode_cfg.get("cta", "FOUND IT? COMMENT THE COORDINATE!")
    f_cta_sz = 25
    while f_cta_sz > 16 and d.textbbox((0, 0), cta_txt, font=font("ui_bold", f_cta_sz))[2] > (bx2 - bx1 - 36):
        f_cta_sz -= 2
    draw_centered_text(d, GRID_CX, by1 + (by2 - by1 - f_cta_sz) // 2 - 2, cta_txt, font("ui_bold", f_cta_sz), (255, 255, 255, 255))

    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


# ---------------------------------------------------------------------------
# 6 Crisp High-Density Vector Cell Renderers (Micro-Precision for 192-221 Shapes!)
# ---------------------------------------------------------------------------

def _draw_gear(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    n_teeth = 6
    pts = []
    r_in = r * 0.70
    r_out = r * 1.00
    for k in range(n_teeth * 4):
        a = ang_rad + (2.0 * math.pi * k) / (n_teeth * 4)
        rad = r_out if (k % 4) in (0, 1) else r_in
        pts.append([int(cx + math.cos(a) * rad), int(cy + math.sin(a) * rad)])
    poly = np.array(pts, dtype=np.int32)
    cv2.fillPoly(frame, [poly], tuple(int(v * 0.42) for v in col), cv2.LINE_AA)
    cv2.polylines(frame, [poly], True, col, 2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), max(3, int(r * 0.34)), (14, 18, 28), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), max(3, int(r * 0.34)), col, 1, cv2.LINE_AA)
    sx = int(cx + math.cos(ang_rad) * r * 0.64)
    sy = int(cy + math.sin(ang_rad) * r * 0.64)
    cv2.line(frame, (cx, cy), (sx, sy), (255, 255, 255), 2, cv2.LINE_AA)


def _draw_rotating_square(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    pts_out = [[int(cx + math.cos(ang_rad + k * math.pi * 0.5) * r), int(cy + math.sin(ang_rad + k * math.pi * 0.5) * r)] for k in range(4)]
    pts_in = [[int(cx + math.cos(ang_rad + k * math.pi * 0.5 + 0.45) * r * 0.54), int(cy + math.sin(ang_rad + k * math.pi * 0.5 + 0.45) * r * 0.54)] for k in range(4)]
    p_out = np.array(pts_out, dtype=np.int32)
    p_in = np.array(pts_in, dtype=np.int32)
    cv2.fillPoly(frame, [p_out], tuple(int(v * 0.24) for v in col), cv2.LINE_AA)
    cv2.polylines(frame, [p_out], True, col, 2, cv2.LINE_AA)
    cv2.polylines(frame, [p_in], True, (240, 246, 255), 1, cv2.LINE_AA)


def _draw_clock(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    ri = max(8, int(r))
    cv2.circle(frame, (cx, cy), ri, (16, 22, 34), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), ri, col, 2, cv2.LINE_AA)
    hx = int(cx + math.cos(ang_rad) * ri * 0.76)
    hy = int(cy + math.sin(ang_rad) * ri * 0.76)
    cv2.line(frame, (cx, cy), (hx, hy), (255, 255, 255), 2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 3, col, -1, cv2.LINE_AA)


def _draw_orbit_dot(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    ri = max(8, int(r * 0.86))
    cv2.circle(frame, (cx, cy), ri, tuple(int(v * 0.48) for v in col), 1, cv2.LINE_AA)
    ox = int(cx + math.cos(ang_rad) * ri)
    oy = int(cy + math.sin(ang_rad) * ri)
    cv2.circle(frame, (ox, oy), 5, col, -1, cv2.LINE_AA)
    cv2.circle(frame, (ox, oy), 5, (255, 255, 255), 1, cv2.LINE_AA)


def _draw_pulsing_hex(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, scale: float, col: Tuple[int, int, int]) -> None:
    rad = r * scale
    pts = [[int(cx + math.cos(ang_rad + k * math.pi / 3.0) * rad), int(cy + math.sin(ang_rad + k * math.pi / 3.0) * rad)] for k in range(6)]
    poly = np.array(pts, dtype=np.int32)
    cv2.fillPoly(frame, [poly], tuple(int(v * 0.28) for v in col), cv2.LINE_AA)
    cv2.polylines(frame, [poly], True, col, 2, cv2.LINE_AA)
    mx = int(cx + math.cos(ang_rad) * rad * 0.62)
    my = int(cy + math.sin(ang_rad) * rad * 0.62)
    cv2.circle(frame, (mx, my), 3, (255, 255, 255), -1, cv2.LINE_AA)


def _draw_oscillating_bar(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, col: Tuple[int, int, int]) -> None:
    dx = math.cos(ang_rad) * r * 0.90
    dy = math.sin(ang_rad) * r * 0.90
    p1 = (int(cx - dx), int(cy - dy))
    p2 = (int(cx + dx), int(cy + dy))
    cv2.line(frame, p1, p2, col, 5, cv2.LINE_AA)
    cv2.line(frame, p1, p2, (245, 248, 255), 1, cv2.LINE_AA)
    cv2.circle(frame, p2, 3, (255, 255, 255), -1, cv2.LINE_AA)


def _draw_pinwheel_fan(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, sign: float, col: Tuple[int, int, int]) -> None:
    """3-blade curved pinwheel arrow so spin direction is crisp and unmistakable once focused on."""
    for k in range(3):
        a = ang_rad + k * (2.0 * math.pi / 3.0)
        a_tip = a + 0.42 * sign
        p1 = (int(cx + math.cos(a) * r * 0.22), int(cy + math.sin(a) * r * 0.22))
        p2 = (int(cx + math.cos(a) * r * 0.98), int(cy + math.sin(a) * r * 0.98))
        p3 = (int(cx + math.cos(a_tip) * r * 0.68), int(cy + math.sin(a_tip) * r * 0.68))
        cv2.line(frame, p1, p2, col, 3, cv2.LINE_AA)
        cv2.line(frame, p2, p3, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 4, (255, 255, 255), -1, cv2.LINE_AA)


def _draw_polygon_sides(frame: np.ndarray, cx: int, cy: int, r: float, ang_rad: float, sides: int, col: Tuple[int, int, int]) -> None:
    pts = np.array(
        [[int(cx + math.cos(ang_rad + k * 2.0 * math.pi / sides) * r), int(cy + math.sin(ang_rad + k * 2.0 * math.pi / sides) * r)] for k in range(sides)],
        dtype=np.int32,
    )
    cv2.fillPoly(frame, [pts], tuple(int(v * 0.30) for v in col), cv2.LINE_AA)
    cv2.polylines(frame, [pts], True, col, 2, cv2.LINE_AA)


def _draw_ring_gap(frame: np.ndarray, cx: int, cy: int, r: float, ang_deg: float, is_closed: bool, col: Tuple[int, int, int]) -> None:
    ri = max(8, int(r * 0.96))
    if is_closed:
        cv2.circle(frame, (cx, cy), ri, col, 3, cv2.LINE_AA)
    else:
        cv2.ellipse(frame, (cx, cy), (ri, ri), 0, ang_deg + 26.0, ang_deg + 334.0, col, 3, cv2.LINE_AA)


def _render_shell_tracker_mode(ep: int, seed: int, ts: str, theme: str, mcfg: dict) -> None:
    """N9: 25-orb Shell-Game Focus Tracker (1.5s GOLD highlight -> 11 curved swap waves -> numbered 1..25 finale, NO answer reveal!)."""
    rng = random.Random(seed)
    duration = 9.0
    n_frames = int(round(duration * FPS))
    accent_rgb = (255, 212, 64) if theme != "cyber" else (74, 255, 142)

    bg_base = build_theme_backdrop(theme, seed=seed)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_centered_text(d, GRID_CX, 228, mcfg["hook_l1"], font("display", 54), (255, 255, 255, 255))
    draw_centered_text(d, GRID_CX, 298, mcfg["hook_l2"], font("ui_bold", 25), (*accent_rgb, 255))
    d.rounded_rectangle([120, 410, 960, 1290], radius=24, fill=(10, 15, 26, 148), outline=(*accent_rgb, 118), width=2)
    bx1, bx2, by1, by2 = 120, 960, 1442, 1510
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=34, fill=(14, 22, 38, 234), outline=(*accent_rgb, 235), width=2)
    draw_centered_text(d, GRID_CX, by1 + 21, mcfg["cta"], font("ui_bold", 24), (255, 255, 255, 255))
    h_arr = np.asarray(im, dtype=np.float32)
    hb, ha = h_arr[:, :, [2, 1, 0]], h_arr[:, :, 3:4] / 255.0
    bg_baked = (bg_base.astype(np.float32) * (1.0 - ha) + hb * ha).astype(np.uint8)

    slots = [(210.0 + c * 165.0, 510.0 + r * 165.0) for r in range(5) for c in range(5)]
    n_orbs = 25
    orb_slot = list(range(n_orbs))
    target_orb = rng.choice([6, 7, 8, 11, 12, 13, 16, 17, 18])  # Interior start -> clear to lock eyes on!
    waves = []
    t_cur = 1.6
    swap_dur = 0.56
    for _ in range(11):
        idxs = list(range(n_orbs))
        rng.shuffle(idxs)
        pairs = []
        for k in range(0, 22, 2):
            a, b = idxs[k], idxs[k + 1]
            sa, sb = orb_slot[a], orb_slot[b]
            pairs.append((a, b, sa, sb, 1.0 if rng.random() < 0.5 else -1.0))
            orb_slot[a], orb_slot[b] = sb, sa
        waves.append((t_cur, t_cur + swap_dur, pairs))
        t_cur += swap_dur
    final_num = orb_slot[target_orb] + 1

    num_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    nd = ImageDraw.Draw(num_layer)
    f_n = font("display", 30)
    for i, (sx, sy) in enumerate(slots):
        draw_centered_text(nd, int(sx), int(sy) - 18, str(i + 1), f_n, (255, 255, 255, 245))
    na = np.asarray(num_layer, dtype=np.float32)
    nbgr, nalpha = na[:, :, [2, 1, 0]], na[:, :, 3:4] / 255.0

    raw_mp4 = WORK_DIR / f"f08_shell_tracker_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    print(f"[08 Visual Brain Test | shell_tracker | 25 orbs | Hidden=#{final_num} | {theme.upper()}] Rendering {duration:.1f}s Ep #{ep}...")
    try:
        for f_i in range(n_frames):
            t = f_i / float(FPS)
            frame = bg_baked.copy()
            for sx, sy in slots:
                cv2.circle(frame, (int(sx), int(sy)), 48, (28, 38, 58), -1, cv2.LINE_AA)
                cv2.circle(frame, (int(sx), int(sy)), 48, (70, 95, 130), 2, cv2.LINE_AA)

            pos = list(slots)
            cur_map = list(range(n_orbs))
            for t0, t1, pairs in waves:
                if t >= t1:
                    for a, b, sa, sb, _ in pairs:
                        cur_map[a], cur_map[b] = sb, sa
                elif t >= t0:
                    u = (t - t0) / (t1 - t0)
                    s_u = u * u * (3.0 - 2.0 * u)
                    for o in range(n_orbs):
                        pos[o] = slots[cur_map[o]]
                    for a, b, sa, sb, bend in pairs:
                        x1, y1 = slots[sa]
                        x2, y2 = slots[sb]
                        dx, dy = x2 - x1, y2 - y1
                        L = max(1.0, math.hypot(dx, dy))
                        px, py = -dy / L * 46.0 * bend * math.sin(math.pi * s_u), dx / L * 46.0 * bend * math.sin(math.pi * s_u)
                        pos[a] = (x1 + dx * s_u + px, y1 + dy * s_u + py)
                        pos[b] = (x2 - dx * s_u - px, y2 - dy * s_u - py)
                    break
            else:
                for o in range(n_orbs):
                    pos[o] = slots[cur_map[o]]

            gold_mix = 1.0 if t < 1.25 else max(0.0, 1.0 - (t - 1.25) / 0.35)
            for o in range(n_orbs):
                ox, oy = int(pos[o][0]), int(pos[o][1])
                if o == target_orb and gold_mix > 0.01:
                    c_bgr = (
                        int(245 * (1.0 - gold_mix) + 52 * gold_mix),
                        int(200 * (1.0 - gold_mix) + 216 * gold_mix),
                        int(65 * (1.0 - gold_mix) + 255 * gold_mix),
                    )
                else:
                    c_bgr = (245, 200, 65)
                cv2.circle(frame, (ox, oy), 36, c_bgr, -1, cv2.LINE_AA)
                cv2.circle(frame, (ox, oy), 36, (255, 255, 255), 3, cv2.LINE_AA)
                cv2.circle(frame, (ox - 10, oy - 10), 9, (255, 255, 255), -1, cv2.LINE_AA)

            if t >= t_cur:
                fade_n = min(1.0, (t - t_cur) / 0.35)
                frame = (frame.astype(np.float32) * (1.0 - nalpha * fade_n) + nbgr * (nalpha * fade_n)).astype(np.uint8)

            frame = apply_fast_bloom(frame, strength=0.30)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = synth_seamless_hypnotic_audio(duration)
    out_mp4 = OUTPUT_DIR / f"08_brain_test_shell_tracker_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    write_video_meta(
        out_mp4,
        mcfg["title"],
        mcfg["caption"],
        {"format": "08_visual_brain_tests", "mode": "shell_tracker", "hidden_answer": f"#{final_num}", "theme": theme},
    )
    print(f"[08 Visual Brain Tests | shell_tracker | Hidden=#{final_num}] DONE ({duration:.1f}s) -> {out_mp4}")


MOTION_WORDS = ["FOCUS", "GENIUS", "LUCKY", "BRAIN", "MAGIC", "DREAM", "POWER", "TRUST", "SPARK", "SHARP", "VISION", "ALERT"]
MOTION_SHAPES = ["STAR", "HEART", "CROWN", "BOLT", "DIAMOND", "ARROW"]


def _draw_motion_shape_mask(md: ImageDraw.ImageDraw, shape: str, bw: int, bh: int) -> None:
    cx_m, cy_m = bw // 2, bh // 2
    if shape == "STAR":
        pts = [(cx_m + math.cos(-math.pi / 2 + k * math.pi / 5) * (340 if k % 2 == 0 else 145),
                cy_m + math.sin(-math.pi / 2 + k * math.pi / 5) * (340 if k % 2 == 0 else 145)) for k in range(10)]
        md.polygon(pts, fill=255)
    elif shape == "HEART":
        pts = []
        for k in range(120):
            t = (2.0 * math.pi * k) / 120.0
            hx = 16.0 * (math.sin(t) ** 3)
            hy = -(13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx_m + hx * 20.0, cy_m + hy * 20.0 + 18.0))
        md.polygon(pts, fill=255)
    elif shape == "CROWN":
        pts = [
            (cx_m - 280, cy_m + 180), (cx_m - 310, cy_m - 130), (cx_m - 130, cy_m + 10),
            (cx_m, cy_m - 210), (cx_m + 130, cy_m + 10), (cx_m + 310, cy_m - 130), (cx_m + 280, cy_m + 180),
        ]
        md.polygon(pts, fill=255)
    elif shape == "BOLT":
        pts = [
            (cx_m + 45, cy_m - 320), (cx_m - 195, cy_m + 25), (cx_m - 25, cy_m + 25),
            (cx_m - 75, cy_m + 320), (cx_m + 195, cy_m - 35), (cx_m + 20, cy_m - 35),
        ]
        md.polygon(pts, fill=255)
    elif shape == "DIAMOND":
        pts = [(cx_m, cy_m - 320), (cx_m + 255, cy_m), (cx_m, cy_m + 320), (cx_m - 255, cy_m)]
        md.polygon(pts, fill=255)
    else:  # ARROW
        pts = [
            (cx_m, cy_m - 310), (cx_m + 255, cy_m - 35), (cx_m + 105, cy_m - 35),
            (cx_m + 105, cy_m + 300), (cx_m - 105, cy_m + 300), (cx_m - 105, cy_m - 35), (cx_m - 255, cy_m - 35),
        ]
        md.polygon(pts, fill=255)


def _render_motion_hidden_mode(ep: int, seed: int, ts: str, theme: str, mcfg: dict) -> None:
    """N10: Motion-Defined Secret Code / Word / Shape (100% invisible when paused, pops out ONLY in motion!)."""
    rng_py = random.Random(seed)
    duration = 8.0
    n_frames = int(round(duration * FPS))
    sub_kind = ("code", "word", "shape")[ep % 3]
    bx1, by1, bx2, by2 = 122, 420, 958, 1344
    bw, bh = bx2 - bx1, by2 - by1

    mask_im = Image.new("L", (bw, bh), 0)
    md = ImageDraw.Draw(mask_im)
    if sub_kind == "code":
        answer = str(rng_py.randint(1024, 9876))
        l1 = "PAUSE IT — IT VANISHES!"
        l2 = "ONLY VISIBLE IN MOTION • WHAT 4-DIGIT CODE?"
        cta = "COMMENT THE 4-DIGIT SECRET CODE!"
        title = "Pause This Video and the 4-Digit Code Disappears! #shorts"
        f_big = font("condensed", 355)
        bb = md.textbbox((0, 0), answer, font=f_big)
        md.text(((bw - (bb[2] - bb[0])) // 2 - bb[0], (bh - (bb[3] - bb[1])) // 2 - bb[1]), answer, font=f_big, fill=255)
        accent_rgb = (56, 217, 255)
        dot_bgr = (240, 220, 88)
    elif sub_kind == "word":
        answer = MOTION_WORDS[ep % len(MOTION_WORDS)]
        l1 = "PAUSE IT — IT VANISHES!"
        l2 = "ONLY VISIBLE IN MOTION • WHAT WORD IS HIDING?"
        cta = "COMMENT THE HIDDEN WORD YOU SEE!"
        title = "Pause This Video and the Hidden Word Disappears! #shorts"
        f_sz = 285 if len(answer) <= 5 else 240
        f_big = font("condensed", f_sz)
        bb = md.textbbox((0, 0), answer, font=f_big)
        md.text(((bw - (bb[2] - bb[0])) // 2 - bb[0], (bh - (bb[3] - bb[1])) // 2 - bb[1]), answer, font=f_big, fill=255)
        accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
        dot_bgr = (120, 255, 175) if theme == "cyber" else (240, 220, 88)
    else:
        answer = MOTION_SHAPES[ep % len(MOTION_SHAPES)]
        l1 = "PAUSE IT — IT DISAPPEARS!"
        l2 = "WHAT SHAPE IS HIDING IN THE STATIC?"
        cta = "COMMENT THE SHAPE YOU SEE (NO SPOILERS!)"
        title = "Pause This Video and the Hidden Shape Vanishes! #shorts"
        _draw_motion_shape_mask(md, answer, bw, bh)
        accent_rgb = (255, 110, 180)
        dot_bgr = (195, 118, 255)

    bg_base = build_theme_backdrop(theme, seed=seed)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_centered_text(d, GRID_CX, 228, l1, font("display", 52), (255, 255, 255, 255))
    draw_centered_text(d, GRID_CX, 298, l2, font("ui_bold", 25), (*accent_rgb, 255))
    d.rounded_rectangle([110, 408, 970, 1356], radius=24, fill=(10, 15, 26, 155), outline=(*accent_rgb, 125), width=2)
    d.rounded_rectangle([110, 1430, 970, 1502], radius=36, fill=(14, 22, 38, 236), outline=(*accent_rgb, 235), width=2)
    draw_centered_text(d, GRID_CX, 1452, cta, font("ui_bold", 24), (255, 255, 255, 255))
    h_arr = np.asarray(im, dtype=np.float32)
    hb, ha = h_arr[:, :, [2, 1, 0]], h_arr[:, :, 3:4] / 255.0
    bg_baked = (bg_base.astype(np.float32) * (1.0 - ha) + hb * ha).astype(np.uint8)

    mask_arr = (np.asarray(mask_im) > 128)
    rng_np = np.random.default_rng(seed)
    cell = 6
    gw, gh = bw // cell, bh // cell
    noise_bg = (rng_np.random((gh, gw)) > 0.50).astype(np.uint8)
    noise_fg = (rng_np.random((gh, gw)) > 0.50).astype(np.uint8)
    mask_small = cv2.resize(mask_arr.astype(np.uint8), (gw, gh), interpolation=cv2.INTER_NEAREST) > 0

    raw_mp4 = WORK_DIR / f"f08_motion_hidden_{sub_kind}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    print(f"[08 Visual Brain Tests | motion_hidden ({sub_kind}) | Hidden={answer} | {theme.upper()}] Rendering {duration:.1f}s seamless Ep #{ep}...")
    try:
        for f_i in range(n_frames):
            s_bg = int(round((f_i / float(n_frames)) * gh * 2)) % gh
            s_fg = int(round((f_i / float(n_frames)) * gw * 2)) % gw
            comb = np.where(mask_small, np.roll(noise_fg, s_fg, axis=1), np.roll(noise_bg, s_bg, axis=0))
            patch = np.zeros((gh, gw, 3), dtype=np.uint8)
            patch[comb > 0] = dot_bgr
            patch[comb == 0] = (14, 18, 28)
            frame = bg_baked.copy()
            frame[by1:by2, bx1:bx2] = cv2.resize(patch, (bw, bh), interpolation=cv2.INTER_NEAREST)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = synth_seamless_hypnotic_audio(duration)
    out_mp4 = OUTPUT_DIR / f"08_brain_test_motion_hidden_{sub_kind}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    write_video_meta(
        out_mp4,
        title,
        mcfg["caption"],
        {"format": "08_visual_brain_tests", "mode": "motion_hidden", "sub_kind": sub_kind, "hidden_answer": answer, "theme": theme},
    )
    print(f"[08 Visual Brain Tests | motion_hidden ({sub_kind}) | Hidden={answer}] DONE ({duration:.1f}s seamless!) -> {out_mp4}")


# ---------------------------------------------------------------------------
# 100% Seamless Circular Wrap-Around Hypnotic Audio (Zero Loop Seam!)
# ---------------------------------------------------------------------------

def synth_seamless_hypnotic_audio(duration: float) -> np.ndarray:
    """Wrap-around circular 8.0s audio: crisp clockwork tick-tock + minimal marimba ostinato (ZERO continuous bass drone!)."""
    n_tot = int(round(duration * SR))
    buf = np.zeros(n_tot, dtype=np.float64)

    def mix_wrap(clip: np.ndarray, t_s: float, gain: float) -> None:
        s0 = int(round((t_s % duration) * SR)) % n_tot
        L = len(clip)
        if s0 + L <= n_tot:
            buf[s0 : s0 + L] += clip * gain
        else:
            first = n_tot - s0
            buf[s0:] += clip[:first] * gain
            buf[: L - first] += clip[first:] * gain

    # Crisp 120 BPM hypnotic clockwork tick-tock + gentle repeating 4-note minimal marimba ostinato!
    ostinato = [329.63, 392.00, 440.00, 392.00]
    n_steps = int(round(duration * 2.0))  # 16 even steps across 8.0s
    for k in range(n_steps):
        t_k = (k / float(n_steps)) * duration
        tick_f = 620.0 if (k % 2 == 0) else 470.0
        mix_wrap(synth_pop_click(tick_f), t_k, 0.36 if (k % 2 == 0) else 0.20)
        if k % 2 == 0:
            mix_wrap(synth_marimba_note(ostinato[(k // 2) % len(ostinato)], 0.36), t_k, 0.28)

    peak = float(np.max(np.abs(buf))) + 1e-9
    return (buf / peak) * 0.84


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--mode", choices=ALL_MODES + ["auto", "random"], default="auto")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("visual_brain_tests", args.theme)
    if args.mode in ALL_MODES:
        mode = args.mode
    elif args.mode == "random":
        mode = random.choice(ALL_MODES)
    else:
        mode = ALL_MODES[(ep - 1) % len(ALL_MODES)]
    mcfg = dict(MODE_META[mode])

    if mode == "shell_tracker":
        _render_shell_tracker_mode(ep, seed, ts, theme, mcfg)
        return
    if mode == "motion_hidden":
        _render_motion_hidden_mode(ep, seed, ts, theme, mcfg)
        return

    rng = random.Random(seed)
    cols, rows = mcfg["cols"], mcfg["rows"]
    cell_w = (GRID_X2 - GRID_X1) / float(cols)
    cell_h = (GRID_Y2 - GRID_Y1) / float(rows)
    base_r = min(cell_w, cell_h) * 0.38

    # Dynamic sub-variants for N1 (reverse_spinner), N5 (odd_polygon) & N7 (closed_ring) for infinite freshness!
    poly_base_sides, poly_odd_sides = 5, 6
    if mode == "odd_polygon":
        poly_opts = [
            (5, 6, "SPOT THE 1 HEXAGON!", "220 ARE PENTAGONS (5 SIDES) • ONLY 1 HAS 6!", "220 Are Pentagons, Only 1 Is a Hexagon — Can You Spot It? #shorts"),
            (4, 5, "SPOT THE 1 PENTAGON!", "220 ARE SQUARES (4 SIDES) • ONLY 1 HAS 5!", "220 Are Squares, Only 1 Is a Pentagon — Can You Spot It? #shorts"),
            (6, 7, "SPOT THE 1 HEPTAGON!", "220 ARE HEXAGONS (6 SIDES) • ONLY 1 HAS 7!", "220 Are Hexagons, Only 1 Has 7 Sides — Can You Spot It? #shorts"),
        ]
        poly_base_sides, poly_odd_sides, mcfg["hook_l1"], mcfg["hook_l2"], mcfg["title"] = poly_opts[ep % len(poly_opts)]

    ring_invert = (mode == "closed_ring" and (ep % 2 == 1))
    if ring_invert:
        mcfg["hook_l1"] = "SPOT THE 1 BROKEN RING!"
        mcfg["hook_l2"] = "191 RINGS ARE SEALED • ONLY 1 HAS A GAP!"
        mcfg["title"] = "191 Rings Are Sealed, Only 1 Has a Gap — Can You Spot It? #shorts"

    rev_main_dir = 1.0 if (ep % 2 == 0) else -1.0
    if mode == "reverse_spinner":
        mcfg["hook_l2"] = "191 SPIN CLOCKWISE • ONLY 1 SPINS REVERSE!" if rev_main_dir > 0 else "191 SPIN LEFT • ONLY 1 SPINS RIGHT!"

    # Bury the 1 anomaly deep in the interior (never easy edge/corner!) so peripheral motion hides it!
    cand_cells = [(r, c) for r in range(2, rows - 2) for c in range(2, cols - 2)]
    still_r, still_c = rng.choice(cand_cells)
    coord_label = f"{chr(ord('A') + still_c)}{still_r + 1}"

    # Pre-generate deterministic cell params with EXACT integer cycles per loop (100% invisible loop seam!)
    hue_base = 0.02 if mode == "closed_ring" else (0.62 if mode == "odd_polygon" else (0.50 if theme != "cyber" else 0.28))
    hue_span = 0.34 if mode in ("closed_ring", "odd_polygon") else 0.44
    cells = []
    for r in range(rows):
        for c in range(cols):
            cx = int(GRID_X1 + (c + 0.5) * cell_w)
            cy = int(GRID_Y1 + (r + 0.5) * cell_h)
            frac = (r / float(max(1, rows - 1)) * 0.55) + (c / float(max(1, cols - 1)) * 0.45)
            hue = (hue_base + frac * hue_span) % 1.0
            rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.86, 0.98)
            col_bgr = (int(bf * 255), int(gf * 255), int(rf * 255))
            is_target = (r == still_r and c == still_c)

            if mode == "clock_hands":
                direction = 1.0
                cycles = rng.choice([2, 3])
            elif mode == "reverse_spinner":
                direction = -rev_main_dir if is_target else rev_main_dir
                cycles = 3
            elif mode in ("odd_polygon", "closed_ring"):
                direction = 1.0 if ((r + c) % 2 == 0) else -1.0
                cycles = 1 if mode == "odd_polygon" else 2
            elif mode in ("spinning_gears", "rotating_squares"):
                direction = 1.0 if ((r + c) % 2 == 0) else -1.0
                cycles = rng.choice([2, 3])
            else:
                direction = 1.0 if rng.random() < 0.5 else -1.0
                cycles = rng.choice([2, 3])

            phase0 = rng.uniform(0.0, 2.0 * math.pi)
            cells.append({
                "r": r, "c": c, "cx": cx, "cy": cy,
                "bgr": col_bgr, "dir": direction, "cycles": cycles, "phase0": phase0,
                "is_still": is_target,
            })

    # Exact 8.0-second invisible infinite loop (480 frames -> Frame 480 == Frame 0 to 1e-12!)
    duration = 8.0
    n_frames = int(round(duration * FPS))

    accent_rgb = (255, 136, 72) if mode == "closed_ring" else ((180, 120, 255) if mode == "odd_polygon" else ((74, 255, 142) if theme == "cyber" else (56, 217, 255)))
    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_b, hud_a = build_static_hud(mcfg, cols, rows, cell_w, cell_h, accent_rgb)
    bg_baked = (bg_base.astype(np.float32) * (1.0 - hud_a) + hud_b * hud_a).astype(np.uint8)

    raw_mp4 = WORK_DIR / f"f08_still_v2_{mode}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)

    print(f"[08 Spot The Still v2 SEAMLESS | {mode} | {cols}x{rows}={cols*rows} | Hidden={coord_label} | {theme.upper()}] Rendering exact {duration:.1f}s infinite loop Ep #{ep}...")
    try:
        for f_i in range(n_frames):
            u = f_i / float(n_frames)
            frame = bg_baked.copy()

            for cl in cells:
                is_tgt = cl["is_still"]
                cyc = cl["cycles"]
                if mode == "reverse_spinner":
                    ang = cl["phase0"] + cl["dir"] * 2.0 * math.pi * cyc * u
                    _draw_pinwheel_fan(frame, cl["cx"], cl["cy"], base_r * 1.04, ang, cl["dir"], cl["bgr"])
                elif mode == "odd_polygon":
                    ang = cl["phase0"] + cl["dir"] * 2.0 * math.pi * cyc * u
                    sides = poly_odd_sides if is_tgt else poly_base_sides
                    _draw_polygon_sides(frame, cl["cx"], cl["cy"], base_r * 1.02, ang, sides, cl["bgr"])
                elif mode == "closed_ring":
                    ang_deg = (math.degrees(cl["phase0"]) + cl["dir"] * 360.0 * cyc * u) % 360.0
                    is_closed = (not is_tgt) if ring_invert else is_tgt
                    _draw_ring_gap(frame, cl["cx"], cl["cy"], base_r, ang_deg, is_closed, cl["bgr"])
                else:
                    if is_tgt:
                        ang = cl["phase0"]
                        sc = 0.84
                    elif mode == "oscillating_bars":
                        ang = cl["phase0"] + 0.78 * math.sin(2.0 * math.pi * cyc * u + cl["phase0"])
                        sc = 0.84
                    elif mode == "pulsing_hexagons":
                        ang = cl["phase0"] + cl["dir"] * 2.0 * math.pi * (cyc - 1) * u
                        sc = 0.78 + 0.17 * math.sin(2.0 * math.pi * cyc * u + cl["phase0"])
                    else:
                        ang = cl["phase0"] + cl["dir"] * 2.0 * math.pi * cyc * u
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

            frame = apply_fast_bloom(frame, strength=0.32)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = synth_seamless_hypnotic_audio(duration)
    out_mp4 = OUTPUT_DIR / f"08_brain_test_{mode}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    write_video_meta(
        out_mp4,
        mcfg["title"],
        mcfg["caption"],
        {"format": "08_visual_brain_tests", "mode": mode, "grid": f"{cols}x{rows}", "hidden_answer": coord_label, "theme": theme},
    )
    print(f"[08 Visual Brain Tests | {mode} | {cols*rows} shapes | Hidden={coord_label}] DONE ({duration:.1f}s seamless!) -> {out_mp4}")


if __name__ == "__main__":
    main()
