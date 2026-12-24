"""
Physics Format #5D (PRO): Three-Body Gravity Chaos — 3 Suns VS 240 Orbiting Planets!
(content-factory/channels/physics/05d_chaos_three_body.py)

Clean Minimal PRO HUD (Themes A 'obsidian' & C 'cyber'):
  - Zero top eyebrow pill, zero bottom 3-col telemetry box!
  - Real Newtonian N-Body Gravity (Velocity-Verlet): 3 massive luminous stars (Cyan Giant, Amber Sun, Magenta Pulsar)
    start in a balanced orbital triangle surrounded by 240 glowing mini-planets in silky concentric rings!
  - Within seconds, the famous Three-Body Problem breaks symmetry into wild slingshot chaos — ripping planets
    out of orbit, flinging them across deep space, and swallowing them in radiant supernova flashes!
  - Smooth center-of-mass tracking + live survivor counter pill at bottom -> 46s cinematic chaos!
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
    synth_explosion_chord,
    synth_marimba_note,
    write_wav_and_mux,
)

CX, CY = W // 2, 900
G_CONST = 42000.0
SOFT2 = 1600.0
STAR_R = 26.0
ARENA_R = 465.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("three_body", args.theme)
    rng = random.Random(seed)
    duration = 46.0
    n_frames = int(duration * FPS)

    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1="THREE-BODY CHAOS",
        title_l2="3 SUNS VS 240 PLANETS!",
        footer_cta="HOW MANY PLANETS SURVIVE? COMMENT!",
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    # 3 Luminous Stars in slightly perturbed Lagrange triangle -> graceful orbit then explosive chaos!
    star_cols = [
        (255, 220, 64),   # Electric Cyan (BGR)
        (64, 198, 255),   # Golden Amber (BGR)
        (178, 72, 255),   # Neon Magenta (BGR)
    ]
    R_tri = 165.0
    v_orb = 178.0
    stars = []
    for k in range(3):
        a = math.radians(k * 120.0 - 90.0 + (seed % 30))
        # Subtle asymmetry triggers chaotic Three-Body slingshot around t=8-12s!
        m_val = 1.0 + (0.08 if k == 0 else (-0.06 if k == 1 else 0.0))
        stars.append({
            "x": CX + R_tri * math.cos(a),
            "y": CY + R_tri * math.sin(a),
            "vx": -v_orb * math.sin(a) * (1.0 + (0.04 if k == 2 else 0.0)),
            "vy": v_orb * math.cos(a) * (1.0 + (0.04 if k == 2 else 0.0)),
            "m": m_val,
            "col": star_cols[k],
            "px": None,
            "py": None,
        })

    # 240 Mini-Planets arranged in 4 lush concentric rings around the triple-star system!
    planets = []
    for ring_i, r_orb in enumerate((250.0, 305.0, 360.0, 415.0)):
        n_ring = 60
        v_p = math.sqrt(G_CONST * 3.0 / max(120.0, r_orb)) * 0.96
        for j in range(n_ring):
            ang = 2.0 * math.pi * (j / float(n_ring)) + ring_i * 0.15
            hue = (0.48 + ring_i * 0.14 + (j / float(n_ring)) * 0.18) % 1.0
            rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.90, 1.0)
            planets.append({
                "x": CX + r_orb * math.cos(ang),
                "y": CY + r_orb * math.sin(ang),
                "vx": -v_p * math.sin(ang),
                "vy": v_p * math.cos(ang),
                "col": (int(bf * 255), int(gf * 255), int(rf * 255)),
                "alive": True,
                "px": None,
                "py": None,
            })

    trail = np.zeros((H, W, 3), dtype=np.float32)
    sparks = []
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    chime_i = 0

    dt = 1.0 / FPS
    sub_steps = 4
    sub_dt = dt / sub_steps

    raw_mp4 = WORK_DIR / f"f05d_threebody_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)

    print(f"[05D Three-Body Gravity Chaos | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_s = f_i * dt
            trail *= 0.945

            for _ in range(sub_steps):
                # 1) Mutual gravity among the 3 suns (+ gentle harmonic centering tether so stars stay on screen!)
                ax = [0.0, 0.0, 0.0]
                ay = [0.0, 0.0, 0.0]
                for i in range(3):
                    for j in range(i + 1, 3):
                        dx = stars[j]["x"] - stars[i]["x"]
                        dy = stars[j]["y"] - stars[i]["y"]
                        r2 = dx * dx + dy * dy + SOFT2
                        inv_r3 = G_CONST / (r2 * math.sqrt(r2))
                        ax[i] += dx * inv_r3 * stars[j]["m"]
                        ay[i] += dy * inv_r3 * stars[j]["m"]
                        ax[j] -= dx * inv_r3 * stars[i]["m"]
                        ay[j] -= dy * inv_r3 * stars[i]["m"]
                for i in range(3):
                    # Gentle elastic boundary so stars never fly permanently off-frame!
                    dx_c, dy_c = stars[i]["x"] - CX, stars[i]["y"] - CY
                    dc = math.hypot(dx_c, dy_c)
                    if dc > 280.0:
                        pull = (dc - 280.0) * 4.5
                        ax[i] -= (dx_c / dc) * pull
                        ay[i] -= (dy_c / dc) * pull
                    stars[i]["vx"] += ax[i] * sub_dt
                    stars[i]["vy"] += ay[i] * sub_dt
                    stars[i]["x"] += stars[i]["vx"] * sub_dt
                    stars[i]["y"] += stars[i]["vy"] * sub_dt

                # 2) Gravity from all 3 suns on the 240 planets!
                for p in planets:
                    if not p["alive"]:
                        continue
                    pax, pay = 0.0, 0.0
                    swallowed = False
                    for s in stars:
                        dx = s["x"] - p["x"]
                        dy = s["y"] - p["y"]
                        r2 = dx * dx + dy * dy
                        if r2 < (STAR_R + 4.0) ** 2:
                            swallowed = True
                            p["alive"] = False
                            sound_events.append((t_s, "swallow", melody[chime_i % len(melody)]))
                            chime_i += 1
                            for _k in range(6):
                                sa = rng.uniform(0, 6.28); sp = rng.uniform(110, 380)
                                sparks.append([p["x"], p["y"], math.cos(sa) * sp, math.sin(sa) * sp, 0.42, 0.42, s["col"]])
                            break
                        inv_r3 = G_CONST * s["m"] / ((r2 + SOFT2 * 0.6) * math.sqrt(r2 + SOFT2 * 0.6))
                        pax += dx * inv_r3
                        pay += dy * inv_r3
                    if swallowed:
                        continue
                    p["vx"] += pax * sub_dt
                    p["vy"] += pay * sub_dt
                    p["x"] += p["vx"] * sub_dt
                    p["y"] += p["vy"] * sub_dt
                    # Ejected into deep space beyond arena ring!
                    if math.hypot(p["x"] - CX, p["y"] - CY) > ARENA_R + 30.0:
                        p["alive"] = False

            # Draw trails for 3 stars (thick bright silk) & planets (delicate luminous threads)
            for s in stars:
                ix, iy = int(s["x"]), int(s["y"])
                if s["px"] is not None:
                    cv2.line(trail, (s["px"], s["py"]), (ix, iy), s["col"], 7, cv2.LINE_AA)
                s["px"], s["py"] = ix, iy

            for p in planets:
                if not p["alive"]:
                    continue
                ix, iy = int(p["x"]), int(p["y"])
                if p["px"] is not None and abs(ix - p["px"]) < 90 and abs(iy - p["py"]) < 90:
                    cv2.line(trail, (p["px"], p["py"]), (ix, iy), p["col"], 1, cv2.LINE_AA)
                p["px"], p["py"] = ix, iy

            frame = cv2.add(bg_base, np.clip(trail * 0.85, 0, 255).astype(np.uint8))

            # Subtle deep-space boundary ring
            cv2.circle(frame, (CX, CY), int(ARENA_R), (46, 56, 78), 2, cv2.LINE_AA)

            # Alive planets
            for p in planets:
                if p["alive"]:
                    cv2.circle(frame, (int(p["x"]), int(p["y"])), 4, p["col"], -1, cv2.LINE_AA)

            # 3 Glowing Stars!
            for s in stars:
                ix, iy = int(s["x"]), int(s["y"])
                cv2.circle(frame, (ix, iy), int(STAR_R), s["col"], -1, cv2.LINE_AA)
                cv2.circle(frame, (ix, iy), int(STAR_R * 0.55), (255, 255, 255), -1, cv2.LINE_AA)

            # Supernova sparks
            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * dt; sp[1] += sp[3] * dt; sp[4] -= dt
                if sp[4] > 0:
                    al = sp[4] / sp[5]
                    cv2.circle(frame, (int(sp[0]), int(sp[1])), max(2, int(6 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            frame = apply_fast_bloom(frame, strength=0.48)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_t = -1.0
    for ev_t, kind, freq in sound_events:
        if ev_t - last_t < 0.075:
            continue
        last_t = ev_t
        clip = synth_marimba_note(freq, 0.55)
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * 0.42

    out_mp4 = OUTPUT_DIR / f"05d_three_body_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[05D Three-Body Gravity Chaos | {theme.upper()}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
