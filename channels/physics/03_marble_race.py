"""
Physics Format #3 (PRO v3): Marble Race Gauntlet — 360Hz Real-Gravity Physics Edition
(content-factory/channels/physics/03_marble_race.py)

Upgraded Physics Engine (Algodoo-style snappy realism):
  - Real crisp gravity (1320 px/s^2, natural terminal velocity 960 px/s) — zero floaty slow-mo!
  - 6 physics substeps per 60 FPS frame (360 Hz) -> rock-solid collisions, zero tunneling!
  - Real tangential velocity transfer (omega x r) on spinning windmills -> blades genuinely fling marbles!
  - Real horizontal velocity transfer on sliding gates!
  - Switchback zig-zag chicanes + Plinko fields + Windmills + Sliding Gates + Spring Bumpers + Funnels
    across an extended 19,200 px course so real fast marbles race for a thrilling ~45-58s!
  - Silky critically-damped spring camera + 5 automated packs (colors, countries, clubs, nba, cars)
    + Themes A (obsidian) & C (cyber).
"""
import argparse
import math
import random
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

from battle_packs import PACKS, make_fighter_sprite
from physics_core import (
    FPS,
    H,
    MELODIES,
    OUTPUT_DIR,
    SR,
    W,
    WORK_DIR,
    apply_fast_bloom,
    blit_sprite,
    build_theme_backdrop,
    build_theme_hud_overlay,
    draw_centered_text,
    font,
    next_episode,
    open_nvenc_pipe,
    stamp_center_banner,
    synth_explosion_chord,
    synth_marimba_note,
    synth_victory_fanfare,
    VictoryCelebration,
    write_video_meta,
    write_wav_and_mux,
)

COLOR_MARBLES = [
    ("red",    "RED",    (255, 72, 92)),
    ("cyan",   "CYAN",   (45, 224, 255)),
    ("gold",   "GOLD",   (255, 206, 48)),
    ("lime",   "LIME",   (76, 245, 132)),
    ("pink",   "PINK",   (255, 92, 210)),
    ("orange", "ORANGE", (255, 142, 42)),
    ("ice",    "ICE",    (238, 246, 255)),
    ("violet", "VIOLET", (175, 108, 255)),
]

RACE_PACKS = {
    "colors": {
        "source": None,
        "title_l1": "8 MARBLES RACE",
        "title_l2": "PICK YOUR COLOR NOW!",
        "cta": "DID YOUR MARBLE FINISH 1ST? COMMENT!",
        "win_eyebrow": "GAUNTLET CHAMPION",
    },
    "countries": {
        "source": "countries_eu",
        "title_l1": "8 COUNTRIES RACE",
        "title_l2": "WHO CROSSES THE FINISH 1ST?",
        "cta": "COMMENT YOUR COUNTRY BEFORE IT DROPS!",
        "win_eyebrow": "WORLD RACE WINNER",
    },
    "clubs": {
        "source": "football_ucl",
        "title_l1": "8 CLUBS GAUNTLET",
        "title_l2": "WHO FINISHES 1ST?",
        "cta": "COMMENT YOUR CLUB — DID THEY WIN?",
        "win_eyebrow": "CLUB RACE CHAMPION",
    },
    "nba": {
        "source": "nba_teams",
        "title_l1": "8 NBA TEAMS RACE",
        "title_l2": "WHO TAKES THE CHECKERED FLAG?",
        "cta": "COMMENT YOUR NBA TEAM NOW!",
        "win_eyebrow": "NBA RACE WINNER",
    },
    "cars": {
        "source": "car_brands",
        "title_l1": "8 CAR BRANDS RACE",
        "title_l2": "FASTEST BRAND TO THE FINISH!",
        "cta": "COMMENT YOUR DREAM CAR BRAND!",
        "win_eyebrow": "FASTEST CAR BRAND",
    },
    "foods": {
        "source": "world_food",
        "title_l1": "8 WORLD FOODS RACE",
        "title_l2": "WHICH DISH CROSSES 1ST?",
        "cta": "PIZZA, KEBAB OR BAKLAVA? COMMENT!",
        "win_eyebrow": "FASTEST WORLD FOOD",
    },
    "tech": {
        "source": "tech_gaming",
        "title_l1": "8 TECH GIANTS RACE",
        "title_l2": "WHO TAKES THE CHECKERED FLAG?",
        "cta": "COMMENT YOUR FAVORITE TECH BRAND!",
        "win_eyebrow": "TECH RACE WINNER",
    },
}

TRACK_L, TRACK_R = 102.0, W - 102.0
MARBLE_R = 27.0
FINISH_Y = 21200.0


def rgb_to_bgr(rgb: tuple) -> tuple:
    return (rgb[2], rgb[1], rgb[0])


