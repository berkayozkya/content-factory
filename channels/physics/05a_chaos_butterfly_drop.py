"""
Physics Format #5A (PRO): Butterfly Effect Chaos Drop — 200 Balls Dropped 0.0001mm Apart!
(content-factory/channels/physics/05a_chaos_butterfly_drop.py)

Clean Minimal PRO HUD (Themes A 'obsidian' & C 'cyber'):
  - Zero top eyebrow pill, zero bottom 3-col telemetry box!
  - 200 rainbow-spectrum glowing marbles dropped from the EXACT same spot (0.0004px apart!).
  - First ~8 seconds: all 200 bounce as ONE SINGLE ORB off pegs, ramps & spinning pinwheels!
  - Suddenly splits into a massive 200-ball rainbow waterfall racing down a 3,600px vertical gauntlet!
  - Smooth critically-damped camera follows the pack down to the finish line -> FIRST COLOR WINS!
  - 42-58s organic finish, 60 FPS NVENC, musical chimes.
"""
import argparse
import colorsys
import math
import random
from typing import List, Tuple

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
    synth_pop_click,
    synth_victory_fanfare,
    write_wav_and_mux,
)

AX1, AX2 = 76.0, W - 76.0
VIEW_Y1, VIEW_Y2 = 326.0, 1465.0
COURSE_H = 3850.0
FINISH_Y = 3680.0
BALL_R = 11.0
N_BALLS = 200


def build_chaos_course(seed: int):
    """Builds a 3,850px vertical butterfly-effect gauntlet: initial precision splitters, ramps, windmills, Plinko."""
    rng = random.Random(seed)
    pegs: List[Tuple[float, float, float]] = []
    ramps: List[Tuple[float, float, float, float]] = []
    windmills: List[List[float]] = []

    cx = W * 0.5
    # Stage 1 (y=260..920): Precision diamond-tip apex splitter + gentle curved chutes so balls stay synced early!
    pegs.append((cx, 310.0, 22.0))
    for row in range(1, 5):
        y = 310.0 + row * 125.0
        for k in range(row + 1):
            px = cx + (k - row * 0.5) * 145.0
            pegs.append((px, y, 20.0))

    # Stage 2 (y=980..1580): Twin counter-rotating windmills + funnel ramps!
    ramps.append((AX1, 980.0, cx - 105.0, 1120.0))
    ramps.append((AX2, 980.0, cx + 105.0, 1120.0))
    windmills.append([cx - 190.0, 1340.0, 135.0, 0.0, 1.85])
    windmills.append([cx + 190.0, 1340.0, 135.0, 0.8, -1.85])
    pegs.append((cx, 1520.0, 28.0))

    # Stage 3 (y=1660..2480): Dense 7-row staggered Plinko chaos field!
    for r in range(7):
        y = 1690.0 + r * 112.0
        cols = 6 if r % 2 == 0 else 5
        span = (AX2 - AX1) - 170.0
        for c in range(cols):
            px = AX1 + 85.0 + (c + (0.5 if r % 2 == 1 else 0.0)) * (span / max(1, cols - (0 if r % 2 == 1 else 1)))
            pegs.append((px + rng.uniform(-12, 12), y, 17.0))

    # Stage 4 (y=2560..3120): Switchback chutes + big central chaos spinner!
    ramps.append((AX1, 2560.0, cx + 90.0, 2740.0))
    ramps.append((AX2, 2820.0, cx - 90.0, 3000.0))
    windmills.append([cx, 3170.0, 165.0, 0.4, 2.35 * (1 if seed % 2 == 0 else -1)])

    # Stage 5 (y=3300..3600): Final sprint pegs to the finish line!
    for r in range(3):
        y = 3320.0 + r * 105.0
        for c in range(6):
            px = AX1 + 95.0 + c * ((AX2 - AX1 - 190.0) / 5.0) + (42.0 if r % 2 == 1 else 0.0)
            if AX1 + 45 < px < AX2 - 45:
                pegs.append((px, y, 15.0))

    return pegs, ramps, windmills


