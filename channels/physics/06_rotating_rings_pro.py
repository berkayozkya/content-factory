"""
Physics Format #6 (PRO v3): 1,000–2,000 Rotating Rings Escape — Single Ball, 720 Hz O(1) Real Physics!
(content-factory/channels/physics/06_rotating_rings_pro.py)

Upgraded to User Specs (Themes A 'obsidian' & C 'cyber'):
  - MASSIVE viral scale: 1,000 / 1,500 / 2,000 REAL concentric neon rings (auto-rotated per episode!)
    with smooth inward conveyor zoom (~80 razor-thin crystal-clear rings visible in the vortex at once,
    fresh outer rings seamlessly streaming in until the final collapse down to 0!).
  - SINGLE glowing comet ball with silky continuous tapered neon ribbon trail (zero dotted gaps!)
    + expanding neon shockwave rings on ring shatters!
  - Ascending musical harp/marimba pentatonic glissando rising smoothly from 0% -> 100% + rich shatter thump!
  - Full Stadium VictoryCelebration finale (golden sunburst rays, crown, fireworks, confetti, exact escape time!).
  - 100% REAL organic physics at 720 Hz (12 substeps/frame) — O(1) active-ring collision queue!
"""
import argparse
import colorsys
import math
import random
from typing import List, Optional, Tuple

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
    VictoryCelebration,
    apply_fast_bloom,
    build_theme_backdrop,
    build_theme_hud_overlay,
    draw_centered_text,
    font,
    next_episode,
    open_nvenc_pipe,
    synth_explosion_chord,
    synth_marimba_note,
    synth_victory_fanfare,
    write_video_meta,
    write_wav_and_mux,
)

CX, CY = W // 2, 855
R_INNER = 96.0
R_OUTER = 434.0
RING_GAP = 4.6
BALL_R = 13.0
GRAVITY = 1040.0

PATTERNS = ["spiral_lock", "spiral_tight", "spiral_wide"]
RING_COUNTS = [1000, 1500, 2000]

CTA_LIST = [
    "HOW MANY SECONDS TO ESCAPE ALL {N} RINGS? COMMENT!",
    "WAIT FOR THE FINAL RING SHATTER!",
    "CAN ONE BALL REALLY BREAK ALL {N} RINGS?",
    "WATCH UNTIL THE LAST RING — PURE SATISFACTION!",
]

# Lush 3.5-octave ascending crystalline pentatonic scale (C4 -> G7) for hypnotic ring-pass streaks!
ASCENDING_HARP = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00,
    1046.50, 1174.66, 1318.51, 1567.98, 1760.00,
    2093.00, 2349.32, 2637.02, 3135.96,
]


def angle_in_gap(angle_deg: float, gap_center_deg: float, gap_half_deg: float) -> bool:
    diff = (angle_deg - gap_center_deg + 180.0) % 360.0 - 180.0
    return abs(diff) <= gap_half_deg


def synth_ring_pass_chime(freq: float, streak: int = 1) -> np.ndarray:
    """
    Ultra-satisfying crystalline glass-kalimba POP-CHIME for passing through each ring!
    Short crisp transient snap + bright harmonic bell shimmer that sparkles cleanly even at 35+ rings/sec!
    """
    dur = 0.17 if streak >= 4 else 0.24
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    # 1.5ms crisp glossy pop transient (tactile bead-click!)
    pop = np.sin(2 * np.pi * min(4200.0, freq * 2.4) * t) * np.exp(-t * 280.0) * 0.42
    # Pure crystalline bell / kalimba tone with lush shimmer
    atk = 1.0 - np.exp(-t * 520.0)
    dec = np.exp(-t * (19.0 if streak >= 4 else 13.0))
    tone = (
        0.64 * np.sin(2 * np.pi * freq * t)
        + 0.24 * np.sin(2 * np.pi * min(9000.0, freq * 2.0) * t)
        + 0.12 * np.sin(2 * np.pi * min(11000.0, freq * 3.0) * t)
    ) * atk * dec
    # Gentle warm punch only on the first ring of a burst so rapid streaks never turn muddy!
    sub = (np.sin(2 * np.pi * (110.0 * np.exp(-t * 14.0) + 52.0) * t) * np.exp(-t * 26.0) * 0.34) if streak <= 2 else 0.0
    return pop + tone * 0.88 + sub


