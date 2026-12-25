"""
Physics Format #6 (PRO v2): 30-40 Rotating Rings Escape — Single Ball, 100% Organic 480 Hz Physics!
(content-factory/channels/physics/06_rotating_rings_pro.py)

Locked to User Specs (Themes A 'obsidian' & C 'cyber'):
  - Clean Minimal PRO HUD: NO top eyebrow pill, NO bottom 3-col telemetry card!
    Bold 2-line title + massive 30-40 ring neon arena + standout bottom comment CTA!
  - LOTS of concentric neon rings (30 / 35 / 40 rings — auto-rotated per episode!)
  - SINGLE glowing comet ball with lush silky trail & cascading musical harp/marimba chimes!
  - 4 Hypnotic Ring Choreographies (--pattern alternating | spiral_wave | harmonic | random)
  - 100% REAL organic physics (ZERO fake gap-widening cheat!) at 480 Hz (8 substeps/frame),
    pre-selected via bit-for-bit deterministic dry-run to shatter ALL rings cleanly in 42-78s!
"""
import argparse
import colorsys
import math
import random
from typing import List, Optional, Tuple

import cv2
import numpy as np

from physics_core import (
    FPS,
    H,
    MELODIES,
    OUTPUT_DIR,
    SR,
    W,
    WORK_DIR,
    apply_fast_bloom,
    build_theme_backdrop,
    build_theme_hud_overlay,
    next_episode,
    open_nvenc_pipe,
    stamp_center_banner,
    synth_explosion_chord,
    synth_marimba_note,
    synth_victory_fanfare,
    write_video_meta,
    write_wav_and_mux,
)

CX, CY = W // 2, 775
R_INNER = 68.0
R_OUTER = 415.0
BALL_R = 13.5
GRAVITY = 980.0

PATTERNS = ["spiral_lock", "spiral_tight", "spiral_wide"]
RING_COUNTS = [32, 36, 40]

CTA_LIST = [
    "HOW MANY SECONDS TO ESCAPE ALL {N} RINGS? COMMENT!",
    "WAIT FOR THE FINAL RING SHATTER!",
    "CAN ONE BALL REALLY BREAK ALL {N} RINGS?",
    "WATCH THE LAST 3 RINGS — PURE TENSION!",
]


def angle_in_gap(angle_deg: float, gap_center_deg: float, gap_half_deg: float) -> bool:
    diff = (angle_deg - gap_center_deg + 180.0) % 360.0 - 180.0
    return abs(diff) <= gap_half_deg


def build_rings(n_rings: int, pattern: str, theme: str, rng: random.Random) -> List[dict]:
    """
    Builds 32-40 tightly-packed concentric neon rings with 100% ORDERED, ZERO-CHAOS
    hypnotic choreographies that NEVER scramble into visual noise!
    """
    rings = []
    step_r = (R_OUTER - R_INNER) / float(max(1, n_rings - 1))
    base_ang = rng.uniform(0.0, 360.0)
    spin_dir = 1.0 if rng.random() < 0.5 else -1.0

    for i in range(n_rings):
        r = R_INNER + i * step_r
        frac = i / float(max(1, n_rings - 1))

        if theme == "cyber":
            hue = (0.26 + frac * 0.44) % 1.0
        else:
            hue = (0.50 + frac * 0.50) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.92, 1.0)

        gap_half = 28.0 - frac * 9.5  # crisp ordered gap opening (28 deg inside -> 18.5 deg outside)

        if pattern == "spiral_tight":
            # Tighter locked galaxy spiral (9.5 deg step) — 100% constant speed, zero chaos!
            angle = (base_ang + i * 9.5 * spin_dir) % 360.0
            speed = 54.0 * spin_dir
        elif pattern == "spiral_wide":
            # Sweeping wide galaxy spiral (5.5 deg step) — 100% constant speed, zero chaos!
            angle = (base_ang + i * 5.5 * spin_dir) % 360.0
            speed = 56.0 * spin_dir
        else:  # spiral_lock (locked user favorite!)
            # Classic locked galaxy spiral (7.5 deg step) — 100% constant speed, zero chaos!
            angle = (base_ang + i * 7.5 * spin_dir) % 360.0
            speed = 54.0 * spin_dir
        wave_amp, wave_freq, wave_phase = 0.0, 0.0, 0.0

        rings.append({
            "r": r,
            "base_angle": angle,
            "angle": angle,
            "speed": speed,
            "wave_amp": wave_amp,
            "wave_freq": wave_freq,
            "wave_phase": wave_phase,
            "gap_half": gap_half,
            "color": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "alive": True,
        })
    return rings