def collide_segment(b: dict, x1: float, y1: float, x2: float, y2: float, extra_vx: float = 0.0, extra_vy: float = 0.0, bounce: float = 0.66) -> bool:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        return False
    t = max(0.0, min(1.0, ((b["x"] - x1) * dx + (b["y"] - y1) * dy) / l2))
    cx_p, cy_p = x1 + t * dx, y1 + t * dy
    nx, ny = b["x"] - cx_p, b["y"] - cy_p
    dist = math.hypot(nx, ny)
    min_d = BALL_R + 7.0
    if 1e-4 < dist < min_d:
        nx /= dist; ny /= dist
        b["x"] += nx * (min_d - dist)
        b["y"] += ny * (min_d - dist)
        rvx, rvy = b["vx"] - extra_vx, b["vy"] - extra_vy
        vn = rvx * nx + rvy * ny
        if vn < 0:
            b["vx"] -= (1.0 + bounce) * vn * nx
            b["vy"] -= (1.0 + bounce) * vn * ny
            return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("chaos_drop", args.theme)
    pegs, ramps, windmills = build_chaos_course(seed)

    # 200 rainbow marbles dropped 0.0004 px apart! (Real butterfly effect divergence!)
    balls = []
    for i in range(N_BALLS):
        frac = i / float(N_BALLS - 1)
        hue = (0.0 + frac * 0.92) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.92, 1.0)
        balls.append({
            "id": i,
            "x": W * 0.5 + (i - N_BALLS * 0.5) * 0.0005,
            "y": 140.0,
            "vx": 0.0,
            "vy": 0.0,
            "col": (int(bf * 255), int(gf * 255), int(rf * 255)),
            "rgb": (int(rf * 255), int(gf * 255), int(bf * 255)),
            "fin": None,
        })

    # Pre-run to find exact organic finish time (~40-55s)!
    # Tune gravity so the waterfall lasts a lush 42-50s!
    gravity = 290.0
    dt = 1.0 / FPS
    sub_steps = 4
    sub_dt = dt / sub_steps

    # Fast dry-run to measure exact duration!
    import copy
    test_b = copy.deepcopy(balls)
    test_wm = copy.deepcopy(windmills)
    first_fin = None
    pack_fin = None
    finished_cnt = 0
    for f_i in range(int(85 * FPS)):
        t_s = f_i * dt
        for _ in range(sub_steps):
            for wm in test_wm:
                wm[3] += wm[4] * sub_dt
            for b in test_b:
                if b["fin"] is not None:
                    continue
                b["vy"] = min(560.0, b["vy"] + gravity * sub_dt)
                b["x"] += b["vx"] * sub_dt
                b["y"] += b["vy"] * sub_dt
                if b["x"] < AX1 + BALL_R:
                    b["x"] = AX1 + BALL_R; b["vx"] = abs(b["vx"]) * 0.72
                elif b["x"] > AX2 - BALL_R:
                    b["x"] = AX2 - BALL_R; b["vx"] = -abs(b["vx"]) * 0.72
                for px, py, pr in pegs:
                    dx, dy = b["x"] - px, b["y"] - py
                    d2 = dx * dx + dy * dy
                    md = BALL_R + pr
                    if 1e-4 < d2 < md * md:
                        d = math.sqrt(d2); nx, ny = dx / d, dy / d
                        b["x"] = px + nx * md; b["y"] = py + ny * md
                        vn = b["vx"] * nx + b["vy"] * ny
                        if vn < 0:
                            b["vx"] -= 1.68 * vn * nx; b["vy"] -= 1.68 * vn * ny
                for x1, y1, x2, y2 in ramps:
                    collide_segment(b, x1, y1, x2, y2)
                for wm in test_wm:
                    wx, wy, wl, wa, wv = wm
                    ca, sa = math.cos(wa), math.sin(wa)
                    for k_arm in (0, 1):
                        a2 = wa + k_arm * math.pi * 0.5
                        c2, s2 = math.cos(a2), math.sin(a2)
                        collide_segment(b, wx - c2 * wl, wy - s2 * wl, wx + c2 * wl, wy + s2 * wl, -s2 * wv * wl * 0.5, c2 * wv * wl * 0.5, 0.78)
                if b["y"] >= FINISH_Y:
                    b["fin"] = t_s
                    finished_cnt += 1
                    if first_fin is None:
                        first_fin = t_s
                    if finished_cnt >= 140 and pack_fin is None:
                        pack_fin = t_s
        if pack_fin is not None:
            break

    end_t = max(42.0, (pack_fin or first_fin or 42.0) + 3.5)
    duration = round(min(70.0, end_t), 2)
    n_frames = int(math.ceil(duration * FPS))

    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1="BUTTERFLY EFFECT",
        title_l2="200 BALLS • 0.0001mm APART",
        footer_cta="PICK YOUR COLOR BEFORE THEY SPLIT!",
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    frame_bgr = (142, 255, 74) if theme == "cyber" else (255, 217, 56)
    accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    chime_i = 0

    cam_y = 0.0
    winner = None
    raw_mp4 = WORK_DIR / f"f05a_drop_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)

    print(f"[05A Chaos Butterfly Drop | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, first={first_fin:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_s = f_i * dt
            for _ in range(sub_steps):
                for wm in windmills:
                    wm[3] += wm[4] * sub_dt
                for b in balls:
                    if b["fin"] is not None:
                        continue
                    b["vy"] = min(560.0, b["vy"] + gravity * sub_dt)
                    b["x"] += b["vx"] * sub_dt
                    b["y"] += b["vy"] * sub_dt
                    if b["x"] < AX1 + BALL_R:
                        b["x"] = AX1 + BALL_R; b["vx"] = abs(b["vx"]) * 0.72
                    elif b["x"] > AX2 - BALL_R:
                        b["x"] = AX2 - BALL_R; b["vx"] = -abs(b["vx"]) * 0.72
                    for px, py, pr in pegs:
                        dx, dy = b["x"] - px, b["y"] - py
                        d2 = dx * dx + dy * dy
                        md = BALL_R + pr
                        if 1e-4 < d2 < md * md:
                            d = math.sqrt(d2); nx, ny = dx / d, dy / d
                            b["x"] = px + nx * md; b["y"] = py + ny * md
                            vn = b["vx"] * nx + b["vy"] * ny
                            if vn < 0:
                                b["vx"] -= 1.68 * vn * nx; b["vy"] -= 1.68 * vn * ny
                                if b["id"] % 8 == 0:
                                    sound_events.append((t_s, "hit", melody[chime_i % len(melody)]))
                                    chime_i += 1
                    for x1, y1, x2, y2 in ramps:
                        collide_segment(b, x1, y1, x2, y2)
                    for wm in windmills:
                        wx, wy, wl, wa, wv = wm
                        for k_arm in (0, 1):
                            a2 = wa + k_arm * math.pi * 0.5
                            c2, s2 = math.cos(a2), math.sin(a2)
                            collide_segment(b, wx - c2 * wl, wy - s2 * wl, wx + c2 * wl, wy + s2 * wl, -s2 * wv * wl * 0.5, c2 * wv * wl * 0.5, 0.78)
                    if b["y"] >= FINISH_Y:
                        b["fin"] = t_s
                        if winner is None:
                            winner = b
                            sound_events.append((t_s, "win", 523.25))

            # Smooth camera tracks 75th-percentile leading pack!
            ys = sorted(b["y"] for b in balls)
            focus_y = ys[int(N_BALLS * 0.78)]
            target_cam = max(0.0, min(COURSE_H - (VIEW_Y2 - VIEW_Y1), focus_y - (VIEW_Y2 - VIEW_Y1) * 0.48))
            cam_y += (target_cam - cam_y) * min(1.0, 5.5 * dt)

            frame = bg_base.copy()
            vy1, vy2 = int(VIEW_Y1), int(VIEW_Y2)
            # Clipping arena frame
            cv2.rectangle(frame, (int(AX1), vy1), (int(AX2), vy2), frame_bgr, 4)

            def to_sy(wy):
                return int(vy1 + (wy - cam_y))

            # Finish checkered line
            fsy = to_sy(FINISH_Y)
            if vy1 + 8 < fsy < vy2 - 8:
                for sq in range(int((AX2 - AX1) // 24)):
                    c_sq = (255, 255, 255) if sq % 2 == 0 else (35, 42, 56)
                    x0 = int(AX1 + 4 + sq * 24)
                    cv2.rectangle(frame, (x0, fsy - 10), (min(int(AX2 - 4), x0 + 24), fsy + 10), c_sq, -1)

            # Ramps
            for x1, y1, x2, y2 in ramps:
                sy1, sy2 = to_sy(y1), to_sy(y2)
                if max(sy1, sy2) < vy1 - 20 or min(sy1, sy2) > vy2 + 20:
                    continue
                cv2.line(frame, (int(x1), max(vy1, min(vy2, sy1))), (int(x2), max(vy1, min(vy2, sy2))), (215, 228, 248), 10, cv2.LINE_AA)

            # Windmills
            for wx, wy, wl, wa, _ in windmills:
                sy = to_sy(wy)
                if sy < vy1 - wl or sy > vy2 + wl:
                    continue
                for k_arm in (0, 1):
                    a2 = wa + k_arm * math.pi * 0.5
                    c2, s2 = math.cos(a2), math.sin(a2)
                    p1 = (int(wx - c2 * wl), max(vy1, min(vy2, int(sy - s2 * wl))))
                    p2 = (int(wx + c2 * wl), max(vy1, min(vy2, int(sy + s2 * wl))))
                    cv2.line(frame, p1, p2, frame_bgr, 12, cv2.LINE_AA)
                if vy1 < sy < vy2:
                    cv2.circle(frame, (int(wx), sy), 14, (255, 255, 255), -1, cv2.LINE_AA)

            # Pegs
            for px, py, pr in pegs:
                sy = to_sy(py)
                if vy1 + pr < sy < vy2 - pr:
                    cv2.circle(frame, (int(px), sy), int(pr), (78, 92, 118), -1, cv2.LINE_AA)
                    cv2.circle(frame, (int(px), sy), int(pr), (215, 228, 255), 2, cv2.LINE_AA)

            # 200 Rainbow Balls!
            for b in balls:
                sy = to_sy(b["y"])
                if vy1 + 6 < sy < vy2 - 6:
                    cv2.circle(frame, (int(b["x"]), sy), int(BALL_R), b["col"], -1, cv2.LINE_AA)
                    cv2.circle(frame, (int(b["x"]), sy), int(BALL_R), (255, 255, 255), 1, cv2.LINE_AA)

            # Clean mask outside viewport so nothing bleeds into HUD
            frame[:vy1, :] = bg_base[:vy1, :]
            frame[vy2 + 1:, :] = bg_base[vy2 + 1:, :]
            cv2.rectangle(frame, (int(AX1), vy1), (int(AX2), vy2), frame_bgr, 4)

            frame = apply_fast_bloom(frame, strength=0.38)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)

            if winner is not None and t_s >= winner["fin"]:
                stamp_center_banner(frame, theme, f"BALL #{winner['id'] + 1} WINS!", "CHAOS WINNER!", winner["rgb"], cy=880)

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
            clip, gain = synth_victory_fanfare(), 0.90
        else:
            if ev_t - last_t < 0.045:
                continue
            last_t = ev_t
            clip, gain = synth_marimba_note(freq, 0.28), 0.36
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"05a_chaos_drop_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[05A Chaos Butterfly Drop | {theme.upper()}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