def make_escape_trophy_sprite(n_rings: int, escape_sec: float, accent_rgb: Tuple[int, int, int], radius: int = 114) -> Tuple[np.ndarray, np.ndarray]:
    """Renders a crisp golden victory medallion displaying exact ring count & escape time."""
    sz = radius * 2 + 8
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = sz // 2
    d.ellipse([4, 4, sz - 5, sz - 5], fill=(22, 28, 46, 255), outline=(255, 212, 64, 255), width=8)
    d.ellipse([16, 16, sz - 17, sz - 17], fill=(*accent_rgb, 48), outline=(255, 236, 140, 220), width=3)
    draw_centered_text(d, c, c - 48, f"{escape_sec:.1f}s", font("display", 56), (255, 230, 96, 255))
    draw_centered_text(d, c, c + 18, f"{n_rings:,} RINGS", font("mono", 22), (245, 248, 255, 245))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def build_rings_counter_pill(rem_rings: int, accent_rgb: Tuple[int, int, int]) -> Tuple[np.ndarray, np.ndarray]:
    """Crisp Google Fonts PIL glass pill for RINGS LEFT (replaces raw cv2.putText box)."""
    pw, ph = 390, 62
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, pw - 3, ph - 3], radius=31, fill=(14, 22, 38, 232), outline=(*accent_rgb, 235), width=2)
    draw_centered_text(d, pw // 2, 15, f"RINGS LEFT: {rem_rings:,}", font("mono", 28), (255, 255, 255, 255))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def make_vortex_spec(n_rings: int, pattern: str, theme: str, rng: random.Random) -> dict:
    """
    O(1) parametric 1,000-2,000 ring vortex spec:
      - Ultra-dense razor-sharp concentric rings (~80 to 125 visible simultaneously!).
      - Invariant spiral curvature (step_deg scales with ring_gap) so 1,000, 1,500 & 2,000 rings
        ALL produce an unmistakable viral spiral & finish organically in ~26-40s!
    """
    base_ang = rng.uniform(0.0, 360.0)
    spin_dir = 1.0 if rng.random() < 0.5 else -1.0

    # Pack ultra-dense concentric rings visually on screen for 1,500 / 2,000 ring editions!
    ring_gap = 4.4 if n_rings <= 1100 else (3.4 if n_rings <= 1650 else 2.8)
    scale_f = 1000.0 / float(max(500, n_rings))

    # Graceful sweeping spiral corridors tuned so the ball periodically locks cleanly onto the
    # open highway and slices through 60-250+ consecutive rings in one breathtaking hyperspace rush!
    if pattern == "spiral_tight":
        step_deg = 0.92 * scale_f
        speed = 54.0 * spin_dir
        gap_half = 31.0
    elif pattern == "spiral_wide":
        step_deg = 0.56 * scale_f
        speed = 46.0 * spin_dir
        gap_half = 30.0
    else:  # spiral_lock
        step_deg = 0.72 * scale_f
        speed = 50.0 * spin_dir
        gap_half = 31.0

    # Precompute vivid rainbow BGR palette for all N rings (smooth multi-cycle neon gradient!)
    colors: List[Tuple[int, int, int]] = []
    hue_cycles = max(2.5, n_rings / 260.0)
    for i in range(n_rings):
        frac = i / float(max(1, n_rings - 1))
        if theme == "cyber":
            hue = (0.28 + (frac * hue_cycles) % 1.0 * 0.55) % 1.0
        else:
            hue = (0.52 + frac * hue_cycles) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.92, 1.0)
        colors.append((int(bf * 255), int(gf * 255), int(rf * 255)))

    return {
        "n_rings": n_rings,
        "ring_gap": ring_gap,
        "base_ang": base_ang,
        "spin_dir": spin_dir,
        "step_deg": step_deg,
        "speed": speed,
        "gap_half": gap_half,
        "colors": colors,
        "first_alive": 0,
        "r_front": R_INNER,
        "rot_deg": 0.0,
    }


def ring_gap_angle(vortex: dict, idx: int) -> float:
    return (vortex["base_ang"] + idx * vortex["step_deg"] * vortex["spin_dir"] + vortex["rot_deg"]) % 360.0


