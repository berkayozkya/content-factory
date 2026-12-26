"""
Physics Format #8 (PRO Viral Seamless Illusion): "Can You Spot The Still One?"
(content-factory/channels/physics/08_spot_the_still.py)

Engineered for Maximum Rewatch Rate (300%-800% AVD) & Comment Floods on KineticSim Lab (Global EN | 60 FPS):
  - MASSIVE dense kinetic field (192 to 221 precision moving/spinning geometric shapes!) where
    EXACTLY ONE shape buried deep inside is frozen dead-still — 100% identical color, size & brightness!
  - ZERO countdown timer, ZERO progress bar, ZERO answer reveal!
  - 100% MATHEMATICALLY SEAMLESS 8.0-SECOND INFINITE LOOP (Frame N == Frame 0 to 1e-12 precision +
    circular wrap-around minimal clockwork audio) — viewers scan for 30+ seconds without ever realizing
    the video already looped 4 times!
  - Subtle micro-coordinates (A..M / 1..17) along grid margins so commenters debate the exact answer!
  - 6 Distinct Kinetic Illusion Modes (auto-rotating):
      1) spinning_gears   : 192 precision neon gears (12x16) — 1 gear is frozen!
      2) rotating_squares : 221 nested glowing squares (13x17) — 1 square isn't spinning!
      3) clock_hands      : 192 minimalist ticking clocks (12x16) — 1 clock has stopped!
      4) orbiting_dots    : 192 orbital rings with dots (12x16) — 1 dot isn't moving!
      5) pulsing_hexagons : 192 breathing spinning hexagons (12x16) — 1 hexagon is frozen!
      6) oscillating_bars : 221 rocking kinetic bars (13x17) — 1 bar is dead still!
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
    "spinning_gears",
    "rotating_squares",
    "clock_hands",
    "orbiting_dots",
    "pulsing_hexagons",
    "oscillating_bars",
]

MODE_META: Dict[str, dict] = {
    "spinning_gears": {
        "cols": 12, "rows": 16,
        "hook_l1": "FIND THE FROZEN GEAR!",
        "hook_l2": "191 ARE SPINNING • ONLY 1 IS STILL!",
        "title": "191 Gears Are Spinning, Only 1 Is Frozen — Can You Spot It? #shorts",
        "caption": "99% can't find it without watching twice — drop the exact coordinate in the comments!\n\n#shorts #opticalillusion #braingames #satisfying #puzzle",
    },
    "rotating_squares": {
        "cols": 13, "rows": 17,
        "hook_l1": "SPOT THE STILL SQUARE!",
        "hook_l2": "220 ARE SPINNING • 1 IS FROZEN!",
        "title": "220 Squares Are Spinning, 1 Is Frozen — Can Your Eyes Catch It? #shorts",
        "caption": "Don't blink! Comment the coordinate if you actually spot the frozen square!\n\n#shorts #opticalillusion #puzzle #satisfying #eyeexam",
    },
    "clock_hands": {
        "cols": 12, "rows": 16,
        "hook_l1": "WHICH CLOCK STOPPED?",
        "hook_l2": "191 ARE TICKING • 1 IS FROZEN!",
        "title": "191 Clocks Are Ticking, Only 1 Stopped — Can You Spot It? #shorts",
        "caption": "Comment the exact coordinate if you found the stopped clock!\n\n#shorts #opticalillusion #braingames #puzzle #satisfying",
    },
    "orbiting_dots": {
        "cols": 12, "rows": 16,
        "hook_l1": "FIND THE STILL DOT!",
        "hook_l2": "191 ARE ORBITING • 1 ISN'T MOVING!",
        "title": "Only 1 of These 192 Orbs Isn't Moving — Can You Find It? #shorts",
        "caption": "Only 1% spot it on the first loop — drop the coordinate in the comments!\n\n#shorts #opticalillusion #satisfying #puzzle #brainteaser",
    },
    "pulsing_hexagons": {
        "cols": 12, "rows": 16,
        "hook_l1": "FIND THE STILL HEXAGON!",
        "hook_l2": "191 ARE MOVING • 1 IS FROZEN!",
        "title": "191 Hexagons Are Moving, Only 1 Is Still — Can You Spot It? #shorts",
        "caption": "Comment the row & column if your eyes caught the still hexagon!\n\n#shorts #opticalillusion #geometry #satisfying #puzzle",
    },
    "oscillating_bars": {
        "cols": 13, "rows": 17,
        "hook_l1": "FIND THE ONE NOT MOVING!",
        "hook_l2": "220 ARE MOVING • 1 IS DEAD STILL!",
        "title": "220 Bars Are Moving, Only 1 Is Still — Can You Spot It? #shorts",
        "caption": "Bet you can't find it in one watch — drop the coordinate in the comments!\n\n#shorts #opticalillusion #satisfying #puzzle #visualtest",
    },
}

# Expansive Safe-Zone Kinetic Field (x=108..914, y=296..1320 -> huge crisp canvas, clear of Shorts/Reels/TikTok UI!)
GRID_X1, GRID_X2 = 108, 914   # 806px wide; row numbers sit at x=78, right margin clears right UI stack!
GRID_Y1, GRID_Y2 = 296, 1320  # 1,024px tall; col letters at y=268, sleek CTA pill at y=1346..1416!
GRID_CX = (GRID_X1 + GRID_X2) // 2


def build_static_hud(mode_cfg: dict, cols: int, rows: int, cell_w: float, cell_h: float, accent_rgb: Tuple[int, int, int]) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders razor-sharp Google Fonts hook, micro-coordinates (A..M / 1..17) & static loop-seamless CTA pill."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Top Hook (dead-centered above the grid!)
    f1_sz = 56
    while f1_sz > 34 and d.textbbox((0, 0), mode_cfg["hook_l1"], font=font("display", f1_sz))[2] > 840:
        f1_sz -= 2
    draw_centered_text(d, GRID_CX, 138, mode_cfg["hook_l1"], font("display", f1_sz), (255, 255, 255, 255))

    f2_sz = 27
    while f2_sz > 18 and d.textbbox((0, 0), mode_cfg["hook_l2"], font=font("ui_bold", f2_sz))[2] > 840:
        f2_sz -= 2
    draw_centered_text(d, GRID_CX, 208, mode_cfg["hook_l2"], font("ui_bold", f2_sz), (*accent_rgb, 255))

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
    by1, by2 = 1344, 1412
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=34, fill=(14, 22, 38, 232), outline=(*accent_rgb, 230), width=2)
    draw_centered_text(d, GRID_CX, by1 + 20, "FOUND IT? COMMENT THE COORDINATE!", font("ui_bold", 25), (255, 255, 255, 255))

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


# ---------------------------------------------------------------------------
# 100% Seamless Circular Wrap-Around Hypnotic Audio (Zero Loop Seam!)
# ---------------------------------------------------------------------------

def synth_seamless_hypnotic_audio(duration: float) -> np.ndarray:
    """Wrap-around circular 8.0s audio: subtle dark clockwork rhythm with ZERO countdown or ending cue!"""
    n_tot = int(round(duration * SR))
    buf = np.zeros(n_tot, dtype=np.float64)
    t_arr = np.linspace(0.0, duration, n_tot, endpoint=False)

    # Exact integer-cycle dark hypnotic ambient bed (loops invisibly from 8.0s -> 0.0s!)
    f1 = round(110.0 * duration) / duration
    f2 = round(164.81 * duration) / duration
    pulse = 0.68 + 0.32 * (np.sin(2.0 * np.pi * (2.0 * duration / duration) * t_arr) ** 2)
    buf += (0.58 * np.sin(2.0 * np.pi * f1 * t_arr) + 0.34 * np.sin(2.0 * np.pi * f2 * t_arr)) * pulse * 0.14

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
    base_r = min(cell_w, cell_h) * 0.38

    # Bury the 1 frozen shape deep in the interior (never easy edge/corner!) so peripheral motion hides it!
    cand_cells = [(r, c) for r in range(2, rows - 2) for c in range(2, cols - 2)]
    still_r, still_c = rng.choice(cand_cells)
    coord_label = f"{chr(ord('A') + still_c)}{still_r + 1}"

    # Pre-generate deterministic cell params with EXACT integer cycles per loop (100% invisible loop seam!)
    cells = []
    for r in range(rows):
        for c in range(cols):
            cx = int(GRID_X1 + (c + 0.5) * cell_w)
            cy = int(GRID_Y1 + (r + 0.5) * cell_h)
            frac = (r / float(max(1, rows - 1)) * 0.55) + (c / float(max(1, cols - 1)) * 0.45)
            hue = (0.50 + frac * 0.44) % 1.0 if theme != "cyber" else (0.28 + frac * 0.42) % 1.0
            rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.86, 0.98)
            col_bgr = (int(bf * 255), int(gf * 255), int(rf * 255))

            if mode == "clock_hands":
                direction = 1.0  # All clocks tick clockwise like real clocks!
                cycles = rng.choice([2, 3])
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
                "is_still": (r == still_r and c == still_c),
            })

    # Exact 8.0-second invisible infinite loop (480 frames -> Frame 480 == Frame 0 to 1e-12!)
    duration = 8.0
    n_frames = int(round(duration * FPS))

    accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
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
                if cl["is_still"]:
                    ang = cl["phase0"]
                    sc = 0.84
                else:
                    cyc = cl["cycles"]
                    if mode == "oscillating_bars":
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
    out_mp4 = OUTPUT_DIR / f"08_spot_still_{mode}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    write_video_meta(
        out_mp4,
        mcfg["title"],
        mcfg["caption"],
        {"format": "08_spot_the_still", "mode": mode, "grid": f"{cols}x{rows}", "hidden_answer": coord_label, "theme": theme},
    )
    print(f"[08 Spot The Still v2 SEAMLESS | {mode} | {cols*rows} shapes | Hidden={coord_label}] DONE ({duration:.1f}s seamless!) -> {out_mp4}")


if __name__ == "__main__":
    main()
