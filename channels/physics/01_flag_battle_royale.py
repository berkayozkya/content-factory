"""
Physics Format #1 (PRO v2): Multi-Pack, Multi-Arena Battle Royale Engine
(content-factory/channels/physics/01_flag_battle_royale.py)

Supports:
  - 7 Warrior Packs: countries_eu, football_ucl, car_brands, tech_gaming, nba_teams, zodiac_signs, world_food, random
  - 5 Arena Mechanics: escape_gap, polygon_hex, center_saw, square_cage, circle_blade, random
  - 2 Locked-in PRO Themes: obsidian (Theme A), cyber (Theme C), random

Clean Minimal PRO HUD:
  - Zero top eyebrow pill
  - Zero bottom 3-column telemetry card
  - Bold 2-line title + centered large arena + standout pack-specific comment CTA
"""
import argparse
import math
import random
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np

from battle_packs import PACKS, ZODIAC_GLYPHS, make_fighter_sprite
from PIL import Image, ImageDraw, ImageFont
from pro_ui import draw_centered_text, draw_glass_card, font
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
    next_episode,
    open_nvenc_pipe,
    stamp_center_banner,
    synth_explosion_chord,
    synth_pop_click,
    synth_victory_fanfare,
    VictoryCelebration,
    write_video_meta,
    write_wav_and_mux,
)

ALL_PACKS = ["countries_eu", "world_50", "football_ucl", "car_brands", "tech_gaming", "nba_teams", "zodiac_signs", "world_food"]
ALL_ARENAS = ["escape_gap"]

ARENA_SUBTITLES = {
    "escape_gap": "LAST ONE INSIDE WINS!",
}


def point_seg_info(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        return math.hypot(px - x1, py - y1), 0.0, 0.0, 0.0
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    cx, cy = x1 + t * dx, y1 + t * dy
    ddx, ddy = px - cx, py - cy
    dist = math.hypot(ddx, ddy)
    if dist > 1e-6:
        return dist, ddx / dist, ddy / dist, t
    return 0.0, 0.0, 0.0, t


def draw_spinning_saw(frame: np.ndarray, cx: int, cy: int, radius: float, angle_deg: float, accent_bgr: tuple) -> None:
    """Draws a razor-sharp glowing 12-tooth crimson buzzsaw blade at the center of the arena."""
    n_teeth = 12
    r_out = radius * 1.12
    r_in = radius * 0.78
    pts = []
    for i in range(n_teeth * 2):
        a = math.radians(angle_deg + i * (180.0 / n_teeth))
        rr = r_out if i % 2 == 0 else r_in
        pts.append([int(cx + math.cos(a) * rr), int(cy + math.sin(a) * rr)])
    poly = np.array(pts, dtype=np.int32)
    cv2.fillPoly(frame, [poly], (36, 26, 165), cv2.LINE_AA)
    cv2.polylines(frame, [poly], True, (85, 78, 255), 5, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), int(radius * 0.56), (18, 16, 36), -1, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), int(radius * 0.56), (90, 90, 255), 4, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), int(radius * 0.22), accent_bgr, -1, cv2.LINE_AA)


def make_mini_icon_pil(pack_key: str, fspec: tuple, size: int = 28) -> Tuple[Image.Image, Image.Image]:
    """Pre-renders crisp (alive_rgba, dimmed_rgba) circular miniature icons for the live legend strip."""
    sp_bgr, sp_m = make_fighter_sprite(pack_key, fspec, radius=24)
    rgb = np.clip(sp_bgr[:, :, ::-1], 0, 255).astype(np.uint8)
    alpha = np.clip(sp_m[:, :, 0] * 255.0, 0, 255).astype(np.uint8)
    rgba = np.dstack([rgb, alpha])
    alive_im = Image.fromarray(rgba).resize((size, size), Image.Resampling.LANCZOS)

    # Desaturated dimmed copy for eliminated fighters
    gray = alive_im.convert("L")
    dim_rgb = Image.merge("RGB", (gray, gray, gray))
    dim_a = alive_im.split()[3].point(lambda px: int(px * 0.30))
    dim_im = dim_rgb.convert("RGBA")
    dim_im.putalpha(dim_a)
    return alive_im, dim_im


