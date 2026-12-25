"""
Physics Format #7 (PRO Viral Loop): 7.0-Second Mathematical Seamless ASMR Perpetual-Motion Loop!
(content-factory/channels/physics/07_perfect_loop_asmr.py)

Inspired by 143M-view @TreeDPlayground 5-7s seamless loop physics Shorts:
  - ZERO text clutter, ZERO UI noise — pure hypnotic studio-lit 60 FPS geometry!
  - Exact mathematical periodicity: Frame 420 == Frame 0 to 1e-12 precision (seamless infinite rewatch -> >200% retention!)
  - 14 phase-locked luminous harmonic orbs orbiting concentric crystalline tracks with glowing comet trails,
    converging into stunning geometric stars / spirals / waves and triggering pure pentatonic kalimba chimes on every apex!
"""
import argparse
import colorsys
import math
import random

import cv2
import numpy as np

from physics_core import (
    FPS,
    H,
    OUTPUT_DIR,
    SR,
    W,
    WORK_DIR,
    apply_fast_bloom,
    build_theme_backdrop,
    next_episode,
    open_nvenc_pipe,
    synth_marimba_note,
    write_video_meta,
    write_wav_and_mux,
)

# Pentatonic harmonic scale (C4..C6)
PENTATONIC = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25, 783.99, 880.00, 1046.50, 1174.66, 1318.51, 1567.98]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("perfect_loop_asmr", args.theme)
    duration = 7.0
    n_frames = int(round(duration * FPS))  # Exact 420 frames!
    n_orbs = 14
    cx, cy = W // 2, 790
    r_min, r_max = 88.0, 412.0

    bg_base = build_theme_backdrop(theme, seed=seed)
    # Pre-draw subtle concentric tracks & vertical chime trigger line
    for i in range(n_orbs):
        frac = i / float(n_orbs - 1)
        ri = int(r_min + frac * (r_max - r_min))
        cv2.circle(bg_base, (cx, cy), ri, (42, 48, 66) if theme != "cyber" else (24, 58, 44), 2, cv2.LINE_AA)
    cv2.line(bg_base, (cx, cy - int(r_max) - 24), (cx, cy + int(r_max) + 24), (72, 86, 118), 2, cv2.LINE_AA)

    # Integer cycles in 7.0s -> mathematically 100% seamless loop at t=0 and t=7.0s!
    base_cycles = 3 + (ep % 2)
    orbs = []
    for i in range(n_orbs):
        frac = i / float(n_orbs - 1)
        hue = (0.52 + frac * 0.48) % 1.0 if theme != "cyber" else (0.28 + frac * 0.42) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.88, 1.0)
        orbs.append({
            "r": r_min + frac * (r_max - r_min),
            "cycles": base_cycles + i,  # exact integer revolutions per loop -> forms stars, polygons & waves!
            "bgr": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "freq": PENTATONIC[i % len(PENTATONIC)],
            "flash": 0.0,
        })

    # Pre-compute seamless sound events (every time an orb crosses top apex angle = -pi/2!)
    sound_events = []
    for o in orbs:
        c = o["cycles"]
        for k in range(c):
            t_hit = (k / float(c)) * duration
            sound_events.append((t_hit, o["freq"]))

    raw_mp4 = WORK_DIR / f"f07_loop_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    print(f"[07 Perfect Loop ASMR | {theme.upper()}] Rendering exact 7.0s seamless 60 FPS loop Ep #{ep}...")
    try:
        for f_i in range(n_frames):
            u = f_i / float(n_frames)  # 0.0 -> (419/420) -> wraps seamlessly to 0.0!
            frame = bg_base.copy()

            # Draw subtle harmonic chord connector lines between consecutive orbs!
            pts = []
            for o in orbs:
                ang = -math.pi * 0.5 + 2.0 * math.pi * o["cycles"] * u
                ox = cx + math.cos(ang) * o["r"]
                oy = cy + math.sin(ang) * o["r"]
                pts.append((int(ox), int(oy), o["bgr"]))
            for i in range(len(pts) - 1):
                cv2.line(frame, (pts[i][0], pts[i][1]), (pts[i + 1][0], pts[i + 1][1]), (95, 118, 155), 2, cv2.LINE_AA)

            # Draw silky analytical trails (100% seamless even at frame 0!)
            for o in orbs:
                c = o["cycles"]
                # Analytical trail behind current phase
                for ti in range(18, 0, -1):
                    du = (u - ti * 0.0022) % 1.0
                    ta = -math.pi * 0.5 + 2.0 * math.pi * c * du
                    tx = int(cx + math.cos(ta) * o["r"])
                    ty = int(cy + math.sin(ta) * o["r"])
                    al = (1.0 - ti / 19.0) ** 1.6
                    cv2.circle(frame, (tx, ty), max(2, int(11 * al)), tuple(int(v * al * 0.65) for v in o["bgr"]), -1, cv2.LINE_AA)

                ang = -math.pi * 0.5 + 2.0 * math.pi * c * u
                ox = int(cx + math.cos(ang) * o["r"])
                oy = int(cy + math.sin(ang) * o["r"])
                # Apex pulse ring when crossing top vertical axis!
                phase_mod = (c * u) % 1.0
                if phase_mod < 0.09:
                    pf = 1.0 - (phase_mod / 0.09)
                    cv2.circle(frame, (ox, oy), int(15 + (1.0 - pf) * 26), tuple(int(v * pf) for v in o["bgr"]), 3, cv2.LINE_AA)

                cv2.circle(frame, (ox, oy), 14, o["bgr"], -1, cv2.LINE_AA)
                cv2.circle(frame, (ox, oy), 14, (255, 255, 255), 2, cv2.LINE_AA)

            frame = apply_fast_bloom(frame, strength=0.45)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Seamless wrap-around kalimba audio (tail wraps cleanly back into t=0!)
    n_samp = int(round(duration * SR))
    audio = np.zeros(n_samp, dtype=np.float64)
    for ev_t, freq in sound_events:
        clip = synth_marimba_note(freq, dur=0.48) * 0.34
        s0 = int(ev_t * SR) % n_samp
        for k in range(len(clip)):
            audio[(s0 + k) % n_samp] += clip[k]

    out_mp4 = OUTPUT_DIR / f"07_perfect_loop_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    dyn_title = "Watch Until They Perfectly Sync (7s Loop) #shorts"
    dyn_caption = (
        "How many times did you watch before noticing the loop?\n\n"
        "#shorts #satisfying #asmr #physics #oddlysatisfying"
    )
    write_video_meta(out_mp4, dyn_title, dyn_caption, {"format": "perfect_loop", "theme": theme})
    print(f"[07 Perfect Loop ASMR | {theme.upper()}] DONE (7.0s seamless!) -> {out_mp4}")


if __name__ == "__main__":
    main()
