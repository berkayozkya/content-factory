"""
Physics Format #5B (PRO): 100 Balls 0.001 deg Apart Inside a Resonant Neon Circle!
(content-factory/channels/physics/05b_chaos_circle_100.py)

Clean Minimal PRO HUD (Themes A 'obsidian' & C 'cyber'):
  - Zero top eyebrow pill, zero bottom 3-col telemetry box!
  - 100 rainbow-spectrum balls released under real gravity inside a huge glowing resonant circle,
    separated by just 0.001 degrees (0.01px)!
  - First ~10s: all 100 bounce as ONE SINGLE ORB!
  - 10-28s: Explode into hypnotic rainbow snake -> spiral -> butterfly -> DNA patterns with glowing silk trails!
  - 28-46s: Full luminous chaos symphony with cascading harmonic marimba/harp chimes & pulsing ring flashes!
  - 46s duration (within 40s-120s rule), 60 FPS NVENC.
"""
import argparse
import colorsys
import math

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
    synth_marimba_note,
    write_wav_and_mux,
)

CX, CY = W // 2, 900
ARENA_R = 450.0
BALL_R = 11.0
N_BALLS = 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("chaos_circle", args.theme)
    duration = 46.0
    n_frames = int(duration * FPS)

    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1="100 BALLS • 0.001° APART",
        title_l2="WAIT UNTIL THEY SPLIT!",
        footer_cta="AT WHAT SECOND DID CHAOS START? COMMENT!",
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    # 100 rainbow balls starting from the exact same upper-off-center point, 0.008px apart!
    start_x = CX + (135.0 if ep % 2 == 0 else -135.0)
    start_y = CY - 165.0
    balls = []
    for i in range(N_BALLS):
        frac = i / float(N_BALLS - 1)
        hue = (0.0 + frac * 0.94) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.94, 1.0)
        balls.append({
            "x": start_x + (i - N_BALLS * 0.5) * 0.0045,
            "y": start_y,
            "vx": 180.0 if ep % 2 == 0 else -180.0,
            "vy": 0.0,
            "col": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "px": None,
            "py": None,
        })

    trail = np.zeros((H, W, 3), dtype=np.float32)
    ring_flashes = []  # [angle_deg, life, max_life, bgr]
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    chime_i = 0

    gravity = 1040.0
    dt = 1.0 / FPS
    sub_steps = 5
    sub_dt = dt / sub_steps
    max_r = ARENA_R - BALL_R

    ring_bgr = (142, 255, 74) if theme == "cyber" else (255, 217, 56)
    raw_mp4 = WORK_DIR / f"f05b_circle_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)

    print(f"[05B 100 Balls 0.001deg Circle | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_s = f_i * dt
            trail *= 0.935

            for _ in range(sub_steps):
                for idx, b in enumerate(balls):
                    b["vy"] += gravity * sub_dt
                    b["x"] += b["vx"] * sub_dt
                    b["y"] += b["vy"] * sub_dt

                    dx = b["x"] - CX
                    dy = b["y"] - CY
                    d2 = dx * dx + dy * dy
                    if d2 > max_r * max_r:
                        d = math.sqrt(d2)
                        nx, ny = dx / d, dy / d
                        b["x"] = CX + nx * max_r
                        b["y"] = CY + ny * max_r
                        vn = b["vx"] * nx + b["vy"] * ny
                        if vn > 0:
                            # Exact energy-conserving elastic reflection inside circle!
                            b["vx"] -= 2.0 * vn * nx
                            b["vy"] -= 2.0 * vn * ny
                            if idx % 4 == 0:
                                sound_events.append((t_s, melody[chime_i % len(melody)]))
                                chime_i += 1
                                ang_d = math.degrees(math.atan2(ny, nx))
                                ring_flashes.append([ang_d, 0.28, 0.28, b["col"]])

            # Draw silky glowing trails for every ball
            for b in balls:
                ix, iy = int(b["x"]), int(b["y"])
                if b["px"] is not None:
                    cv2.line(trail, (b["px"], b["py"]), (ix, iy), b["col"], 2, cv2.LINE_AA)
                b["px"], b["py"] = ix, iy

            frame = cv2.add(bg_base, np.clip(trail * 0.65, 0, 255).astype(np.uint8))

            # Resonant neon circle + glowing impact arcs!
            cv2.circle(frame, (CX, CY), int(ARENA_R), ring_bgr, 5, cv2.LINE_AA)
            alive_fl = []
            for fl in ring_flashes:
                fl[1] -= dt
                if fl[1] > 0:
                    al = fl[1] / fl[2]
                    col_f = tuple(min(255, int(c * al + 90 * al)) for c in fl[3])
                    cv2.ellipse(frame, (CX, CY), (int(ARENA_R), int(ARENA_R)), 0, fl[0] - 12, fl[0] + 12, col_f, 9, cv2.LINE_AA)
                    alive_fl.append(fl)
            ring_flashes = alive_fl[-36:]

            # Balls (crisp glowing orbs)
            for b in balls:
                cv2.circle(frame, (int(b["x"]), int(b["y"])), int(BALL_R), b["col"], -1, cv2.LINE_AA)
                cv2.circle(frame, (int(b["x"]), int(b["y"])), int(BALL_R), (255, 255, 255), 1, cv2.LINE_AA)

            frame = apply_fast_bloom(frame, strength=0.42)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Lush musical cascade audio!
    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_t = -1.0
    for ev_t, freq in sound_events:
        if ev_t - last_t < 0.042:
            continue
        last_t = ev_t
        note = synth_marimba_note(freq, dur=0.55)
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(note))
        if s0 < len(audio):
            audio[s0:s1] += note[: s1 - s0] * 0.42

    out_mp4 = OUTPUT_DIR / f"05b_chaos_circle100_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[05B 100 Balls 0.001deg Circle | {theme.upper()}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