def build_live_legend_strip(
    theme: str,
    canonical_order: list,
    alive_ids: set,
    mini_icons: dict,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Universal live survivor legend strip for ALL Battle Royale packs!
      - 12 items (Zodiac) -> sleek 2x6 grid (936x126)
      - 16 items (Flags, UCL, NBA, Cars, Tech) -> sleek 4x4 grid (936x174)
    Only regenerated ~15 times per video when a fighter is eliminated (0 FPS cost!).
    """
    n_items = len(canonical_order)
    if n_items <= 12:
        n_cols, n_rows = 6, 2
        bw, bh = 936, 126
        f_nm = font("ui_bold", 15)
        icon_sz = 28
        row_ys = [22, 74]
        pad_x = 16
    else:
        n_cols, n_rows = 4, 4
        bw, bh = 936, 178
        f_nm = font("ui_bold", 19)
        icon_sz = 30
        row_ys = [18, 57, 96, 135]
        pad_x = 22

    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    if theme == "cyber":
        d = ImageDraw.Draw(im)
        lime = (74, 255, 142)
        d.rectangle([0, 0, bw - 1, bh - 1], fill=(8, 18, 16, 218), outline=(*lime, 145), width=2)
        d.rectangle([0, 0, 8, bh - 1], fill=(*lime, 240))
    else:
        draw_glass_card(im, (0, 0, bw, bh), radius=24, fill_rgb=(14, 20, 36), fill_alpha=218, border_alpha=48, shadow_alpha=0)
        d = ImageDraw.Draw(im)

    col_w = (bw - pad_x * 2) / float(n_cols)
    for i, fspec in enumerate(canonical_order):
        fid, name, abbr, c1, c2, _ = fspec
        row = i // n_cols
        col = i % n_cols
        if row >= n_rows:
            break
        x0 = int(pad_x + col * col_w)
        yc = row_ys[row]
        is_alive = fid in alive_ids
        ico = mini_icons[fid][0] if is_alive else mini_icons[fid][1]
        im.alpha_composite(ico, dest=(x0, yc))

        t_col = (244, 248, 255, 248) if is_alive else (105, 114, 132, 115)
        d = ImageDraw.Draw(im)
        d.text((x0 + icon_sz + 8, yc + (icon_sz - 18) // 2 - 1), name[:12], font=f_nm, fill=t_col)

    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--pack", choices=ALL_PACKS + ["random"], default="random")
    parser.add_argument("--arena", choices=ALL_ARENAS + ["random"], default="escape_gap")
    args, _ = parser.parse_known_args()

    pack_key = args.pack if args.pack in PACKS else random.choice(ALL_PACKS)
    arena_mode = "escape_gap"
    pack = PACKS[pack_key]

    import datetime as _dt
    today_upper = _dt.datetime.now().strftime("%b %d").upper()
    t1 = pack["title_l1"].replace("{DATE_UPPER}", today_upper)
    t2 = pack["title_l2"].replace("{DATE_UPPER}", today_upper)
    cta = pack["cta"].replace("{DATE_UPPER}", today_upper)
    win_eb = pack["win_eyebrow"].replace("{DATE_UPPER}", today_upper)

    ep, seed, ts, theme = next_episode(f"br_{pack_key}", args.theme)
    rng = random.Random(seed)
    duration = 44.0  # Minimum 40s viral Shorts retention pacing (~35-40s climax!)
    n_frames = int(duration * FPS)
    has_legend = len(pack["fighters"]) <= 16
    is_mega = len(pack["fighters"]) > 16
    is_16_grid = len(pack["fighters"]) > 12 and not is_mega
    cx, cy = W // 2, (715 if is_mega else (675 if is_16_grid else 715))

    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1=t1,
        title_l2=t2,
        footer_cta=cta,
        show_telemetry=False,
        show_eyebrow=False,
    )
    # Precompute active HUD row mask so compositing only touches HUD pixels (~4x faster!)
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    if theme == "cyber":
        ring_bgr = (142, 255, 74)
        accent_rgb = (74, 255, 142)
        blade_bgr = (68, 56, 255)
    else:
        ring_bgr = (255, 217, 56)
        accent_rgb = (56, 217, 255)
        blade_bgr = (80, 62, 255)

    # Spawn all warriors from selected pack
    fighters_spec = list(pack["fighters"])
    canonical_order = list(pack["fighters"])
    rng.shuffle(fighters_spec)
    n_f = len(fighters_spec)
    ball_r = 20 if is_mega else (43 if not is_16_grid else 38)
    arena_r = 372.0 if is_mega else (350.0 if is_16_grid else 365.0)
    mini_icons = {f[0]: make_mini_icon_pil(pack_key, f, size=30 if is_16_grid else 28) for f in canonical_order} if has_legend else {}
    sq_half = 415.0
    saw_r = 76.0

    warriors = []
    for i, fspec in enumerate(fighters_spec):
        fid, name, abbr, c1, c2, _ = fspec
        if is_mega:
            frac_r = math.sqrt((i + 0.5) / float(n_f)) * (arena_r - ball_r - 30.0)
            ang = i * 2.399963229728653
            dist = frac_r
        else:
            ang = (2 * math.pi * i) / n_f + rng.uniform(-0.07, 0.07)
            if arena_mode == "center_saw":
                dist = rng.uniform(190, 355)
            elif arena_mode == "square_cage":
                dist = rng.uniform(110, 310)
            else:
                dist = rng.uniform(115, 310)
        spd = rng.uniform(340, 480) if is_mega else rng.uniform(340, 510)
        vang = rng.uniform(0, 2 * math.pi)
        sp_bgr, sp_mask = make_fighter_sprite(pack_key, fspec, ball_r)
        warriors.append({
            "spec": fspec,
            "id": fid,
            "name": name,
            "rgb": c1,
            "bgr": (c1[2], c1[1], c1[0]),
            "x": cx + math.cos(ang) * dist,
            "y": cy + math.sin(ang) * dist,
            "vx": math.cos(vang) * spd,
            "vy": math.sin(vang) * spd,
            "sprite": sp_bgr,
            "mask": sp_mask,
            "alive": True,
            "falling": False,
        })

    # Arena dynamic state
    rot_ang = rng.uniform(0, 360)
    rot_speed = 68.0
    gap_half = 23.0
    danger_half = 17.5
    perim_pos = 0.0
    saw_spin = 0.0

    sparks = []
    sound_events = []
    elim_count = 0
    last_elim_name = ""
    ticker_cache = None
    ticker_key = None
    shake = 0.0
    winner = None
    winner_time = None
    win_sprite = None
    celebration = None
    melody = MELODIES[ep % len(MELODIES)]
    legend_cache = None
    legend_alive_key = None
    leg_x1 = (W - 936) // 2
    leg_y1 = 1074 if is_16_grid else 1130

    raw_mp4 = WORK_DIR / f"br_{pack_key}_{arena_mode}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS
    substeps = 4
    sub_dt = dt / substeps

    def eliminate_warrior(w, t_sec: float, drop_out: bool = False):
        nonlocal elim_count, shake, last_elim_name
        w["alive"] = False
        if drop_out:
            w["falling"] = True
        elim_count += 1
        last_elim_name = w["name"]
        shake = 10.0 if is_mega else 14.0
        freq = melody[elim_count % len(melody)]
        sound_events.append((t_sec, "elim", freq))
        for _s in range(34):
            sa = rng.uniform(0, 2 * math.pi)
            sp = rng.uniform(150, 720)
            sparks.append([w["x"], w["y"], math.cos(sa) * sp, math.sin(sa) * sp, 0.70, 0.70, w["bgr"]])

    print(f"[Battle Royale PRO | {pack_key} | {arena_mode} | {theme.upper()}] Rendering 60 FPS Ep #{ep}...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt

            # Update falling warriors (for escape_gap visual tumble!)
            for w in warriors:
                if w["falling"]:
                    w["vy"] += 1550.0 * dt
                    w["x"] += w["vx"] * dt
                    w["y"] += w["vy"] * dt
                    if w["y"] > H + 120 or w["x"] < -120 or w["x"] > W + 120:
                        w["falling"] = False

            if winner is None:
                # Smooth 44-second escalating pacing: steady eliminations across 0..34s, tense finale at ~35-40s!
                alive_now = sum(1 for x in warriors if x["alive"])
                late_boost = max(0.0, t_sec - 32.0)

                if arena_mode == "escape_gap":
                    if is_mega:
                        shrink_r = 2.4 if t_sec < 24.0 else (4.8 if t_sec < 33.0 else 8.2)
                        base_gap = 15.5 + t_sec * 0.44 + late_boost * 2.4
                    elif t_sec < 20.0:
                        shrink_r = 1.6
                        base_gap = 10.5 + t_sec * 0.20
                    elif t_sec < 33.0:
                        shrink_r = 3.6
                        base_gap = 14.5 + (t_sec - 20.0) * 0.45
                    else:
                        shrink_r = 7.8
                        base_gap = 20.4 + late_boost * 2.2

                    if alive_now <= 2 and t_sec < 31.0:
                        base_gap = min(base_gap, 9.5)
                    elif alive_now <= 3 and t_sec < 24.0:
                        base_gap = min(base_gap, 11.0)

                    arena_r = max(195.0, arena_r - shrink_r * dt)
                    final_boost = 1.28 if alive_now <= 3 else 1.0
                    rot_speed = (54.0 + t_sec * 1.9) * final_boost
                    gap_half = min(40.0, base_gap)
                elif arena_mode == "polygon_hex":
                    shrink_r = 5.5 if t_sec < 11.0 else (9.0 if t_sec < 16.5 else 13.5)
                    arena_r = max(175.0, arena_r - shrink_r * dt)
                    rot_speed = 42.0 + t_sec * 2.4
                elif arena_mode == "center_saw":
                    shrink_r = 6.2 if t_sec < 11.0 else (9.5 if t_sec < 16.5 else 13.0)
                    arena_r = max(215.0, arena_r - shrink_r * dt)
                    saw_r = min(132.0, 76.0 + t_sec * 1.85 + late_boost * 3.8)
                    saw_spin = (saw_spin + (240.0 + t_sec * 12.0) * dt) % 360.0
                elif arena_mode == "square_cage":
                    shrink_sq = 5.5 if t_sec < 11.0 else (9.0 if t_sec < 16.5 else 13.0)
                    sq_half = max(155.0, sq_half - shrink_sq * dt)
                    perim_spd = 720.0 + t_sec * 36.0
                    perim_pos = (perim_pos + perim_spd * dt) % (8.0 * sq_half)
                else:  # circle_blade
                    shrink_r = 5.4 if t_sec < 11.0 else (8.0 if t_sec < 16.5 else 13.0)
                    arena_r = max(130.0, arena_r - shrink_r * dt)
                    rot_speed = 78.0 + t_sec * 4.8
                    danger_half = min(32.0, 17.5 + (t_sec - 11.0) * 0.65 + late_boost * 1.8) if t_sec > 11.0 else 17.5

                for _ in range(substeps):
                    rot_ang = (rot_ang + rot_speed * sub_dt) % 360.0

                    # Precompute hex vertices if polygon_hex
                    hex_verts = None
                    if arena_mode == "polygon_hex":
                        hex_verts = [
                            (cx + math.cos(math.radians(rot_ang + k * 60.0)) * arena_r,
                             cy + math.sin(math.radians(rot_ang + k * 60.0)) * arena_r)
                            for k in range(6)
                        ]
                        hazard_edges = {0} if t_sec < 14.5 else ({0, 3} if t_sec < 19.0 else {0, 2, 4})

                    for w in warriors:
                        if not w["alive"]:
                            continue
                        if arena_mode == "escape_gap":
                            w["vy"] += 420.0 * sub_dt
                        w["x"] += w["vx"] * sub_dt
                        w["y"] += w["vy"] * sub_dt

                        cur_alive_cnt = sum(1 for x in warriors if x["alive"])

                        if arena_mode == "escape_gap":
                            dx, dy = w["x"] - cx, w["y"] - cy
                            dist = math.hypot(dx, dy)
                            if dist >= arena_r - ball_r and dist > 1e-6:
                                ang_deg = math.degrees(math.atan2(dy, dx)) % 360.0
                                diff = (ang_deg - rot_ang + 180.0) % 360.0 - 180.0
                                if abs(diff) <= gap_half and cur_alive_cnt > 1 and t_sec > 2.2:
                                    if dist > arena_r + ball_r * 0.18:
                                        eliminate_warrior(w, t_sec, drop_out=True)
                                    continue
                                else:
                                    nx, ny = dx / dist, dy / dist
                                    w["x"] = cx + nx * (arena_r - ball_r)
                                    w["y"] = cy + ny * (arena_r - ball_r)
                                    dot = w["vx"] * nx + w["vy"] * ny
                                    if dot > 0:
                                        w["vx"] = (w["vx"] - 2.0 * dot * nx) * 1.005
                                        w["vy"] = (w["vy"] - 2.0 * dot * ny) * 1.005

                        elif arena_mode == "circle_blade":
                            dx, dy = w["x"] - cx, w["y"] - cy
                            dist = math.hypot(dx, dy)
                            if dist >= arena_r - ball_r and dist > 1e-6:
                                ang_deg = math.degrees(math.atan2(dy, dx)) % 360.0
                                diff = (ang_deg - rot_ang + 180.0) % 360.0 - 180.0
                                if abs(diff) <= danger_half and cur_alive_cnt > 1 and t_sec > 1.2:
                                    eliminate_warrior(w, t_sec)
                                    continue
                                nx, ny = dx / dist, dy / dist
                                w["x"] = cx + nx * (arena_r - ball_r)
                                w["y"] = cy + ny * (arena_r - ball_r)
                                dot = w["vx"] * nx + w["vy"] * ny
                                if dot > 0:
                                    w["vx"] = (w["vx"] - 2.0 * dot * nx) * 1.004
                                    w["vy"] = (w["vy"] - 2.0 * dot * ny) * 1.004

                        elif arena_mode == "center_saw":
                            dx, dy = w["x"] - cx, w["y"] - cy
                            dist = math.hypot(dx, dy)
                            # Center buzzsaw hit check
                            if dist <= saw_r + ball_r * 0.78 and cur_alive_cnt > 1 and t_sec > 1.2:
                                eliminate_warrior(w, t_sec)
                                continue
                            elif dist < saw_r + ball_r and dist > 1e-6:
                                # Keep final survivor bouncing safely off center saw
                                nx, ny = dx / dist, dy / dist
                                w["x"] = cx + nx * (saw_r + ball_r)
                                w["y"] = cy + ny * (saw_r + ball_r)
                                dot = w["vx"] * nx + w["vy"] * ny
                                if dot < 0:
                                    w["vx"] -= 2.0 * dot * nx
                                    w["vy"] -= 2.0 * dot * ny
                            # Outer ring bounce
                            if dist >= arena_r - ball_r and dist > 1e-6:
                                nx, ny = dx / dist, dy / dist
                                w["x"] = cx + nx * (arena_r - ball_r)
                                w["y"] = cy + ny * (arena_r - ball_r)
                                dot = w["vx"] * nx + w["vy"] * ny
                                if dot > 0:
                                    w["vx"] = (w["vx"] - 2.0 * dot * nx) * 1.004
                                    w["vy"] = (w["vy"] - 2.0 * dot * ny) * 1.004

                        elif arena_mode == "polygon_hex" and hex_verts is not None:
                            for ei in range(6):
                                x1, y1 = hex_verts[ei]
                                x2, y2 = hex_verts[(ei + 1) % 6]
                                # Outward normal of edge from center
                                mx, my = (x1 + x2) * 0.5 - cx, (y1 + y2) * 0.5 - cy
                                mln = math.hypot(mx, my) + 1e-6
                                enx, eny = mx / mln, my / mln
                                proj = (w["x"] - cx) * enx + (w["y"] - cy) * eny
                                apothem = arena_r * math.cos(math.pi / 6.0)
                                if proj >= apothem - ball_r:
                                    if ei in hazard_edges and cur_alive_cnt > 1 and t_sec > 1.2:
                                        eliminate_warrior(w, t_sec)
                                        break
                                    w["x"] -= enx * (proj - (apothem - ball_r))
                                    w["y"] -= eny * (proj - (apothem - ball_r))
                                    dot = w["vx"] * enx + w["vy"] * eny
                                    if dot > 0:
                                        w["vx"] = (w["vx"] - 2.0 * dot * enx) * 1.004
                                        w["vy"] = (w["vy"] - 2.0 * dot * eny) * 1.004

                        elif arena_mode == "square_cage":
                            x_min, x_max = cx - sq_half, cx + sq_half
                            y_min, y_max = cy - sq_half, cy + sq_half
                            side_len = 2.0 * sq_half
                            laser_len = side_len * (0.42 if t_sec < 15.0 else min(0.88, 0.42 + (t_sec - 15.0) * 0.08))
                            hit_wall = None
                            hit_coord = 0.0

                            if w["x"] <= x_min + ball_r:
                                w["x"] = x_min + ball_r
                                w["vx"] = abs(w["vx"])
                                hit_wall = 3
                                hit_coord = 3 * side_len + (y_max - w["y"])
                            elif w["x"] >= x_max - ball_r:
                                w["x"] = x_max - ball_r
                                w["vx"] = -abs(w["vx"])
                                hit_wall = 1
                                hit_coord = side_len + (w["y"] - y_min)
                            if w["y"] <= y_min + ball_r:
                                w["y"] = y_min + ball_r
                                w["vy"] = abs(w["vy"])
                                hit_wall = 0
                                hit_coord = w["x"] - x_min
                            elif w["y"] >= y_max - ball_r:
                                w["y"] = y_max - ball_r
                                w["vy"] = -abs(w["vy"])
                                hit_wall = 2
                                hit_coord = 2 * side_len + (x_max - w["x"])

                            if hit_wall is not None and cur_alive_cnt > 1 and t_sec > 1.2:
                                perim_total = 4.0 * side_len
                                d_p = (hit_coord - perim_pos + perim_total * 0.5) % perim_total - perim_total * 0.5
                                if abs(d_p) <= laser_len * 0.5:
                                    eliminate_warrior(w, t_sec)
                                    continue

                        if not w["alive"]:
                            continue
                        # Speed regulation keeps motion energetic & readable
                        spd = math.hypot(w["vx"], w["vy"])
                        max_s = 700.0 + t_sec * 7.5
                        min_s = 365.0
                        if spd > max_s:
                            w["vx"] *= max_s / spd
                            w["vy"] *= max_s / spd
                        elif spd < min_s:
                            w["vx"] *= min_s / max(1.0, spd)
                            w["vy"] *= min_s / max(1.0, spd)

                    # Elastic warrior-vs-warrior collisions
                    cur_alive = [w for w in warriors if w["alive"]]
                    n_al = len(cur_alive)
                    min_d = ball_r * 2.0
                    for i in range(n_al):
                        for j in range(i + 1, n_al):
                            a, b = cur_alive[i], cur_alive[j]
                            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                            d2 = dx * dx + dy * dy
                            if d2 < min_d * min_d and d2 > 1e-6:
                                dist = math.sqrt(d2)
                                nx, ny = dx / dist, dy / dist
                                ov = (min_d - dist) * 0.5
                                a["x"] -= nx * ov
                                a["y"] -= ny * ov
                                b["x"] += nx * ov
                                b["y"] += ny * ov
                                rvx, rvy = b["vx"] - a["vx"], b["vy"] - a["vy"]
                                vel_n = rvx * nx + rvy * ny
                                if vel_n < 0:
                                    imp = -vel_n * 1.01
                                    a["vx"] -= imp * nx
                                    a["vy"] -= imp * ny
                                    b["vx"] += imp * nx
                                    b["vy"] += imp * ny
                                    if rng.random() < 0.22:
                                        sound_events.append((t_sec, "hit", rng.uniform(320, 620)))

                alive_list = [w for w in warriors if w["alive"]]
                if len(alive_list) == 1:
                    winner = alive_list[0]
                    winner_time = t_sec
                    win_sprite = make_fighter_sprite(pack_key, winner["spec"], 124)
                    wy_spot = 640 if is_16_grid else 680
                    celebration = VictoryCelebration(cx, wy_spot, seed=ep * 997 + 13)
                    sound_events.append((t_sec, "win", 523.25))
                    shake = 26.0
                    for _s in range(110):
                        sa = rng.uniform(0, 2 * math.pi)
                        sp = rng.uniform(180, 960)
                        sparks.append([winner["x"], winner["y"], math.cos(sa) * sp, math.sin(sa) * sp, 1.4, 1.4, ring_bgr])

            # ------------------------------------------------------------------
            # Draw Frame
            # ------------------------------------------------------------------
            frame = bg_base.copy()
            sx = int(rng.uniform(-shake, shake)) if shake > 0.5 else 0
            sy = int(rng.uniform(-shake, shake)) if shake > 0.5 else 0
            shake = max(0.0, shake - 58.0 * dt)
            dcx, dcy = cx + sx, cy + sy

            if arena_mode == "escape_gap":
                ar_i = int(arena_r)
                # Subtle ghost ring + bold glowing ring with open exit gap!
                cv2.circle(frame, (dcx, dcy), ar_i, tuple(int(c * 0.16) for c in ring_bgr), 3, cv2.LINE_AA)
                cv2.ellipse(frame, (dcx, dcy), (ar_i, ar_i), 0, rot_ang + gap_half, rot_ang + 360.0 - gap_half, ring_bgr, 12, cv2.LINE_AA)
                # Glowing red gate posts framing the exit gap
                for edge_a in (rot_ang - gap_half, rot_ang + gap_half):
                    rad = math.radians(edge_a)
                    ex = int(dcx + math.cos(rad) * ar_i)
                    ey = int(dcy + math.sin(rad) * ar_i)
                    cv2.circle(frame, (ex, ey), 14, blade_bgr, -1, cv2.LINE_AA)
                    cv2.circle(frame, (ex, ey), 7, (255, 255, 255), -1, cv2.LINE_AA)

            elif arena_mode == "polygon_hex":
                verts = [
                    (int(dcx + math.cos(math.radians(rot_ang + k * 60.0)) * arena_r),
                     int(dcy + math.sin(math.radians(rot_ang + k * 60.0)) * arena_r))
                    for k in range(6)
                ]
                hazard_edges = {0} if t_sec < 14.5 else ({0, 3} if t_sec < 19.0 else {0, 2, 4})
                for ei in range(6):
                    p1, p2 = verts[ei], verts[(ei + 1) % 6]
                    if ei in hazard_edges:
                        cv2.line(frame, p1, p2, blade_bgr, 22, cv2.LINE_AA)
                        cv2.line(frame, p1, p2, (200, 200, 255), 5, cv2.LINE_AA)
                    else:
                        cv2.line(frame, p1, p2, ring_bgr, 10, cv2.LINE_AA)
                for vx, vy in verts:
                    cv2.circle(frame, (vx, vy), 9, (255, 255, 255), -1, cv2.LINE_AA)

            elif arena_mode == "center_saw":
                ar_i = int(arena_r)
                cv2.circle(frame, (dcx, dcy), ar_i + 10, tuple(int(c * 0.25) for c in ring_bgr), 3, cv2.LINE_AA)
                cv2.circle(frame, (dcx, dcy), ar_i, ring_bgr, 10, cv2.LINE_AA)
                draw_spinning_saw(frame, dcx, dcy, saw_r, saw_spin, ring_bgr)

            elif arena_mode == "square_cage":
                sh = int(sq_half)
                x1, y1, x2, y2 = dcx - sh, dcy - sh, dcx + sh, dcy + sh
                cv2.rectangle(frame, (x1 - 8, y1 - 8), (x2 + 8, y2 + 8), tuple(int(c * 0.22) for c in ring_bgr), 3)
                cv2.rectangle(frame, (x1, y1), (x2, y2), ring_bgr, 9)
                # Draw sweeping red laser segment along perimeter
                side_len = 2.0 * sq_half
                perim_total = 4.0 * side_len
                laser_len = side_len * (0.42 if t_sec < 15.0 else min(0.88, 0.42 + (t_sec - 15.0) * 0.08))

                def perim_pt(s_val: float):
                    s_val = s_val % perim_total
                    if s_val < side_len:
                        return int(x1 + s_val), y1
                    elif s_val < 2 * side_len:
                        return x2, int(y1 + (s_val - side_len))
                    elif s_val < 3 * side_len:
                        return int(x2 - (s_val - 2 * side_len)), y2
                    else:
                        return x1, int(y2 - (s_val - 3 * side_len))

                n_seg = 18
                for si in range(n_seg):
                    p_a = perim_pt(perim_pos - laser_len * 0.5 + laser_len * (si / n_seg))
                    p_b = perim_pt(perim_pos - laser_len * 0.5 + laser_len * ((si + 1) / n_seg))
                    cv2.line(frame, p_a, p_b, blade_bgr, 22, cv2.LINE_AA)
                    cv2.line(frame, p_a, p_b, (210, 210, 255), 5, cv2.LINE_AA)

            else:  # circle_blade
                ar_i = int(arena_r)
                cv2.circle(frame, (dcx, dcy), ar_i + 10, tuple(int(c * 0.28) for c in ring_bgr), 3, cv2.LINE_AA)
                cv2.circle(frame, (dcx, dcy), ar_i, ring_bgr, 9, cv2.LINE_AA)
                cv2.ellipse(frame, (dcx, dcy), (ar_i, ar_i), 0, rot_ang - danger_half, rot_ang + danger_half, blade_bgr, 22, cv2.LINE_AA)
                for edge_a in (rot_ang - danger_half, rot_ang + danger_half):
                    rad = math.radians(edge_a)
                    cv2.circle(frame, (int(dcx + math.cos(rad) * ar_i), int(dcy + math.sin(rad) * ar_i)), 13, (130, 130, 255), -1, cv2.LINE_AA)

            # Alive + tumbling-out warriors
            for w in warriors:
                if w["alive"] or w["falling"]:
                    blit_sprite(frame, w["sprite"], w["mask"], int(w["x"]) + sx, int(w["y"]) + sy)

            # Sparks
            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[4] -= dt
                if sp[4] > 0:
                    al = sp[4] / sp[5]
                    cv2.circle(frame, (int(sp[0]) + sx, int(sp[1]) + sy), max(2, int(8 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            frame = apply_fast_bloom(frame, strength=0.42)
            # Ultra-fast masked HUD composite (only touches top/bottom HUD rows!)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            comp = frame

            # Live FLAGS LEFT + Red OUT Elimination Ticker (50-Country Mega Format!)
            if is_mega:
                alive_cnt_now = sum(1 for w in warriors if w["alive"])
                tk_now = (alive_cnt_now, last_elim_name, elim_count)
                if tk_now != ticker_key:
                    ticker_key = tk_now
                    tk_im = Image.new("RGBA", (860, 108), (0, 0, 0, 0))
                    tk_d = ImageDraw.Draw(tk_im)
                    tk_d.rounded_rectangle([0, 6, 320, 92], radius=22, fill=(14, 24, 44, 232), outline=(*accent_rgb, 235), width=2)
                    draw_centered_text(tk_d, 160, 18, "FLAGS LEFT", font("mono", 18), (*accent_rgb, 235))
                    draw_centered_text(tk_d, 160, 42, f"{alive_cnt_now} / {n_f}", font("display", 34), (255, 255, 255, 255))
                    tk_d.rounded_rectangle([340, 6, 860, 92], radius=22, fill=(48, 14, 22, 235), outline=(255, 76, 98, 240), width=2)
                    out_hdr = f"OUT ({elim_count}/{n_f - 1})" if last_elim_name else "WAITING FOR 1ST DROP..."
                    draw_centered_text(tk_d, 600, 18, out_hdr, font("mono", 18), (255, 130, 145, 240))
                    draw_centered_text(tk_d, 600, 44, (last_elim_name or "GET READY!")[:18], font("display", 30), (255, 255, 255, 255))
                    tk_arr = np.asarray(tk_im, dtype=np.float32)
                    tk_a = tk_arr[:, :, 3:4] / 255.0
                    ticker_cache = (tk_arr[:, :, [2, 1, 0]] * tk_a, 1.0 - tk_a)
                tx0, ty0 = (W - 860) // 2, 1152
                roi_t = comp[ty0 : ty0 + 108, tx0 : tx0 + 860]
                comp[ty0 : ty0 + 108, tx0 : tx0 + 860] = (roi_t.astype(np.float32) * ticker_cache[1] + ticker_cache[0]).astype(np.uint8)

            # Universal live survivor legend strip for <=16 packs (only rebuilt on elimination -> 0 FPS overhead!)
            elif has_legend:
                cur_alive_ids = frozenset(w["id"] for w in warriors if w["alive"])
                if cur_alive_ids != legend_alive_key:
                    legend_alive_key = cur_alive_ids
                    l_bgr, l_a = build_live_legend_strip(theme, canonical_order, cur_alive_ids, mini_icons)
                    legend_cache = (l_bgr * l_a, 1.0 - l_a)
                lh, lw = legend_cache[0].shape[:2]
                roi = comp[leg_y1 : leg_y1 + lh, leg_x1 : leg_x1 + lw]
                comp[leg_y1 : leg_y1 + lh, leg_x1 : leg_x1 + lw] = (
                    roi.astype(np.float32) * legend_cache[1] + legend_cache[0]
                ).astype(np.uint8)

            # Epic winner spotlight, fireworks, confetti, golden crown & banner!
            if winner is not None and win_sprite is not None and celebration is not None:
                wy_spot = 640 if is_16_grid else 680
                celebration.update_and_draw(
                    comp=comp,
                    wt=max(0.0, t_sec - (winner_time or t_sec)),
                    dt=dt,
                    theme=theme,
                    win_sprite=win_sprite,
                    eyebrow=win_eb,
                    winner_name=winner["name"],
                    accent_rgb=accent_rgb,
                    ring_bgr=ring_bgr,
                    spot_y=wy_spot,
                    banner_y=915 if is_16_grid else 955,
                )

            proc.stdin.write(comp.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Synthesize audio
    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    for ev_t, kind, freq in sound_events:
        if kind == "elim":
            clip = synth_explosion_chord(freq, 0.65)
            gain = 0.72
        elif kind == "win":
            clip = synth_victory_fanfare()
            gain = 1.45
        else:
            clip = synth_pop_click(freq)
            gain = 0.26
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"01_br_{pack_key}_{arena_mode}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    sample_names = [w["name"] for w in warriors[:2]]
    vs_str = f"{sample_names[0]} vs {sample_names[1]}" if len(sample_names) >= 2 else pack_key.replace("_", " ").title()
    dyn_title = f"{t1}: {vs_str} — Only 1 Survives! #shorts"[:96]
    dyn_caption = (
        f"Where did YOUR pick go out? Comment your favorite before the final spin!\n\n"
        f"#shorts #physics #battleroyale #simulation #satisfying"
    )
    write_video_meta(out_mp4, dyn_title, dyn_caption, {"pack": pack_key, "arena": arena_mode, "theme": theme})
    wt_str = f"{winner_time:.1f}s ({winner['name']})" if winner else "TIME UP"
    print(f"[Battle Royale PRO | {pack_key} | {arena_mode} | {theme.upper()}] DONE -> {out_mp4} | Finish: {wt_str}")


if __name__ == "__main__":
    main()