def simulate_step(
    ball: dict, rings: List[dict], t_sec: float, sub_dt: float, rng: random.Random,
    sound_events=None, melody=None, sparks=None, vfx_rng=None, stats=None,
):
    for rg in rings:
        if rg["alive"]:
            if rg["wave_amp"] > 0.0:
                rg["angle"] = (
                    rg["base_angle"]
                    + rg["speed"] * t_sec
                    + rg["wave_amp"] * math.sin(rg["wave_freq"] * t_sec - rg["wave_phase"])
                ) % 360.0
            else:
                rg["angle"] = (rg["angle"] + rg["speed"] * sub_dt) % 360.0

    ball["vy"] += GRAVITY * sub_dt
    ball["x"] += ball["vx"] * sub_dt
    ball["y"] += ball["vy"] * sub_dt

    dx = ball["x"] - CX
    dy = ball["y"] - CY
    dist = math.hypot(dx, dy)
    ang_deg = math.degrees(math.atan2(dy, dx)) % 360.0

    active = next((rg for rg in rings if rg["alive"]), None)
    if active is not None:
        limit_r = active["r"] - BALL_R
        if dist >= limit_r and dist > 1e-6:
            if angle_in_gap(ang_deg, active["angle"], active["gap_half"]):
                # Ball slipped organically through the spinning door!
                if dist >= active["r"] - BALL_R * 0.25:
                    active["alive"] = False
                    if stats is not None:
                        stats["broken"] += 1
                        stats["shake"] = min(15.0, stats["shake"] + 9.0)
                    is_last = all(not rg["alive"] for rg in rings)
                    if sound_events is not None and melody is not None and stats is not None:
                        freq = melody[(stats["bounces"] + 2) % len(melody)] * 1.5
                        sound_events.append((t_sec, "win" if is_last else "break", freq))
                    if sparks is not None and vfx_rng is not None:
                        step_deg = 10 if active["r"] < 260 else 7
                        for deg in range(0, 360, step_deg):
                            rad = math.radians(deg)
                            sp = vfx_rng.uniform(140, 560)
                            sparks.append([
                                CX + math.cos(rad) * active["r"],
                                CY + math.sin(rad) * active["r"],
                                math.cos(rad) * sp, math.sin(rad) * sp - 90.0,
                                0.72, 0.72, active["color"],
                            ])
            else:
                # Crisp elastic ring bounce with natural angular energy sustain!
                nx, ny = dx / dist, dy / dist
                ball["x"] = CX + nx * limit_r
                ball["y"] = CY + ny * limit_r
                dot = ball["vx"] * nx + ball["vy"] * ny
                if dot > 0:
                    # Clean escalating speed boost (+2% speed every bounce -> viral BouncyBall tension!)
                    tx, ty = -ny, nx
                    ring_tan_v = math.radians(active["speed"]) * active["r"] * 0.03
                    ball["vx"] = (ball["vx"] - 2.0 * dot * nx) * 1.02 + tx * ring_tan_v
                    ball["vy"] = (ball["vy"] - 2.0 * dot * ny) * 1.02 + ty * ring_tan_v
                    spd = math.hypot(ball["vx"], ball["vy"])
                    max_spd = 1380.0
                    min_spd = 780.0
                    if spd > max_spd:
                        ball["vx"] *= max_spd / spd
                        ball["vy"] *= max_spd / spd
                    elif spd < min_spd:
                        ball["vx"] *= min_spd / max(1.0, spd)
                        ball["vy"] *= min_spd / max(1.0, spd)
                    if stats is not None:
                        if sound_events is not None and melody is not None:
                            sound_events.append((t_sec, "note", melody[stats["bounces"] % len(melody)]))
                        stats["bounces"] += 1
                    ball["hue"] = (ball["hue"] + 0.025) % 1.0
                    if sparks is not None and vfx_rng is not None:
                        ix, iy = CX + nx * active["r"], CY + ny * active["r"]
                        for _s in range(7):
                            a_s = math.atan2(-ny, -nx) + vfx_rng.uniform(-1.0, 1.0)
                            sp = vfx_rng.uniform(140, 440)
                            sparks.append([ix, iy, math.cos(a_s) * sp, math.sin(a_s) * sp, 0.34, 0.34, active["color"]])
    else:
        # Escaped all rings -> bounce freely inside outer screen walls during victory hold!
        if ball["x"] < 55 or ball["x"] > W - 55:
            ball["vx"] = -ball["vx"]
            ball["x"] = max(55.0, min(W - 55.0, ball["x"]))
        if ball["y"] < 330 or ball["y"] > 1470:
            ball["vy"] = -ball["vy"]
            ball["y"] = max(330.0, min(1470.0, ball["y"]))