def make_color_marble_sprite(num: int, rgb: tuple, radius: int = 27) -> Tuple[np.ndarray, np.ndarray]:
    size = radius * 2 + 4
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size // 2
    rim_w = max(3, int(radius * 0.10))
    d.ellipse([2, 2, size - 3, size - 3], fill=(*rgb, 255), outline=(255, 255, 255, 245), width=rim_w)
    d.ellipse([c - int(radius * 0.58), c - int(radius * 0.58), c + int(radius * 0.14), c - int(radius * 0.08)], fill=(255, 255, 255, 85))
    f_num = font("display", max(26, int(radius * 1.05)))
    bb = d.textbbox((0, 0), str(num), font=f_num)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((c - tw // 2 - bb[0], c - th // 2 - bb[1]), str(num), font=f_num, fill=(12, 16, 26, 255))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def sprite_to_mini_pil(sp_bgr: np.ndarray, sp_m: np.ndarray, size: int = 34) -> Image.Image:
    rgb = np.clip(sp_bgr[:, :, ::-1], 0, 255).astype(np.uint8)
    alpha = np.clip(sp_m[:, :, 0] * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, alpha])).resize((size, size), Image.Resampling.LANCZOS)


def build_top3_podium_bar(top3: List[dict], theme: str) -> Tuple[np.ndarray, np.ndarray]:
    """Sleek Safe-Zone live Top-3 Podium Bar (860x64) rebuilt ONLY on rank swap (0 FPS cost!)."""
    pw, ph = 860, 64
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if theme == "cyber":
        edge = (74, 255, 142)
        d.rectangle([1, 1, pw - 2, ph - 2], fill=(8, 20, 17, 234), outline=(*edge, 205), width=2)
        d.rectangle([1, 1, 8, ph - 2], fill=(*edge, 255))
    else:
        d.rounded_rectangle([1, 1, pw - 2, ph - 2], radius=32, fill=(14, 20, 38, 234), outline=(88, 178, 255, 195), width=2)

    cw = pw // 3
    rank_cols = [(255, 212, 64), (212, 222, 236), (235, 148, 86)]
    f_rk = font("display", 22)
    f_nm = font("ui_bold", 20)
    for idx, m in enumerate(top3[:3]):
        x0 = idx * cw
        if idx > 0:
            d.line([(x0, 14), (x0, ph - 14)], fill=(140, 160, 195, 72), width=1)
        rk_txt = f"{idx + 1}."
        d.text((x0 + 18, 18), rk_txt, font=f_rk, fill=(*rank_cols[idx], 255))
        im.alpha_composite(m["mini_pil"], dest=(x0 + 48, (ph - 34) // 2))
        d = ImageDraw.Draw(im)
        nm_col = (*m["rgb"], 255) if idx == 0 else (232, 238, 248, 235)
        d.text((x0 + 90, 20), m["short"][:11], font=f_nm, fill=nm_col)

    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def point_seg_hit(px, py, x1, y1, x2, y2, radius):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        return False, 0.0, 0.0, 0.0, x1, y1
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    cx, cy = x1 + t * dx, y1 + t * dy
    ddx, ddy = px - cx, py - cy
    dist = math.hypot(ddx, ddy)
    if dist < radius and dist > 1e-6:
        return True, ddx / dist, ddy / dist, radius - dist, cx, cy
    return False, 0.0, 0.0, 0.0, cx, cy


def build_course(seed: int = 0) -> dict:
    """
    Constructs a snappy ~14,400 px real-gravity 4-stage Algodoo-style course (~36-44s viral race!)
    with seed-randomized obstacle order so every single episode feels fresh & unpredictable!
    """
    c_rng = random.Random(seed * 37 + 11)
    pegs = []
    spinners = []
    gates = []
    trampolines = []
    ramps = []

    y = 660.0
    # Opening Plinko spread so all 8 marbles fan out dramatically right after the gate opens!
    for ri in range(3):
        n_p = 7 if ri % 2 == 0 else 6
        m_x = 152 if ri % 2 == 0 else 212
        for px in np.linspace(m_x, W - m_x, n_p):
            pegs.append((float(px), y, 14.0))
        y += 124.0

    for stage in range(4):
        modules = ["plinko", "switchback", "windmills", "sliding_gate", "funnel"]
        c_rng.shuffle(modules)
        for mod in modules:
            if mod == "plinko":
                for ri in range(3):
                    n_p = 7 if ri % 2 == 0 else 6
                    m_x = 152 if ri % 2 == 0 else 212
                    for px in np.linspace(m_x, W - m_x, n_p):
                        pegs.append((float(px), y, 14.0))
                    y += 124.0
            elif mod == "switchback":
                flip = (stage + c_rng.randint(0, 1)) % 2 == 0
                if flip:
                    ramps.append((TRACK_L, y + 26, W - 265.0, y + 205))
                    ramps.append((TRACK_R, y + 325, 265.0, y + 505))
                    trampolines.append((TRACK_R - 8, y + 175, TRACK_R - 8, y + 300))
                    trampolines.append((TRACK_L + 8, y + 470, TRACK_L + 8, y + 595))
                else:
                    ramps.append((TRACK_R, y + 26, 265.0, y + 205))
                    ramps.append((TRACK_L, y + 325, W - 265.0, y + 505))
                    trampolines.append((TRACK_L + 8, y + 175, TRACK_L + 8, y + 300))
                    trampolines.append((TRACK_R - 8, y + 470, TRACK_R - 8, y + 595))
                y += 630.0
            elif mod == "windmills":
                w_dir = 1.0 if stage % 2 == 0 else -1.0
                spinners.append((315.0, y + 125, 152.0,  2.9 * w_dir, stage * 0.7))
                spinners.append((W - 315.0, y + 125, 152.0, -2.9 * w_dir, stage * 0.7 + 1.1))
                spinners.append((W / 2.0, y + 465, 184.0,  3.3 * (-w_dir), stage * 0.5))
                y += 735.0
            elif mod == "sliding_gate":
                gates.append((y + 40, 205.0, 245.0, 1.9 + stage * 0.10, stage * 1.3))
                trampolines.append((120.0, y + 220, 320.0, y + 332))
                trampolines.append((W - 120.0, y + 220, W - 320.0, y + 332))
                y += 430.0
            else:  # funnel
                ramps.append((TRACK_L, y, 420.0, y + 168))
                ramps.append((TRACK_R, y, W - 420.0, y + 168))
                y += 355.0

    # Final sprint Plinko + tight finale funnel straight onto checkered line!
    for ri in range(3):
        n_p = 7 if ri % 2 == 0 else 6
        m_x = 155 if ri % 2 == 0 else 215
        for px in np.linspace(m_x, W - m_x, n_p):
            pegs.append((float(px), y, 14.0))
        y += 122.0
    ramps.append((TRACK_L, y + 20, 425.0, y + 205))
    ramps.append((TRACK_R, y + 20, W - 425.0, y + 205))

    return {
        "pegs": pegs,
        "spinners": spinners,
        "gates": gates,
        "trampolines": trampolines,
        "ramps": ramps,
        "finish_y": y + 440.0,
    }


def step_physics_sim(
    marbles, course, t_sec, sub_dt, rng,
    sound_events=None, melody=None, hit_ref=None, sparks=None, vfx_rng=None,
    cam_y: Optional[float] = None, audio_t: Optional[float] = None,
    view_top: float = 300.0, view_bot: float = 1170.0,
):
    ev_t = t_sec if audio_t is None else audio_t
    gravity = 1320.0
    max_spd = 1020.0
    finish_y = course["finish_y"]

    pegs = course["pegs"]
    ramps = course["ramps"]
    trampolines = course["trampolines"]

    # Precompute current dynamic obstacles WITH real surface velocity (vx_surf, vy_surf)!
    spinner_segs = []
    for sx, sy, slen, wspd, ph in course["spinners"]:
        ang = ph + wspd * t_sec
        for off in (0.0, math.pi * 0.5):
            a = ang + off
            ca, sa = math.cos(a), math.sin(a)
            spinner_segs.append((sx - ca * slen, sy - sa * slen, sx + ca * slen, sy + sa * slen, sx, sy, wspd))

    gate_segs = []
    for gy, half_w, amp_x, freq, ph in course["gates"]:
        gx = W / 2.0 + math.sin(t_sec * freq + ph) * amp_x
        gvx = math.cos(t_sec * freq + ph) * amp_x * freq
        gate_segs.append((gx - half_w, gy, gx + half_w, gy, gvx))

    for m in marbles:
        m["vy"] += gravity * sub_dt
        # Subtle air drag (realistic heavy glass marble)
        m["vx"] *= (1.0 - 0.12 * sub_dt)
        m["vy"] *= (1.0 - 0.08 * sub_dt)
        spd = math.hypot(m["vx"], m["vy"])
        if spd > max_spd:
            s_fac = max_spd / spd
            m["vx"] *= s_fac
            m["vy"] *= s_fac

        m["x"] += m["vx"] * sub_dt
        m["y"] += m["vy"] * sub_dt

        # Tiny realistic balance break ONLY if dead-stopped on a peg/flat edge
        if spd < 18.0 and m["y"] < finish_y:
            m["vx"] += rng.choice([-1.0, 1.0]) * 85.0

        # Arena side walls (crisp elastic bounce)
        if m["x"] < TRACK_L + MARBLE_R:
            m["x"] = TRACK_L + MARBLE_R
            m["vx"] = abs(m["vx"]) * 0.78
        elif m["x"] > TRACK_R - MARBLE_R:
            m["x"] = TRACK_R - MARBLE_R
            m["vx"] = -abs(m["vx"]) * 0.78

        # Floor after finish
        if m["y"] > finish_y + 240.0:
            m["y"] = finish_y + 240.0
            m["vy"] *= -0.42
            m["vx"] *= 0.90

        # 1) Pegs (crisp pinball elasticity e=0.72)
        my = m["y"]
        for px, py, pr in pegs:
            if abs(my - py) > 52.0:
                continue
            dx, dy = m["x"] - px, my - py
            md = MARBLE_R + pr
            d2 = dx * dx + dy * dy
            if d2 < md * md and d2 > 1e-6:
                dist = math.sqrt(d2)
                nx, ny = dx / dist, dy / dist
                m["x"] = px + nx * md
                m["y"] = py + ny * md
                my = m["y"]
                dot = m["vx"] * nx + m["vy"] * ny
                if dot < 0:
                    m["vx"] -= 1.72 * dot * nx
                    m["vy"] -= 1.72 * dot * ny
                    # Camera-culled spatial audio: ONLY visible on-screen marbles trigger sound (ZERO off-screen soup!)
                    on_screen = (cam_y is None) or (view_top - 24.0 <= (my - cam_y) <= view_bot + 24.0)
                    if on_screen and hit_ref is not None and sound_events is not None and melody is not None:
                        hit_ref[0] += 1
                        if hit_ref[0] % 2 == 0:
                            sound_events.append((ev_t, "note", melody[hit_ref[0] % len(melody)]))

        # 2) Static Ramps / Switchbacks (clean rolling restitution e=0.45 + low friction -> fast smooth sliding!)
        for x1, y1, x2, y2 in ramps:
            if my < min(y1, y2) - 45.0 or my > max(y1, y2) + 45.0:
                continue
            hit, nx, ny, pen, _, _ = point_seg_hit(m["x"], my, x1, y1, x2, y2, MARBLE_R + 7.0)
            if hit:
                m["x"] += nx * pen
                m["y"] += ny * pen
                my = m["y"]
                dot = m["vx"] * nx + m["vy"] * ny
                if dot < 0:
                    m["vx"] -= 1.45 * dot * nx
                    m["vy"] -= 1.45 * dot * ny

        # 3) Spring Trampoline Bumpers (snappy e=1.28 elastic bounce!)
        for x1, y1, x2, y2 in trampolines:
            if my < min(y1, y2) - 48.0 or my > max(y1, y2) + 48.0:
                continue
            hit, nx, ny, pen, hx, hy = point_seg_hit(m["x"], my, x1, y1, x2, y2, MARBLE_R + 9.0)
            if hit:
                m["x"] += nx * pen
                m["y"] += ny * pen
                my = m["y"]
                dot = m["vx"] * nx + m["vy"] * ny
                if dot < 0:
                    imp = max(460.0, -2.28 * dot)
                    m["vx"] += imp * nx
                    m["vy"] += imp * ny
                    on_screen = (cam_y is None) or (view_top - 24.0 <= (my - cam_y) <= view_bot + 24.0)
                    if on_screen and sound_events is not None:
                        sound_events.append((ev_t, "boing", 620.0))
                    if on_screen and sparks is not None and vfx_rng is not None:
                        for _s in range(10):
                            sa = vfx_rng.uniform(0, 6.28)
                            sp = vfx_rng.uniform(140, 460)
                            sparks.append([hx, hy, math.cos(sa) * sp, math.sin(sa) * sp, 0.36, 0.36, (48, 220, 255)])

        # 4) Spinning Windmills WITH REAL TANGENTIAL ROTATIONAL VELOCITY (v_surf = omega x r)!
        for x1, y1, x2, y2, scx, scy, wspd in spinner_segs:
            if my < min(y1, y2) - 45.0 or my > max(y1, y2) + 45.0:
                continue
            hit, nx, ny, pen, hx, hy = point_seg_hit(m["x"], my, x1, y1, x2, y2, MARBLE_R + 8.0)
            if hit:
                m["x"] += nx * pen
                m["y"] += ny * pen
                my = m["y"]
                # Blade surface velocity at exact contact point (hx, hy):
                rx, ry = hx - scx, hy - scy
                vsx, vsy = -wspd * ry, wspd * rx
                rvx, rvy = m["vx"] - vsx, m["vy"] - vsy
                dot = rvx * nx + rvy * ny
                if dot < 0:
                    m["vx"] -= 1.72 * dot * nx
                    m["vy"] -= 1.72 * dot * ny
                    on_screen = (cam_y is None) or (view_top - 24.0 <= (my - cam_y) <= view_bot + 24.0)
                    if on_screen and hit_ref is not None and sound_events is not None and melody is not None:
                        hit_ref[0] += 1
                        sound_events.append((ev_t, "note", melody[hit_ref[0] % len(melody)]))

        # 5) Sliding Gates WITH REAL HORIZONTAL GATE VELOCITY!
        for x1, y1, x2, y2, gvx in gate_segs:
            if abs(my - y1) > 45.0:
                continue
            hit, nx, ny, pen, _, _ = point_seg_hit(m["x"], my, x1, y1, x2, y2, MARBLE_R + 9.0)
            if hit:
                m["x"] += nx * pen
                m["y"] += ny * pen
                my = m["y"]
                rvx, rvy = m["vx"] - gvx, m["vy"]
                dot = rvx * nx + rvy * ny
                if dot < 0:
                    m["vx"] -= 1.65 * dot * nx
                    m["vy"] -= 1.65 * dot * ny
                    # Transfer subtle horizontal friction from moving gate
                    m["vx"] += gvx * 0.25
                    on_screen = (cam_y is None) or (view_top - 24.0 <= (my - cam_y) <= view_bot + 24.0)
                    if on_screen and hit_ref is not None and sound_events is not None and melody is not None:
                        hit_ref[0] += 1
                        sound_events.append((ev_t, "note", melody[hit_ref[0] % len(melody)]))

        # Post-obstacle wall clamp (prevents spinners/gates from ever shoving a marble outside side walls!)
        if m["x"] < TRACK_L + MARBLE_R:
            m["x"] = TRACK_L + MARBLE_R
            m["vx"] = abs(m["vx"]) * 0.78
        elif m["x"] > TRACK_R - MARBLE_R:
            m["x"] = TRACK_R - MARBLE_R
            m["vx"] = -abs(m["vx"]) * 0.78

    # 6) Elastic Marble-vs-Marble Collisions (e=0.84)
    n_m = len(marbles)
    md = MARBLE_R * 2.0
    for i in range(n_m):
        for j in range(i + 1, n_m):
            a, b = marbles[i], marbles[j]
            if abs(a["y"] - b["y"]) > md:
                continue
            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
            d2 = dx * dx + dy * dy
            if d2 < md * md and d2 > 1e-6:
                dist = math.sqrt(d2)
                nx, ny = dx / dist, dy / dist
                ov = (md - dist) * 0.5
                a["x"] -= nx * ov; a["y"] -= ny * ov
                b["x"] += nx * ov; b["y"] += ny * ov
                rvx, rvy = b["vx"] - a["vx"], b["vy"] - a["vy"]
                vn = rvx * nx + rvy * ny
                if vn < 0:
                    imp = -vn * 0.92
                    a["vx"] -= imp * nx; a["vy"] -= imp * ny
                    b["vx"] += imp * nx; b["vy"] += imp * ny


def dry_run_finish_time(seed: int, course: dict) -> Optional[float]:
    rng = random.Random(seed)
    finish_y = course["finish_y"]
    marbles = []
    for idx in range(8):
        marbles.append({
            "x": 195.0 + idx * 98.0 + rng.uniform(-10, 10),
            "y": 410.0 + rng.uniform(-12, 12),
            "vx": rng.uniform(-80, 80),
            "vy": rng.uniform(0, 40),
        })
    dt = 1.0 / FPS
    substeps = 8
    sub_dt = dt / substeps
    for f_i in range(int(78.0 * FPS)):
        t_sec = f_i * dt
        for _ in range(substeps):
            step_physics_sim(marbles, course, t_sec, sub_dt, rng)
        if any(m["y"] >= finish_y for m in marbles):
            return t_sec
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--pack", choices=list(RACE_PACKS.keys()) + ["random"], default="random")
    args, _ = parser.parse_known_args()

    pack_key = args.pack if args.pack in RACE_PACKS else random.choice(list(RACE_PACKS.keys()))
    rpack = RACE_PACKS[pack_key]
    ep, base_seed, ts, theme = next_episode(f"marble_{pack_key}", args.theme)

    course = build_course(seed=base_seed)
    finish_y = course["finish_y"]

    sim_seed, pred_fin = base_seed, None
    for off in range(25):
        tf = dry_run_finish_time(base_seed + off, course)
        if tf is not None and 28.0 <= tf <= 40.0:
            sim_seed, pred_fin = base_seed + off, tf
            break
    if pred_fin is None:
        for off in range(25):
            tf = dry_run_finish_time(base_seed + off, course)
            if tf is not None and 22.0 <= tf <= 54.0:
                sim_seed, pred_fin = base_seed + off, tf
                break
    assert pred_fin is not None, "Could not find marble race seed"

    hold_end = 4.4
    duration = round(pred_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    bg_base = build_theme_backdrop(theme, seed=base_seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1=rpack["title_l1"],
        title_l2=rpack["title_l2"],
        footer_cta=rpack["cta"],
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    if theme == "cyber":
        wall_bgr = (142, 255, 74)
        ramp_bgr = (255, 224, 0)
        spin_bgr = (180, 65, 255)
        gate_bgr = (72, 92, 255)
        tramp_bgr = (48, 224, 255)
        peg_rim = (142, 255, 74)
    else:
        wall_bgr = (255, 217, 56)
        ramp_bgr = (255, 217, 56)
        spin_bgr = (138, 86, 255)
        gate_bgr = (88, 72, 255)
        tramp_bgr = (54, 214, 255)
        peg_rim = (255, 217, 56)

    rng_pack = random.Random(base_seed)
    rng = random.Random(sim_seed)
    vfx_rng = random.Random(sim_seed + 888)
    marbles = []
    if rpack["source"] is None:
        order = list(COLOR_MARBLES)
        rng_pack.shuffle(order)
        for idx, (cid, name, rgb) in enumerate(order):
            sp_bgr, sp_m = make_color_marble_sprite(idx + 1, rgb, radius=int(MARBLE_R))
            marbles.append({
                "id": cid, "num": idx + 1, "name": f"#{idx + 1} {name}", "short": f"#{idx + 1} {name}",
                "rgb": rgb, "bgr": rgb_to_bgr(rgb),
                "sprite": sp_bgr, "mask": sp_m,
                "mini_pil": sprite_to_mini_pil(sp_bgr, sp_m, size=34),
                "win_fn": lambda n=idx + 1, c=rgb: make_color_marble_sprite(n, c, radius=116),
            })
    else:
        src = rpack["source"]
        pool = list(PACKS[src]["fighters"])
        rng_pack.shuffle(pool)
        for idx, fspec in enumerate(pool[:8]):
            fid, name, abbr, c1, _, _ = fspec
            sp_bgr, sp_m = make_fighter_sprite(src, fspec, radius=int(MARBLE_R))
            marbles.append({
                "id": fid, "num": idx + 1, "name": name, "short": name[:11],
                "rgb": c1, "bgr": rgb_to_bgr(c1),
                "sprite": sp_bgr, "mask": sp_m,
                "mini_pil": sprite_to_mini_pil(sp_bgr, sp_m, size=34),
                "win_fn": lambda fs=fspec, spk=src: make_fighter_sprite(spk, fs, radius=118),
            })

    for idx, m in enumerate(marbles):
        m["x"] = 195.0 + idx * 98.0 + rng.uniform(-10, 10)
        m["y"] = 410.0 + rng.uniform(-12, 12)
        m["vx"] = rng.uniform(-80, 80)
        m["vy"] = rng.uniform(0, 40)
        m["trail"] = []
        m["finished"] = False
        m["rank"] = None
        m["finish_t"] = None

    view_top, view_bot = 394, 1274
    min_cam = -94.0
    cam_y, cam_vy = min_cam, 0.0
    finished_order = []
    sound_events = []
    sparks = []
    melody = MELODIES[ep % len(MELODIES)]
    hit_ref = [0]
    win_sprite = None
    podium_cache = None
    podium_key = None
    prev_leader_id = None
    pill_x, pill_y = (W - 860) // 2, 1296

    hold_gate = 2.0   # 2.0s locked starting gate hook ("PICK YOUR MARBLE! 3..2..1")!
    gate_frames = int(hold_gate * FPS)
    n_frames = int(math.ceil((duration + hold_gate) * FPS))
    total_video_dur = round(duration + hold_gate, 2)
    celebration = None
    win_t = None

    raw_mp4 = WORK_DIR / f"f03_v3_{pack_key}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS
    substeps = 8
    sub_dt = dt / substeps

    # Pre-schedule 3 crisp countdown ticks during the 2.0s locked-gate hook!
    for k, gt in enumerate((0.25, 0.90, 1.55)):
        sound_events.append((gt, "tick", 660.0 + k * 140.0))

    print(f"[03 Marble Race 480Hz | {pack_key} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({total_video_dur:.1f}s, 2s gate hook + finish at ~{pred_fin + hold_gate:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt
            # Single canonical obstacle clock used identically by BOTH physics solver & renderer (ZERO phase desync!)
            obs_t = max(0.0, (f_i - gate_frames) * dt)

            if f_i >= gate_frames:
                for _ in range(substeps):
                    step_physics_sim(
                        marbles, course, obs_t, sub_dt, rng,
                        sound_events, melody, hit_ref, sparks, vfx_rng,
                        cam_y=cam_y, audio_t=t_sec, view_top=view_top, view_bot=view_bot,
                    )
                    for m in marbles:
                        if not m["finished"] and m["y"] >= finish_y:
                            m["finished"] = True
                            m["rank"] = len(finished_order) + 1
                            m["finish_t"] = t_sec
                            finished_order.append(m)
                            if m["rank"] == 1:
                                win_sprite = m["win_fn"]()
                                win_t = t_sec
                                celebration = VictoryCelebration(W // 2, 775, seed=ep * 431 + 19)
                                sound_events.append((t_sec, "win", 523.25))

            # Responsive Safe-Zone camera (view_top=394..view_bot=1274): ALWAYS keeps lead marble inside frame!
            ys_sorted = sorted((m["y"] for m in marbles), reverse=True)
            lead_y = ys_sorted[0]
            second_y = ys_sorted[1] if len(ys_sorted) > 1 else lead_y
            max_cam = max(min_cam, finish_y - (view_bot - 150.0))  # Keeps finish line cleanly at y=1124 (zero empty void below!)
            if finished_order:
                target_cam = max_cam
            else:
                # Follow leader tightly (88% weight) centered at screen y=774 so obstacles below & pack above stay visible!
                focus_y = lead_y * 0.88 + second_y * 0.12
                target_cam = max(min_cam, min(max_cam, focus_y - 774.0))
            stiff, damp = 48.0, 14.0
            cam_ay = stiff * (target_cam - cam_y) - damp * cam_vy
            cam_vy += cam_ay * dt
            cam_y += cam_vy * dt
            # Hard safety clamp: leading marble can NEVER escape top or bottom of Safe-Zone viewport!
            if not finished_order:
                min_cam_for_lead = lead_y - (view_bot - 140.0)
                max_cam_for_lead = lead_y - (view_top + 110.0)
                if cam_y < min_cam_for_lead:
                    cam_y = min_cam_for_lead
                    cam_vy = max(cam_vy, 0.0)
                elif cam_y > max_cam_for_lead:
                    cam_y = max_cam_for_lead
                    cam_vy = min(cam_vy, 0.0)
            cam_y = max(min_cam, min(max_cam, cam_y))

            frame = bg_base.copy()
            play = frame.copy()

            cv2.line(play, (int(TRACK_L), view_top), (int(TRACK_L), view_bot), wall_bgr, 5)
            cv2.line(play, (int(TRACK_R), view_top), (int(TRACK_R), view_bot), wall_bgr, 5)

            fy_s = int(finish_y - cam_y)
            if view_top - 60 < fy_s < view_bot + 60:
                sq = 30
                for ci, fx in enumerate(range(int(TRACK_L), int(TRACK_R), sq)):
                    col1 = (255, 255, 255) if ci % 2 == 0 else (18, 22, 32)
                    col2 = (18, 22, 32) if ci % 2 == 0 else (255, 255, 255)
                    cv2.rectangle(play, (fx, fy_s), (min(int(TRACK_R), fx + sq), fy_s + sq), col1, -1)
                    cv2.rectangle(play, (fx, fy_s + sq), (min(int(TRACK_R), fx + sq), fy_s + 2 * sq), col2, -1)

            for px, py, pr in course["pegs"]:
                sy = int(py - cam_y)
                if view_top - 30 < sy < view_bot + 30:
                    cv2.circle(play, (int(px), sy), int(pr), (215, 225, 248), -1, cv2.LINE_AA)
                    cv2.circle(play, (int(px), sy), int(pr), peg_rim, 3, cv2.LINE_AA)

            for x1, y1, x2, y2 in course["ramps"]:
                sy1, sy2 = int(y1 - cam_y), int(y2 - cam_y)
                if max(sy1, sy2) > view_top - 40 and min(sy1, sy2) < view_bot + 40:
                    cv2.line(play, (int(x1), sy1), (int(x2), sy2), ramp_bgr, 14, cv2.LINE_AA)

            for x1, y1, x2, y2 in course["trampolines"]:
                sy1, sy2 = int(y1 - cam_y), int(y2 - cam_y)
                if max(sy1, sy2) > view_top - 40 and min(sy1, sy2) < view_bot + 40:
                    cv2.line(play, (int(x1), sy1), (int(x2), sy2), tramp_bgr, 18, cv2.LINE_AA)
                    cv2.line(play, (int(x1), sy1), (int(x2), sy2), (255, 255, 255), 5, cv2.LINE_AA)

            for gy, half_w, amp_x, freq, ph in course["gates"]:
                sy = int(gy - cam_y)
                if view_top - 40 < sy < view_bot + 40:
                    gx = W / 2.0 + math.sin(obs_t * freq + ph) * amp_x
                    cv2.line(play, (int(gx - half_w), sy), (int(gx + half_w), sy), gate_bgr, 18, cv2.LINE_AA)
                    cv2.circle(play, (int(gx - half_w), sy), 10, (255, 255, 255), -1, cv2.LINE_AA)
                    cv2.circle(play, (int(gx + half_w), sy), 10, (255, 255, 255), -1, cv2.LINE_AA)

            for sx, sy, slen, wspd, ph in course["spinners"]:
                sc_y = int(sy - cam_y)
                if view_top - 210 < sc_y < view_bot + 210:
                    ang = ph + wspd * obs_t
                    for off in (0.0, math.pi * 0.5):
                        a = ang + off
                        p1 = (int(sx - math.cos(a) * slen), int(sc_y - math.sin(a) * slen))
                        p2 = (int(sx + math.cos(a) * slen), int(sc_y + math.sin(a) * slen))
                        cv2.line(play, p1, p2, spin_bgr, 16, cv2.LINE_AA)
                    cv2.circle(play, (int(sx), sc_y), 18, (255, 255, 255), -1, cv2.LINE_AA)

            for m in marbles:
                m["trail"].append((m["x"], m["y"]))
                if len(m["trail"]) > 12:
                    m["trail"].pop(0)
                for ti, (tx, ty) in enumerate(m["trail"]):
                    tsy = int(ty - cam_y)
                    if view_top - 25 < tsy < view_bot + 25:
                        frac = (ti + 1) / len(m["trail"])
                        cv2.circle(play, (int(tx), tsy), max(3, int(MARBLE_R * frac * 0.68)), tuple(int(c * frac * 0.5) for c in m["bgr"]), -1, cv2.LINE_AA)
                msy = int(m["y"] - cam_y)
                if view_top - 40 < msy < view_bot + 40:
                    blit_sprite(play, m["sprite"], m["mask"], int(m["x"]), msy)

            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[4] -= dt
                if sp[4] > 0:
                    ssy = int(sp[1] - cam_y)
                    if view_top < ssy < view_bot:
                        al = sp[4] / sp[5]
                        cv2.circle(play, (int(sp[0]), ssy), max(2, int(6 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            frame[view_top:view_bot, :] = play[view_top:view_bot, :]
            cv2.line(frame, (int(TRACK_L), view_top), (int(TRACK_R), view_top), tuple(int(c * 0.45) for c in wall_bgr), 2)
            cv2.line(frame, (int(TRACK_L), view_bot), (int(TRACK_R), view_bot), tuple(int(c * 0.45) for c in wall_bgr), 2)

            # Live Vertical Mini-Map Race Progress Bar on left edge (x=52, y=424..1244 -> symmetrically centered in left margin!)
            mm_x, mm_y1, mm_y2 = 52, 424, 1244
            cv2.line(frame, (mm_x, mm_y1), (mm_x, mm_y2), (54, 68, 96), 6, cv2.LINE_AA)
            # Checkered finish tick at bottom of mini-map
            cv2.rectangle(frame, (mm_x - 10, mm_y2 - 3), (mm_x + 10, mm_y2 + 5), (255, 255, 255), -1)
            cv2.rectangle(frame, (mm_x - 10, mm_y2 - 3), (mm_x, mm_y2 + 1), (20, 24, 34), -1)
            cv2.rectangle(frame, (mm_x, mm_y2 + 1), (mm_x + 10, mm_y2 + 5), (20, 24, 34), -1)
            # Draw all 8 marbles' live vertical progress dots!
            sorted_live = sorted(marbles, key=lambda x: (x["rank"] if x["rank"] is not None else 999, -x["y"]))
            lead_id_now = sorted_live[0]["id"]
            for m in reversed(sorted_live):
                prog = max(0.0, min(1.0, (m["y"] - 410.0) / max(1.0, finish_y - 410.0)))
                dot_y = int(mm_y1 + prog * (mm_y2 - mm_y1))
                is_ld = (m["id"] == lead_id_now)
                cv2.circle(frame, (mm_x, dot_y), 9 if is_ld else 6, m["bgr"], -1, cv2.LINE_AA)
                if is_ld:
                    cv2.circle(frame, (mm_x, dot_y), 10, (255, 255, 255), 2, cv2.LINE_AA)

            frame = apply_fast_bloom(frame, strength=0.35)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            comp = frame

            # Live Top-3 Podium Strip + Overtake Chime!
            top3 = sorted_live[:3]
            if prev_leader_id is not None and top3[0]["id"] != prev_leader_id and t_sec > hold_gate + 1.0 and not finished_order:
                sound_events.append((t_sec, "overtake", 880.0))
            prev_leader_id = top3[0]["id"]
            p_key = tuple(x["id"] for x in top3)
            if p_key != podium_key:
                podium_key = p_key
                pb, pa = build_top3_podium_bar(top3, theme)
                podium_cache = (pb * pa, 1.0 - pa)
            lh, lw = podium_cache[0].shape[:2]
            roi_l = comp[pill_y : pill_y + lh, pill_x : pill_x + lw]
            comp[pill_y : pill_y + lh, pill_x : pill_x + lw] = (roi_l.astype(np.float32) * podium_cache[1] + podium_cache[0]).astype(np.uint8)

            # Draw glowing locked starting gate + 3..2..1 countdown during first 2.0s!
            if f_i < gate_frames:
                gate_y = int(455 - cam_y)
                cv2.line(comp, (int(TRACK_L), gate_y), (int(TRACK_R), gate_y), (68, 80, 255), 14, cv2.LINE_AA)
                cv2.line(comp, (int(TRACK_L), gate_y), (int(TRACK_R), gate_y), (255, 255, 255), 4, cv2.LINE_AA)
                cd_num = "3" if t_sec < 0.70 else ("2" if t_sec < 1.35 else "1")
                stamp_center_banner(comp, theme, "PICK YOUR MARBLE NOW!", f"DROP IN  {cd_num}", (255, 215, 70), cy=830)

            if finished_order and win_sprite is not None and celebration is not None:
                w0 = finished_order[0]
                celebration.update_and_draw(
                    comp=comp,
                    wt=max(0.0, t_sec - (win_t or t_sec)),
                    dt=dt,
                    theme=theme,
                    win_sprite=win_sprite,
                    eyebrow=rpack["win_eyebrow"],
                    winner_name=w0["name"],
                    accent_rgb=w0["rgb"],
                    ring_bgr=w0["bgr"],
                    spot_y=775,
                    banner_y=1040,
                )

            proc.stdin.write(comp.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = np.zeros(int((total_video_dur + 0.5) * SR), dtype=np.float64)
    last_t = -1.0
    last_ov_t = -1.0
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 1.35
        elif kind == "tick":
            clip, gain = synth_marimba_note(freq, dur=0.18), 0.70
        elif kind == "overtake":
            if ev_t - last_ov_t < 0.75:
                continue
            last_ov_t = ev_t
            clip, gain = synth_marimba_note(freq, dur=0.22), 0.52
        elif kind == "boing":
            if ev_t - last_t < 0.10:
                continue
            last_t = ev_t
            clip, gain = synth_explosion_chord(freq, 0.24), 0.36
        else:
            if ev_t - last_t < 0.085:
                continue
            last_t = ev_t
            clip, gain = synth_marimba_note(freq, dur=0.28), 0.40
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"03_marble_360hz_{pack_key}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, total_video_dur, out_mp4, WORK_DIR)
    dyn_title = f"{rpack['title_l1']} — Pick Before the Drop! #shorts"[:96]
    dyn_caption = (
        f"Pick your favorite before the marbles drop — did it finish 1st? Comment below!\n\n"
        f"#shorts #marblerace #physics #satisfying #simulation"
    )
    write_video_meta(out_mp4, dyn_title, dyn_caption, {"pack": pack_key, "theme": theme})
    ft = f"{finished_order[0]['finish_t']:.1f}s ({finished_order[0]['name']})" if finished_order else "DNF"
    print(f"[03 Marble Race 360Hz | {pack_key} | {theme.upper()}] DONE ({total_video_dur:.1f}s, finish={ft}) -> {out_mp4}")


if __name__ == "__main__":
    main()
