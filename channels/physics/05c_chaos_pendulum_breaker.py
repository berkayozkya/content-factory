"""
Physics Format #5C (PRO): Chaos Pendulum Wrecking Ball VS 600 Neon Pixel Blocks!
(content-factory/channels/physics/05c_chaos_pendulum_breaker.py)

Clean Minimal PRO HUD (Themes A 'obsidian' & C 'cyber'):
  - Zero top eyebrow pill, zero bottom 3-col telemetry box!
  - Real RK4 Double Pendulum mounted in the center of the arena with a heavy glowing Wrecking Ball at its tip!
  - Surrounded by a dense circular mosaic of ~600 breakable neon pixel blocks (cached O(1) pixel canvas!).
  - As the chaotic pendulum whips unpredictably through the ring, it smashes blocks in satisfying showers of sparks!
  - Subtle kinetic boost on impact keeps it whipping vigorously until the entire ring is shattered (~42-65s)!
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
    stamp_center_banner,
    synth_marimba_note,
    synth_victory_fanfare,
    write_wav_and_mux,
)

CX, CY = W // 2, 900
L1_PX, L2_PX = 215.0, 215.0
ORB_R = 24.0
TILE = 24
COLS = 38
ROWS = 38
X0 = CX - (COLS * TILE) // 2
Y0 = CY - (ROWS * TILE) // 2


def deriv(state, g=8.5, L1=1.0, L2=1.0, m1=1.0, m2=1.0):
    t1, w1, t2, w2 = state
    d = t1 - t2
    sin_d, cos_d = math.sin(d), math.cos(d)
    den1 = 2 * m1 + m2 - m2 * math.cos(2 * d)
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


def build_ring_blocks(theme: str):
    """Builds a dense circular neon pixel mosaic strictly inside the double pendulum's reachable annulus!"""
    grid = [[0] * COLS for _ in range(ROWS)]
    cgrid = [[(0, 0, 0)] * COLS for _ in range(ROWS)]
    tot = 0
    for r in range(ROWS):
        for c in range(COLS):
            bx = X0 + (c + 0.5) * TILE
            by = Y0 + (r + 0.5) * TILE
            dist = math.hypot(bx - CX, by - CY)
            # Reachable annulus: 145px .. 410px so EVERY single brick can be hit by the 430px double pendulum!
            if 145.0 <= dist <= 410.0:
                grid[r][c] = 1
                tot += 1
                ang = (math.atan2(by - CY, bx - CX) + math.pi) / (2.0 * math.pi)
                hue = (0.28 + ang * 0.44) % 1.0 if theme == "cyber" else (0.50 + ang * 0.52) % 1.0
                rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.88, 0.94)
                cgrid[r][c] = (int(bf * 255), int(gf * 255), int(rf * 255))
    return grid, cgrid, tot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("pendulum_breaker", args.theme)
    rng = random.Random(seed)

    # Dry-run to pick an exciting chaotic starting energy that reaches >=98% smash in 42-60s!
    sim_dt = 1.0 / FPS
    sub_steps = 4
    sub_dt = (sim_dt * 1.45) / sub_steps

    best_st = None
    best_clear_t = 48.0
    for off in range(12):
        g_t, _, tot_b = build_ring_blocks(theme)
        st = (math.radians(142.0 + off * 7.0), 1.8 if off % 2 == 0 else -1.8, math.radians(158.0 - off * 5.0), -2.4)
        broken = 0
        target_b = int(tot_b * 0.985)
        fin_t = None
        for f_i in range(int(64 * FPS)):
            t_s = f_i * sim_dt
            for _ in range(sub_steps):
                st = rk4_step(st, sub_dt)
                t1, w1, t2, w2 = st
                # Keep high-energy chaotic 360-deg full-ring sweeps alive!
                en = w1 * w1 + w2 * w2
                if en < 42.0:
                    st = (t1, w1 * 1.005, t2, w2 * 1.005)
                elif en > 125.0:
                    st = (t1, w1 * 0.996, t2, w2 * 0.996)
                t1, w1, t2, w2 = st
                x2 = CX + L1_PX * math.sin(t1) + L2_PX * math.sin(t2)
                y2 = CY + L1_PX * math.cos(t1) + L2_PX * math.cos(t2)
                r0 = max(0, int((y2 - ORB_R - Y0) // TILE))
                r1 = min(ROWS - 1, int((y2 + ORB_R - Y0) // TILE))
                c0 = max(0, int((x2 - ORB_R - X0) // TILE))
                c1 = min(COLS - 1, int((x2 + ORB_R - X0) // TILE))
                hit_any = False
                for rr in range(r0, r1 + 1):
                    for cc in range(c0, c1 + 1):
                        if g_t[rr][cc]:
                            bx = X0 + (cc + 0.5) * TILE; by = Y0 + (rr + 0.5) * TILE
                            if (bx - x2) ** 2 + (by - y2) ** 2 <= (ORB_R + TILE * 0.55) ** 2:
                                g_t[rr][cc] = 0
                                broken += 1
                                hit_any = True
                if hit_any:
                    st = (t1, w1 * 0.992, t2, w2 + (0.28 if (broken % 2 == 0) else -0.28))
            if broken >= target_b:
                fin_t = t_s
                break
        if fin_t is not None and 38.0 <= fin_t <= 62.0:
            best_st = (math.radians(142.0 + off * 7.0), 1.8 if off % 2 == 0 else -1.8, math.radians(158.0 - off * 5.0), -2.4)
            best_clear_t = fin_t
            break
    if best_st is None:
        best_st = (math.radians(148.0), 2.2, math.radians(162.0), -2.8)
        best_clear_t = 48.0

    duration = round(best_clear_t + 3.8, 2)
    n_frames = int(math.ceil(duration * FPS))

    grid, cgrid, tot_b = build_ring_blocks(theme)
    target_b = int(tot_b * 0.985)
    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1="CHAOS PENDULUM",
        title_l2=f"WRECKING BALL VS {tot_b} BLOCKS!",
        footer_cta="WILL IT SMASH THE LAST BLOCK?",
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    # Pre-render all blocks onto cached canvas!
    grid_canvas = bg_base.copy()
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c]:
                x1 = X0 + c * TILE + 1; y1 = Y0 + r * TILE + 1
                x2 = x1 + TILE - 3; y2 = y1 + TILE - 3
                cv2.rectangle(grid_canvas, (x1, y1), (x2, y2), cgrid[r][c], -1)
                cv2.rectangle(grid_canvas, (x1, y1), (x2, y2), (240, 246, 255), 1)

    trail = np.zeros((H, W, 3), dtype=np.float32)
    sparks = []
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    orb_bgr = (142, 255, 74) if theme == "cyber" else (255, 217, 56)
    accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)

    st = best_st
    broken = 0
    cleared = False
    px2, py2 = None, None
    raw_mp4 = WORK_DIR / f"f05c_pbreaker_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)

    print(f"[05C Chaos Pendulum Breaker | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, {tot_b} blocks)...")
    try:
        for f_i in range(n_frames):
            t_s = f_i * sim_dt
            trail *= 0.90

            for _ in range(sub_steps):
                st = rk4_step(st, sub_dt)
                t1, w1, t2, w2 = st
                en = w1 * w1 + w2 * w2
                if en < 42.0:
                    st = (t1, w1 * 1.005, t2, w2 * 1.005)
                elif en > 125.0:
                    st = (t1, w1 * 0.996, t2, w2 * 0.996)
                t1, w1, t2, w2 = st
                x1 = CX + L1_PX * math.sin(t1)
                y1 = CY + L1_PX * math.cos(t1)
                x2 = x1 + L2_PX * math.sin(t2)
                y2 = y1 + L2_PX * math.cos(t2)

                r0 = max(0, int((y2 - ORB_R - Y0) // TILE))
                r1 = min(ROWS - 1, int((y2 + ORB_R - Y0) // TILE))
                c0 = max(0, int((x2 - ORB_R - X0) // TILE))
                c1 = min(COLS - 1, int((x2 + ORB_R - X0) // TILE))
                hit_any = False
                for rr in range(r0, r1 + 1):
                    for cc in range(c0, c1 + 1):
                        if grid[rr][cc]:
                            bx = X0 + (cc + 0.5) * TILE; by = Y0 + (rr + 0.5) * TILE
                            if (bx - x2) ** 2 + (by - y2) ** 2 <= (ORB_R + TILE * 0.55) ** 2:
                                grid[rr][cc] = 0
                                broken += 1
                                hit_any = True
                                tx1, ty1 = X0 + cc * TILE, Y0 + rr * TILE
                                grid_canvas[ty1:ty1 + TILE, tx1:tx1 + TILE] = bg_base[ty1:ty1 + TILE, tx1:tx1 + TILE]
                                sound_events.append((t_s, "hit", melody[broken % len(melody)]))
                                for _s in range(4):
                                    sa = rng.uniform(0, 6.28); sp = rng.uniform(140, 460)
                                    sparks.append([bx, by, math.cos(sa) * sp, math.sin(sa) * sp, 0.36, 0.36, cgrid[rr][cc]])
                if hit_any:
                    st = (t1, w1 * 0.992, t2, w2 + (0.28 if (broken % 2 == 0) else -0.28))
                if not cleared and broken >= target_b:
                    cleared = True
                    # Shatter any last tiny edge slivers in celebration!
                    for rr in range(ROWS):
                        for cc in range(COLS):
                            if grid[rr][cc]:
                                grid[rr][cc] = 0
                                tx1, ty1 = X0 + cc * TILE, Y0 + rr * TILE
                                grid_canvas[ty1:ty1 + TILE, tx1:tx1 + TILE] = bg_base[ty1:ty1 + TILE, tx1:tx1 + TILE]
                    sound_events.append((t_s, "win", 523.25))

            if px2 is not None:
                cv2.line(trail, (px2, py2), (int(x2), int(y2)), orb_bgr, 12, cv2.LINE_AA)
            px2, py2 = int(x2), int(y2)

            frame = cv2.add(grid_canvas, np.clip(trail * 0.72, 0, 255).astype(np.uint8))

            # Draw sleek double-pendulum arms + glowing wrecking ball!
            cv2.line(frame, (CX, CY), (int(x1), int(y1)), (195, 210, 232), 6, cv2.LINE_AA)
            cv2.line(frame, (int(x1), int(y1)), (int(x2), int(y2)), orb_bgr, 6, cv2.LINE_AA)
            cv2.circle(frame, (CX, CY), 14, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, (int(x1), int(y1)), 12, (230, 240, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, (int(x2), int(y2)), int(ORB_R), orb_bgr, -1, cv2.LINE_AA)
            cv2.circle(frame, (int(x2), int(y2)), int(ORB_R), (255, 255, 255), 4, cv2.LINE_AA)

            # Sparks
            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * sim_dt; sp[1] += sp[3] * sim_dt; sp[4] -= sim_dt
                if sp[4] > 0:
                    al = sp[4] / sp[5]
                    cv2.circle(frame, (int(sp[0]), int(sp[1])), max(2, int(6 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            frame = apply_fast_bloom(frame, strength=0.40)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)

            if cleared:
                stamp_center_banner(frame, theme, "CHAOS COMPLETE", "100% DESTROYED!", accent_rgb, cy=890)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_t = -1.0
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 0.92
        else:
            if ev_t - last_t < 0.04:
                continue
            last_t = ev_t
            clip, gain = synth_marimba_note(freq, 0.28), 0.38
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"05c_pendulum_breaker_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[05C Chaos Pendulum Breaker | {theme.upper()}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