def dry_run_escape_time(seed: int, n_rings: int, pattern: str, theme: str, max_sec: float = 82.0) -> Optional[float]:
    rng = random.Random(seed)
    rings = build_rings(n_rings, pattern, theme, rng)
    ball = {
        "x": CX + rng.uniform(-16.0, 16.0),
        "y": CY - rng.uniform(10.0, 26.0),
        "vx": rng.choice([-1.0, 1.0]) * rng.uniform(340.0, 490.0),
        "vy": -rng.uniform(180.0, 320.0),
        "hue": 0.35 if theme == "cyber" else 0.55,
    }
    stats = {"broken": 0, "bounces": 0, "shake": 0.0}
    dt = 1.0 / FPS
    sub_steps = 8
    sub_dt = dt / sub_steps
    for f_i in range(int(max_sec * FPS)):
        t_sec = f_i * dt
        for _ in range(sub_steps):
            simulate_step(ball, rings, t_sec, sub_dt, rng, stats=stats)
        if stats["broken"] >= n_rings:
            return t_sec
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--rings", type=int, default=0, help="Ring count (0 = auto 32/36/40)")
    parser.add_argument("--pattern", choices=PATTERNS + ["random"], default="random")
    args, _ = parser.parse_known_args()

    ep, base_seed, ts, theme = next_episode("rotating_rings_en", args.theme)
    n_rings = args.rings if args.rings >= 12 else RING_COUNTS[ep % len(RING_COUNTS)]
    pattern = args.pattern if args.pattern in PATTERNS else PATTERNS[ep % len(PATTERNS)]

    # Pre-select 100% organic escape seed finishing in crisp viral 22..38s window!
    sim_seed, pred_fin = base_seed, None
    for off in range(80):
        tf = dry_run_escape_time(base_seed + off, n_rings, pattern, theme, max_sec=44.0)
        if tf is not None and 22.0 <= tf <= 38.0:
            sim_seed, pred_fin = base_seed + off, tf
            break
    if pred_fin is None:
        for off in range(80):
            tf = dry_run_escape_time(base_seed + off, n_rings, pattern, theme, max_sec=76.0)
            if tf is not None and 18.0 <= tf <= 72.0:
                sim_seed, pred_fin = base_seed + off, tf
                break
    assert pred_fin is not None, f"No organic escape seed found for rings={n_rings}, pattern={pattern}"

    hold_end = 3.2
    duration = round(pred_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    # Bit-for-bit deterministic replay of sim_seed!
    rng = random.Random(sim_seed)
    vfx_rng = random.Random(sim_seed + 777)
    rings = build_rings(n_rings, pattern, theme, rng)
    ball = {
        "x": CX + rng.uniform(-16.0, 16.0),
        "y": CY - rng.uniform(10.0, 26.0),
        "vx": rng.choice([-1.0, 1.0]) * rng.uniform(340.0, 490.0),
        "vy": -rng.uniform(180.0, 320.0),
        "hue": 0.35 if theme == "cyber" else 0.55,
    }

    cta_txt = CTA_LIST[ep % len(CTA_LIST)].replace("{N}", str(n_rings))
    bg_base = build_theme_backdrop(theme, seed=base_seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1=f"{n_rings} SPEED-UP RINGS",
        title_l2="EVERY BOUNCE = +2% SPEED!",
        footer_cta=cta_txt,
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
    trail = []
    sparks = []
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    stats = {"broken": 0, "bounces": 0, "shake": 0.0}
    escape_t = None

    raw_mp4 = WORK_DIR / f"f06_v2_{n_rings}r_{pattern}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS
    sub_steps = 8
    sub_dt = dt / sub_steps
    ring_thick = 5 if n_rings <= 34 else 4

    print(f"[06 Rotating Rings PRO v2 | {n_rings} rings | {pattern} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, escape at ~{pred_fin:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt

            for _ in range(sub_steps):
                simulate_step(ball, rings, t_sec, sub_dt, rng, sound_events, melody, sparks, vfx_rng, stats)
                if escape_t is None and stats["broken"] >= n_rings:
                    escape_t = t_sec

            frame = bg_base.copy()
            sh = stats["shake"]
            sx = int(vfx_rng.uniform(-sh, sh)) if sh > 0.5 else 0
            sy = int(vfx_rng.uniform(-sh, sh)) if sh > 0.5 else 0
            stats["shake"] = max(0.0, sh - 52.0 * dt)

            # Draw all remaining concentric neon rings + bright white gap-edge pearls on the active innermost ring!
            first_alive_drawn = False
            for rg in rings:
                if not rg["alive"]:
                    continue
                ri = int(round(rg["r"]))
                a1 = rg["angle"] + rg["gap_half"]
                a2 = rg["angle"] + 360.0 - rg["gap_half"]
                thick = ring_thick + 2 if not first_alive_drawn else ring_thick
                cv2.ellipse(frame, (CX + sx, CY + sy), (ri, ri), 0, a1, a2, rg["color"], thick, cv2.LINE_AA)
                if not first_alive_drawn:
                    first_alive_drawn = True
                    # Bright luminous door-edge markers so viewer's eye locks onto the active escape gap!
                    for edge_a in (a1, a2):
                        rad = math.radians(edge_a)
                        ex = int(CX + sx + math.cos(rad) * ri)
                        ey = int(CY + sy + math.sin(rad) * ri)
                        cv2.circle(frame, (ex, ey), 5, (255, 255, 255), -1, cv2.LINE_AA)

            # Silky glowing comet trail for the single ball!
            rf, gf, bf = colorsys.hsv_to_rgb(ball["hue"], 0.90, 1.0)
            bcol = (int(bf * 255), int(gf * 255), int(rf * 255))
            trail.append((int(ball["x"]), int(ball["y"]), bcol))
            if len(trail) > 32:
                trail.pop(0)
            for ti, (tx, ty, tc) in enumerate(trail):
                frac = (ti + 1) / float(len(trail))
                cv2.circle(frame, (tx + sx, ty + sy), max(2, int(BALL_R * frac * 0.85)), tuple(int(c * frac * 0.58) for c in tc), -1, cv2.LINE_AA)

            cv2.circle(frame, (int(ball["x"]) + sx, int(ball["y"]) + sy), int(round(BALL_R)), bcol, -1, cv2.LINE_AA)
            cv2.circle(frame, (int(ball["x"]) + sx, int(ball["y"]) + sy), int(round(BALL_R)), (255, 255, 255), 3, cv2.LINE_AA)

            # Ring shatter sparks!
            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[3] += 540.0 * dt
                sp[4] -= dt
                if sp[4] > 0:
                    al = sp[4] / sp[5]
                    cv2.circle(frame, (int(sp[0]) + sx, int(sp[1]) + sy), max(2, int(6 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            frame = apply_fast_bloom(frame, strength=0.42)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)

            # Live remaining rings countdown right inside Safe Zone (86.4M BouncyBall anchor!)
            rem_rings = max(0, n_rings - stats["broken"])
            cnt_txt = f"RINGS LEFT: {rem_rings}" if rem_rings > 0 else "ESCAPED!"
            ts_sz, _ = cv2.getTextSize(cnt_txt, cv2.FONT_HERSHEY_DUPLEX, 0.95, 2)
            cv2.rectangle(frame, (CX - ts_sz[0] // 2 - 22, 1212), (CX + ts_sz[0] // 2 + 22, 1266), (14, 22, 38), -1)
            cv2.rectangle(frame, (CX - ts_sz[0] // 2 - 22, 1212), (CX + ts_sz[0] // 2 + 22, 1266), (255, 215, 70), 2)
            cv2.putText(frame, cnt_txt, (CX - ts_sz[0] // 2, 1250), cv2.FONT_HERSHEY_DUPLEX, 0.95, (255, 255, 255), 2, cv2.LINE_AA)

            if escape_t is not None:
                stamp_center_banner(frame, theme, f"ALL {n_rings} RINGS SHATTERED", "ESCAPED!", accent_rgb, cy=775)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Musical marimba + harmonic ring-shatter chord audio!
    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_note_t = -1.0
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 0.95
        elif kind == "break":
            clip, gain = synth_explosion_chord(freq, 0.58), 0.72
        else:
            if ev_t - last_note_t < 0.042:
                continue
            last_note_t = ev_t
            clip, gain = synth_marimba_note(freq, 0.45), 0.42
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"06_rings_{n_rings}_{pattern}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    dyn_title = f"Can 1 Ball Escape All {n_rings} Spiral Rings? #shorts"[:96]
    dyn_caption = (
        f"Wait for the final ring shatter — how many seconds did it take? Comment your guess!\n\n"
        f"#shorts #satisfying #physics #simulation #oddlysatisfying"
    )
    write_video_meta(out_mp4, dyn_title, dyn_caption, {"rings": n_rings, "pattern": pattern, "theme": theme})
    print(f"[06 Rotating Rings PRO v2 | {n_rings}r | {pattern} | {theme.upper()}] DONE ({duration:.1f}s, escape={escape_t:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
