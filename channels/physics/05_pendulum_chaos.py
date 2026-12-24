"""
Physics Format #5 (PRO): Chaos Double Pendulum & Butterfly Effect (18 Pendulums — 0.002° Apart!)
Supports locked-in PRO Themes: --theme obsidian (Theme A) | cyber (Theme C) | auto
Global English | 60 FPS | RK4 Differential Equations + Neon Silk Trails + Zero cv2.putText
"""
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
    parse_theme_arg,
    stamp_telemetry_3col,
    synth_marimba_note,
    write_wav_and_mux,
)


def deriv(state, g=9.81, L1=1.0, L2=1.0, m1=1.0, m2=1.0):
    t1, w1, t2, w2 = state
    d = t1 - t2
    sin_d, cos_d = math.sin(d), math.cos(d)
    den1 = (2 * m1 + m2 - m2 * math.cos(2 * d))
    a1 = (
        -g * (2 * m1 + m2) * math.sin(t1)
        - m2 * g * math.sin(t1 - 2 * t2)
        - 2 * sin_d * m2 * (w2 * w2 * L2 + w1 * w1 * L1 * cos_d)
    ) / (L1 * den1)
    a2 = (
        2 * sin_d * (w1 * w1 * L1 * (m1 + m2) + g * (m1 + m2) * math.cos(t1) + w2 * w2 * L2 * m2 * cos_d)
    ) / (L2 * den1)
    return (w1, a1, w2, a2)


def rk4_step(state, dt):
    k1 = deriv(state)
    s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(4))
    k2 = deriv(s2)
    s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(4))
    k3 = deriv(s3)
    s4 = tuple(state[i] + dt * k3[i] for i in range(4))
    k4 = deriv(s4)
    return tuple(state[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4))


def main():
    theme_arg = parse_theme_arg("auto")
    ep, seed, ts, theme = next_episode("pendulum_chaos", theme_arg)
    duration = 24.0
    n_frames = int(duration * FPS)
    cx, cy = W // 2, 895
    arm_px = 230.0

    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow=f"CHAOS THEORY  •  EP #{ep:02d}",
        title_l1="BUTTERFLY EFFECT",
        title_l2="18 PENDULUMS • 0.002° APART",
        footer_cta="WAIT FOR THE EXACT MOMENT THEY SPLIT",
    )
    inv_hud_a = 1.0 - hud_a

    n_p = 18
    base_ang1 = math.radians(134.0 + (ep % 5) * 5.0)
    base_ang2 = math.radians(146.0 - (ep % 4) * 5.0)
    pendulums = []
    for i in range(n_p):
        frac = i / float(n_p)
        if theme == "cyber":
            hue = (0.28 + frac * 0.42) % 1.0
        else:
            hue = (0.48 + frac * 0.56) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.92, 1.0)
        col = (int(bf * 255), int(gf * 255), int(rf * 255))
        pendulums.append({
            "state": (base_ang1 + i * math.radians(0.002), 0.0, base_ang2 + i * math.radians(0.002), 0.0),
            "color": col,
            "prev_x": None,
            "prev_y": None,
            "last_sign": 1,
        })

    trail_canvas = np.zeros((H, W, 3), dtype=np.float32)
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    chime_i = 0

    raw_mp4 = WORK_DIR / f"f05_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS
    sim_speed = 1.52

    print(f"[05 Chaos Double Pendulum | {theme.upper()}] Rendering 60 FPS Episode #{ep}...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt
            trail_canvas *= 0.964

            sub_dt = (dt * sim_speed) / 4.0
            for p_idx, p in enumerate(pendulums):
                st = p["state"]
                for _ in range(4):
                    st = rk4_step(st, sub_dt)
                p["state"] = st

                t1, _, t2, _ = st
                x1 = cx + arm_px * math.sin(t1)
                y1 = cy + arm_px * math.cos(t1)
                x2 = x1 + arm_px * math.sin(t2)
                y2 = y1 + arm_px * math.cos(t2)
                p["p1"] = (int(x1), int(y1))
                p["p2"] = (int(x2), int(y2))

                if p["prev_x"] is not None:
                    cv2.line(trail_canvas, (p["prev_x"], p["prev_y"]), (int(x2), int(y2)), p["color"], 3, cv2.LINE_AA)
                p["prev_x"], p["prev_y"] = int(x2), int(y2)

                cur_sign = 1 if x2 >= cx else -1
                if cur_sign != p["last_sign"] and p_idx % 3 == 0:
                    p["last_sign"] = cur_sign
                    sound_events.append((t_sec, melody[chime_i % len(melody)]))
                    chime_i += 1

            frame = cv2.add(bg_base, np.clip(trail_canvas, 0, 255).astype(np.uint8))

            # Subtle reference orbit ring
            cv2.circle(frame, (cx, cy), int(arm_px * 2.0), (35, 42, 58), 2, cv2.LINE_AA)

            for p in pendulums:
                cv2.line(frame, (cx, cy), p["p1"], (165, 178, 205), 2, cv2.LINE_AA)
                cv2.line(frame, p["p1"], p["p2"], p["color"], 3, cv2.LINE_AA)
                cv2.circle(frame, p["p2"], 10, p["color"], -1, cv2.LINE_AA)
                cv2.circle(frame, p["p2"], 10, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.circle(frame, (cx, cy), 12, (255, 255, 255), -1, cv2.LINE_AA)

            frame = apply_fast_bloom(frame, strength=0.46)
            comp = (frame.astype(np.float32) * inv_hud_a + hud_bgr * hud_a).astype(np.uint8)

            xs = [p["p2"][0] for p in pendulums]
            ys = [p["p2"][1] for p in pendulums]
            spread = float(math.hypot(np.std(xs), np.std(ys)))
            chaos_pct = min(100, int(spread / 2.25))

            if chaos_pct < 6:
                state_txt = "SYNCED"
                state_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
            elif chaos_pct < 45:
                state_txt = "SPLIT"
                state_rgb = (255, 206, 66)
            else:
                state_txt = "CHAOS"
                state_rgb = (255, 86, 138)

            stamp_telemetry_3col(
                comp,
                theme,
                ("COUNT", "18", (245, 248, 255)),
                ("CHAOS", f"{chaos_pct}%", state_rgb),
                ("STATE", state_txt, state_rgb),
            )

            proc.stdin.write(comp.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_t = -1.0
    for ev_t, freq in sound_events:
        if ev_t - last_t < 0.08:
            continue
        last_t = ev_t
        note = synth_marimba_note(freq, dur=0.75)
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(note))
        if s0 < len(audio):
            audio[s0:s1] += note[: s1 - s0] * 0.45

    out_mp4 = OUTPUT_DIR / f"05_pendulum_chaos_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[05 Chaos Double Pendulum | {theme.upper()}] DONE -> {out_mp4}")


if __name__ == "__main__":
    main()