def simulate_step(
    ball: dict, vortex: dict, t_sec: float, sub_dt: float, rng: random.Random,
    sound_events=None, sparks=None, shockwaves=None, vfx_rng=None, stats=None,
):
    n_rings = vortex["n_rings"]
    vortex["rot_deg"] = (vortex["rot_deg"] + vortex["speed"] * sub_dt) % 360.0

    # Smooth conveyor pull: during a blistering open-corridor mega-streak, pull smoothly faster
    # so the ball surfs right down the spinning hyperspace highway without ever leaving the arena!
    if vortex["first_alive"] < n_rings and vortex["r_front"] > R_INNER:
        excess = vortex["r_front"] - R_INNER
        in_streak = (stats is not None) and ((t_sec - stats.get("last_break_t", -9.0)) < 0.14)
        if in_streak:
            pull_v = min(1450.0, excess * 7.2)
        else:
            pull_v = min(720.0, excess * (4.6 if vortex["r_front"] > 250.0 else 3.0))
        vortex["r_front"] = max(R_INNER, vortex["r_front"] - pull_v * sub_dt)

    ball["vy"] += GRAVITY * sub_dt
    ball["x"] += ball["vx"] * sub_dt
    ball["y"] += ball["vy"] * sub_dt

    dx = ball["x"] - CX
    dy = ball["y"] - CY
    dist = math.hypot(dx, dy)
    ang_deg = math.degrees(math.atan2(dy, dx)) % 360.0

    fi = vortex["first_alive"]
    if fi < n_rings:
        active_r = vortex["r_front"]
        limit_r = active_r - BALL_R
        if dist >= limit_r and dist > 1e-6:
            g_ang = ring_gap_angle(vortex, fi)
            if angle_in_gap(ang_deg, g_ang, vortex["gap_half"]):
                # Ball slipped organically through the spinning spiral door -> SHATTER RING!
                if dist >= active_r - BALL_R * 0.45:
                    col_b = vortex["colors"][fi]
                    vortex["first_alive"] = fi + 1
                    # Keep mega-streaks comfortably framed inside r <= 275px so outer rings rush inward past the ball!
                    if active_r < 275.0:
                        vortex["r_front"] = active_r + vortex["ring_gap"]
                    else:
                        vortex["r_front"] = active_r
                        # Keep ball gently framed on the hyperspace ring boundary during 150+ ring runs
                        if dist > active_r + 4.0:
                            sc_b = (active_r + 4.0) / dist
                            ball["x"] = CX + dx * sc_b
                            ball["y"] = CY + dy * sc_b
                    cur_streak = 1
                    if stats is not None:
                        stats["broken"] += 1
                        stats["shake"] = min(13.0, stats["shake"] + 1.4)
                        if (t_sec - stats.get("last_break_t", -9.0)) < 0.18:
                            stats["streak"] = stats.get("streak", 0) + 1
                        else:
                            stats["streak"] = 1
                        cur_streak = stats["streak"]
                        stats["max_streak"] = max(stats.get("max_streak", 0), cur_streak)
                        stats["last_break_t"] = t_sec
                    is_last = (vortex["first_alive"] >= n_rings)
                    if sound_events is not None and stats is not None:
                        # Satisfying ascending crystal cascade: climbs with BOTH overall progress AND active streak!
                        prog_f = min(1.0, stats["broken"] / float(max(1, n_rings)))
                        base_i = int(prog_f * 6.0)
                        streak_climb = min(len(ASCENDING_HARP) - 1 - base_i, (cur_streak - 1) // 2)
                        note_f = ASCENDING_HARP[min(len(ASCENDING_HARP) - 1, base_i + streak_climb)]
                        sound_events.append((t_sec, "win" if is_last else "break", note_f, cur_streak))
                    # Expanding neon shockwave ring (throttled cleanly during mega-chains!)
                    if shockwaves is not None and stats is not None:
                        if is_last or (t_sec - stats.get("last_sw_t", -1.0)) >= 0.15:
                            stats["last_sw_t"] = t_sec
                            shockwaves.append([CX, CY, active_r, active_r + 122.0, 0.34, 0.34, col_b])
                    # Luminous ring shatter sparks (capped cleanly so 150-ring chains stay silky 60 FPS!)
                    if sparks is not None and vfx_rng is not None and len(sparks) < 280:
                        step_deg = 24 if not is_last else 8
                        for deg in range(0, 360, step_deg):
                            rad = math.radians(deg + vfx_rng.uniform(-6, 6))
                            sp = vfx_rng.uniform(150, 540)
                            sparks.append([
                                CX + math.cos(rad) * active_r,
                                CY + math.sin(rad) * active_r,
                                math.cos(rad) * sp, math.sin(rad) * sp - 70.0,
                                0.56, 0.56, col_b,
                            ])
            else:
                # Crisp elastic ring bounce with organic escalating speed (+1.8% per bounce)!
                nx, ny = dx / dist, dy / dist
                ball["x"] = CX + nx * limit_r
                ball["y"] = CY + ny * limit_r
                dot = ball["vx"] * nx + ball["vy"] * ny
                if dot > 0:
                    tx, ty = -ny, nx
                    ring_tan_v = math.radians(vortex["speed"]) * active_r * 0.04
                    ball["vx"] = (ball["vx"] - 2.0 * dot * nx) * 1.018 + tx * ring_tan_v
                    ball["vy"] = (ball["vy"] - 2.0 * dot * ny) * 1.018 + ty * ring_tan_v
                    spd = math.hypot(ball["vx"], ball["vy"])
                    # Smooth escalating speed ceiling so late-game slashes feel electric!
                    prog_f = (stats["broken"] / float(max(1, n_rings))) if stats else 0.0
                    max_spd = 1280.0 + 420.0 * prog_f
                    min_spd = 860.0 + 200.0 * prog_f
                    if spd > max_spd:
                        ball["vx"] *= max_spd / spd
                        ball["vy"] *= max_spd / spd
                    elif spd < min_spd:
                        ball["vx"] *= min_spd / max(1.0, spd)
                        ball["vy"] *= min_spd / max(1.0, spd)
                    if stats is not None:
                        if sound_events is not None:
                            base_i = int(prog_f * 6.0)
                            note_f = ASCENDING_HARP[min(len(ASCENDING_HARP) - 1, base_i + (stats["bounces"] % 4))] * 0.5
                            sound_events.append((t_sec, "note", note_f, 0))
                        stats["bounces"] += 1
                        stats["streak"] = 0
                    ball["hue"] = (ball["hue"] + 0.022) % 1.0
                    if sparks is not None and vfx_rng is not None and len(sparks) < 260:
                        ix, iy = CX + nx * active_r, CY + ny * active_r
                        col_b = vortex["colors"][fi]
                        for _s in range(6):
                            a_s = math.atan2(-ny, -nx) + vfx_rng.uniform(-1.0, 1.0)
                            sp = vfx_rng.uniform(140, 420)
                            sparks.append([ix, iy, math.cos(a_s) * sp, math.sin(a_s) * sp, 0.30, 0.30, col_b])
    else:
        # Escaped all rings -> bounce freely inside symmetric Safe-Zone walls during victory hold!
        if ball["x"] < 102 or ball["x"] > W - 102:
            ball["vx"] = -ball["vx"]
            ball["x"] = max(102.0, min(W - 102.0, ball["x"]))
        if ball["y"] < 410 or ball["y"] > 1380:
            ball["vy"] = -ball["vy"]
            ball["y"] = max(410.0, min(1380.0, ball["y"]))


def dry_run_escape_stats(seed: int, n_rings: int, pattern: str, theme: str, max_sec: float = 55.0) -> Tuple[Optional[float], int]:
    """Returns (escape_time_or_None, max_consecutive_ring_streak)."""
    rng = random.Random(seed)
    vortex = make_vortex_spec(n_rings, pattern, theme, rng)
    ball = {
        "x": CX + rng.uniform(-18.0, 18.0),
        "y": CY - rng.uniform(12.0, 28.0),
        "vx": rng.choice([-1.0, 1.0]) * rng.uniform(420.0, 580.0),
        "vy": -rng.uniform(220.0, 360.0),
        "hue": 0.35 if theme == "cyber" else 0.55,
    }
    stats = {"broken": 0, "bounces": 0, "shake": 0.0, "streak": 0, "max_streak": 0, "last_break_t": -9.0}
    dt = 1.0 / FPS
    sub_steps = 12
    sub_dt = dt / sub_steps
    for f_i in range(int(max_sec * FPS)):
        t_sec = f_i * dt
        for _ in range(sub_steps):
            simulate_step(ball, vortex, t_sec, sub_dt, rng, stats=stats)
        if stats["broken"] >= n_rings:
            return t_sec, stats["max_streak"]
    return None, stats["max_streak"]


def dry_run_escape_time(seed: int, n_rings: int, pattern: str, theme: str, max_sec: float = 55.0) -> Optional[float]:
    tf, _ = dry_run_escape_stats(seed, n_rings, pattern, theme, max_sec=max_sec)
    return tf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--rings", type=int, default=0, help="Ring count (0 = auto 1000/1500/2000)")
    parser.add_argument("--pattern", choices=PATTERNS + ["random"], default="random")
    args, _ = parser.parse_known_args()

    ep, base_seed, ts, theme = next_episode("rotating_rings_en", args.theme)
    n_rings = args.rings if args.rings >= 100 else RING_COUNTS[ep % len(RING_COUNTS)]
    pattern = args.pattern if args.pattern in PATTERNS else PATTERNS[ep % len(PATTERNS)]

    # Pre-select 100% organic escape seed that ALSO features epic long-corridor mega-streaks (>=85 rings in one run!)
    sim_seed, pred_fin, pred_streak = base_seed, None, 0
    for off in range(80):
        tf, ms = dry_run_escape_stats(base_seed + off, n_rings, pattern, theme, max_sec=44.0)
        if tf is not None and 22.0 <= tf <= 42.0 and ms >= 85:
            sim_seed, pred_fin, pred_streak = base_seed + off, tf, ms
            break
    if pred_fin is None:
        for off in range(80):
            tf, ms = dry_run_escape_stats(base_seed + off, n_rings, pattern, theme, max_sec=56.0)
            if tf is not None and 18.0 <= tf <= 54.0 and ms >= 55:
                sim_seed, pred_fin, pred_streak = base_seed + off, tf, ms
                break
    if pred_fin is None:
        for off in range(80):
            tf, ms = dry_run_escape_stats(base_seed + off, n_rings, pattern, theme, max_sec=68.0)
            if tf is not None and 16.0 <= tf <= 64.0:
                sim_seed, pred_fin, pred_streak = base_seed + off, tf, ms
                break
    assert pred_fin is not None, f"No organic escape seed found for rings={n_rings}, pattern={pattern}"

    hold_end = 3.6
    duration = round(pred_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    # Bit-for-bit deterministic replay of sim_seed!
    rng = random.Random(sim_seed)
    vfx_rng = random.Random(sim_seed + 777)
    vortex = make_vortex_spec(n_rings, pattern, theme, rng)
    ball = {
        "x": CX + rng.uniform(-18.0, 18.0),
        "y": CY - rng.uniform(12.0, 28.0),
        "vx": rng.choice([-1.0, 1.0]) * rng.uniform(420.0, 580.0),
        "vy": -rng.uniform(220.0, 360.0),
        "hue": 0.35 if theme == "cyber" else 0.55,
    }

    cta_txt = CTA_LIST[ep % len(CTA_LIST)].replace("{N}", f"{n_rings:,}")
    bg_base = build_theme_backdrop(theme, seed=base_seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1=f"{n_rings:,} ROTATING RINGS",
        title_l2="EVERY BOUNCE = +2% SPEED!",
        footer_cta=cta_txt,
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
    ring_bgr = (accent_rgb[2], accent_rgb[1], accent_rgb[0])
    trail: List[Tuple[float, float, Tuple[int, int, int]]] = []
    sparks = []
    shockwaves = []  # [cx, cy, r0, r1, ttl, max_ttl, bgr]
    sound_events = []
    stats = {"broken": 0, "bounces": 0, "shake": 0.0, "last_sw_t": -1.0, "streak": 0, "max_streak": 0, "last_break_t": -9.0}
    escape_t = None
    celebration = None
    win_sprite = None
    pill_cache = None
    pill_key = -1

    raw_mp4 = WORK_DIR / f"f06_v3_{n_rings}r_{pattern}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS
    sub_steps = 12
    sub_dt = dt / sub_steps

    print(f"[06 Rotating Rings PRO v3 | {n_rings:,} rings | {pattern} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, escape at ~{pred_fin:.1f}s, max_streak={pred_streak} rings)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt

            prev_rf = vortex["r_front"]
            for _ in range(sub_steps):
                simulate_step(ball, vortex, t_sec, sub_dt, rng, sound_events, sparks, shockwaves, vfx_rng, stats)
                if escape_t is None and stats["broken"] >= n_rings:
                    escape_t = t_sec
                    celebration = VictoryCelebration(CX, 800, seed=ep * 613 + 7)
                    win_sprite = make_escape_trophy_sprite(n_rings, escape_t, accent_rgb, radius=114)
                    stats["shake"] = 18.0

            # Keep comet trail locked to the active chamber camera frame (prevents old trail tail sticking outside shrunk rings!)
            dr_pull = max(0.0, prev_rf - vortex["r_front"])
            if dr_pull > 0.05 and trail and escape_t is None:
                lim_tr = max(R_INNER, vortex["r_front"] - BALL_R)
                synced_tr = []
                for tx, ty, tc in trail:
                    tdx, tdy = tx - CX, ty - CY
                    td = math.hypot(tdx, tdy)
                    if td > 1e-3:
                        ntd = min(lim_tr, max(0.0, td - dr_pull))
                        synced_tr.append((CX + tdx * (ntd / td), CY + tdy * (ntd / td), tc))
                    else:
                        synced_tr.append((tx, ty, tc))
                trail = synced_tr

            frame = bg_base.copy()
            sh = stats["shake"]
            sx = int(vfx_rng.uniform(-sh, sh)) if sh > 0.5 else 0
            sy = int(vfx_rng.uniform(-sh, sh)) if sh > 0.5 else 0
            stats["shake"] = max(0.0, sh - 54.0 * dt)

            # Draw visible concentric razor-sharp neon rings (~80 to 125 rings inside R_OUTER at once,
            # streaming seamlessly inward from the 1,000-2,000 ring stack with smooth outer-rim fade-in!)
            fi = vortex["first_alive"]
            r0 = vortex["r_front"]
            rgap = vortex["ring_gap"]
            gap_h = vortex["gap_half"]
            colors = vortex["colors"]
            base_thick = 2 if rgap >= 3.3 else 1
            max_vis = min(n_rings, fi + int((R_OUTER - r0) / rgap) + 2)
            for idx in range(fi, max_vis):
                r_cur = r0 + (idx - fi) * rgap
                if r_cur > R_OUTER:
                    break
                ri = int(round(r_cur))
                g_ang = ring_gap_angle(vortex, idx)
                a1 = g_ang + gap_h
                a2 = g_ang + 360.0 - gap_h
                col = colors[idx]
                if r_cur > R_OUTER - 32.0:
                    fade = max(0.0, (R_OUTER - r_cur) / 32.0)
                    col = (int(col[0] * fade), int(col[1] * fade), int(col[2] * fade))
                thick = 4 if idx == fi else base_thick
                cv2.ellipse(frame, (CX + sx, CY + sy), (ri, ri), 0, a1, a2, col, thick, cv2.LINE_AA)
                if idx == fi:
                    # Bright luminous door-edge pearls on active innermost escape ring!
                    for edge_a in (a1, a2):
                        rad = math.radians(edge_a)
                        ex = int(CX + sx + math.cos(rad) * ri)
                        ey = int(CY + sy + math.sin(rad) * ri)
                        cv2.circle(frame, (ex, ey), 5, (255, 255, 255), -1, cv2.LINE_AA)

            # Expanding neon shockwave rings on ring shatters!
            alive_sw = []
            for sw in shockwaves:
                sw[4] -= dt
                if sw[4] > 0:
                    prog = 1.0 - (sw[4] / sw[5])
                    cur_r = int(sw[2] + (sw[3] - sw[2]) * (1.0 - (1.0 - prog) ** 2))
                    al = (sw[4] / sw[5]) ** 1.3
                    cv2.circle(frame, (int(sw[0]) + sx, int(sw[1]) + sy), max(8, cur_r), tuple(int(c * al) for c in sw[6]), max(2, int(6 * al)), cv2.LINE_AA)
                    alive_sw.append(sw)
            shockwaves = alive_sw

            # Silky 2-pass continuous tapered neon comet ribbon (liquid seamless glow + laser-bright core!)
            rf, gf, bf = colorsys.hsv_to_rgb(ball["hue"], 0.90, 1.0)
            bcol = (int(bf * 255), int(gf * 255), int(rf * 255))
            trail.append((ball["x"], ball["y"], bcol))
            if len(trail) > 30:
                trail.pop(0)
            n_tr = len(trail)
            for ti in range(1, n_tr):
                frac = ti / float(n_tr)
                p1 = (int(trail[ti - 1][0]) + sx, int(trail[ti - 1][1]) + sy)
                p2 = (int(trail[ti][0]) + sx, int(trail[ti][1]) + sy)
                tc = trail[ti][2]
                glow_c = tuple(int(c * (frac ** 1.4) * 0.78) for c in tc)
                cv2.line(frame, p1, p2, glow_c, max(2, int(BALL_R * 1.55 * frac)), cv2.LINE_AA)
            for ti in range(1, n_tr):
                frac = ti / float(n_tr)
                if frac > 0.30:
                    p1 = (int(trail[ti - 1][0]) + sx, int(trail[ti - 1][1]) + sy)
                    p2 = (int(trail[ti][0]) + sx, int(trail[ti][1]) + sy)
                    tc = trail[ti][2]
                    core_c = tuple(int(min(255, c * 0.55 + 145) * frac) for c in tc)
                    cv2.line(frame, p1, p2, core_c, max(1, int(BALL_R * 0.58 * frac)), cv2.LINE_AA)

            # Radiant Comet Ball Head
            bx_i, by_i = int(ball["x"]) + sx, int(ball["y"]) + sy
            cv2.circle(frame, (bx_i, by_i), int(round(BALL_R)), bcol, -1, cv2.LINE_AA)
            cv2.circle(frame, (bx_i, by_i), int(round(BALL_R * 0.48)), (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, (bx_i, by_i), int(round(BALL_R)), (255, 255, 255), 2, cv2.LINE_AA)

            # Ring shatter sparks!
            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[3] += 540.0 * dt
                sp[4] -= dt
                if sp[4] > 0:
                    al = sp[4] / sp[5]
                    cv2.circle(frame, (int(sp[0]) + sx, int(sp[1]) + sy), max(2, int(5 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            frame = apply_fast_bloom(frame, strength=0.40)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)

            # Sleek PIL Google Fonts RINGS LEFT counter pill (cleanly hidden once VictoryCelebration starts!)
            rem_rings = max(0, n_rings - stats["broken"])
            if escape_t is None:
                if rem_rings != pill_key:
                    pill_key = rem_rings
                    pb, pa = build_rings_counter_pill(rem_rings, accent_rgb)
                    pill_cache = (pb * pa, 1.0 - pa)
                ph_i, pw_i = pill_cache[0].shape[:2]
                px0 = CX - pw_i // 2
                py0 = 1310
                roi_p = frame[py0 : py0 + ph_i, px0 : px0 + pw_i]
                frame[py0 : py0 + ph_i, px0 : px0 + pw_i] = (roi_p.astype(np.float32) * pill_cache[1] + pill_cache[0]).astype(np.uint8)
            elif celebration is not None and win_sprite is not None:
                celebration.update_and_draw(
                    comp=frame,
                    wt=max(0.0, t_sec - escape_t),
                    dt=dt,
                    theme=theme,
                    win_sprite=win_sprite,
                    eyebrow=f"ALL {n_rings:,} RINGS SHATTERED",
                    winner_name="ESCAPED",
                    accent_rgb=accent_rgb,
                    ring_bgr=ring_bgr,
                    spot_y=790,
                    banner_y=1075,
                    eyebrow_prefix="",
                    headline_override=f"ESCAPED IN {escape_t:.1f}s!",
                )

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Satisfying Crystalline Rising Ring-Pass Arpeggio + Subtle Warm Bounce Knocks!
    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_note_t = -1.0
    last_brk_t = -1.0
    for ev_t, kind, freq, stk in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 1.35
        elif kind == "break":
            # Tight 26ms sparkle spacing lets rapid 150-ring corridor runs play like a silky crystal harp!
            if ev_t - last_brk_t < 0.026:
                continue
            last_brk_t = ev_t
            clip, gain = synth_ring_pass_chime(freq, streak=stk), 0.52
        else:
            if ev_t - last_note_t < 0.055:
                continue
            last_note_t = ev_t
            clip, gain = synth_marimba_note(freq, 0.28), 0.26
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"06_rings_{n_rings}_{pattern}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    dyn_title = f"Can 1 Ball Escape All {n_rings:,} Rotating Rings? #shorts"[:96]
    dyn_caption = (
        f"Wait until the final ring shatters — how many seconds did it take to break all {n_rings:,} rings? Comment below!\n\n"
        f"#shorts #satisfying #physics #simulation #oddlysatisfying"
    )
    write_video_meta(out_mp4, dyn_title, dyn_caption, {"rings": n_rings, "pattern": pattern, "theme": theme, "escape_sec": round(escape_t or duration, 1)})
    print(f"[06 Rotating Rings PRO v3 | {n_rings:,}r | {pattern} | {theme.upper()}] DONE ({duration:.1f}s, escape={escape_t:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
