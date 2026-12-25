"""
Physics Format #2 (PRO LOCKED): Weapon Ball Duel — 4 Warriors Spinning Blade Arena!
(content-factory/channels/physics/02c_weapon_ball_fight.py)

Clean Minimal PRO HUD:
  - Zero top eyebrow pill, zero bottom HP box — spacious combat arena + crisp overhead HP bars + CTA!
  - Multi-Pack Automation (--pack clubs | countries | nba | cars | tech | random):
      Real club crests, country flags, NBA logos, car & tech brand emblems!
  - 4 Distinct Balanced Spinning Weapons: Laser Sword, Energy Axe, Twin Plasma Blades, Spiked Mace.
  - Weapon-vs-Weapon PARRY sparks + reverse spin + metallic clang; Weapon-vs-Body slash + knockback + KO!
  - 100% Fair, 42-68s natural duration (within 40s-2min rule), Themes A (obsidian) & C (cyber).
"""
import argparse
import math
import random
from typing import List, Optional, Tuple

import cv2
import numpy as np

from battle_packs import PACKS, make_fighter_sprite
from physics_core import (
    FPS,
    H,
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
    write_video_meta,
    write_wav_and_mux,
)

WEAPONS = ["SWORD", "AXE", "SPEAR", "MACE"]

DUEL_PACKS = {
    "clubs": {
        "source_pack": "football_ucl",
        "title_l1": "WEAPON BALL DUEL",
        "title_l2": "4 CLUBS  •  LAST SURVIVOR WINS!",
        "cta": "COMMENT YOUR CLUB — WHO WINS THE DUEL?",
        "win_eyebrow": "DUEL CHAMPION",
        "matchups": [
            ["gal", "fen", "rma", "bar"],
            ["mci", "liv", "bay", "psg"],
            ["ars", "bvb", "int", "juv"],
        ],
    },
    "countries": {
        "source_pack": "countries_eu",
        "title_l1": "WEAPON BALL DUEL",
        "title_l2": "4 COUNTRIES  •  LAST SURVIVOR WINS!",
        "cta": "COMMENT YOUR COUNTRY BEFORE IT'S KO'D!",
        "win_eyebrow": "DUEL CHAMPION",
        "matchups": [
            ["tr", "br", "us", "de"],
            ["fr", "es", "it", "gb"],
            ["ar", "pt", "jp", "nl"],
        ],
    },
    "nba": {
        "source_pack": "nba_teams",
        "title_l1": "NBA WEAPON DUEL",
        "title_l2": "4 TEAMS  •  LAST SURVIVOR WINS!",
        "cta": "COMMENT YOUR NBA TEAM — WHO TAKES IT?",
        "win_eyebrow": "NBA DUEL CHAMPION",
        "matchups": [
            ["lal", "bos", "gsw", "chi"],
            ["mia", "den", "mil", "dal"],
        ],
    },
    "cars": {
        "source_pack": "car_brands",
        "title_l1": "CAR BRANDS DUEL",
        "title_l2": "4 BRANDS  •  LAST SURVIVOR WINS!",
        "cta": "COMMENT YOUR DREAM CAR BRAND!",
        "win_eyebrow": "ULTIMATE CAR BRAND",
        "matchups": [
            ["ferrari", "lambo", "porsche", "bmw"],
            ["merc", "audi", "tesla", "bugatti"],
        ],
    },
    "tech": {
        "source_pack": "tech_gaming",
        "title_l1": "TECH GIANTS DUEL",
        "title_l2": "4 GIANTS  •  LAST SURVIVOR WINS!",
        "cta": "WHICH BRAND SURVIVES? COMMENT BELOW!",
        "win_eyebrow": "TECH DUEL CHAMPION",
        "matchups": [
            ["apple", "google", "nvidia", "ps"],
            ["xbox", "nintend", "steam", "youtube"],
        ],
    },
}

AX1, AY1, AX2, AY2 = 84.0, 310.0, W - 120.0, 1215.0
SPAWNS = [(275.0, 560.0), (W - 275.0, 560.0), (275.0, 1220.0), (W - 275.0, 1220.0)]


def rgb_to_bgr(rgb: tuple) -> tuple:
    return (rgb[2], rgb[1], rgb[0])


def point_seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        return math.hypot(px - x1, py - y1), x1, y1
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    cx, cy = x1 + t * dx, y1 + t * dy
    return math.hypot(px - cx, py - cy), cx, cy


def seg_seg_intersect(a1, a2, b1, b2):
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
    return (ccw(a1, b1, b2) != ccw(a2, b1, b2)) and (ccw(a1, a2, b1) != ccw(a1, a2, b2))


def synth_metal_clang(freq: float = 1180.0) -> np.ndarray:
    dur = 0.16
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 500.0)) * np.exp(-t * 24.0)
    return (0.55 * np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.41 * t) + 0.20 * np.sin(2 * np.pi * freq * 2.73 * t)) * env * 0.55


def weapon_segments(f: dict) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """All 4 weapons share IDENTICAL single-sided reach (106px) & hitbox for 100% mathematical fairness!"""
    cx, cy = f["x"], f["y"]
    ang = math.radians(f["w_ang"])
    r0 = f["r"] + 4.0
    L = 106.0
    return [((cx + math.cos(ang) * r0, cy + math.sin(ang) * r0), (cx + math.cos(ang) * (r0 + L), cy + math.sin(ang) * (r0 + L)))]


def draw_weapon(frame: np.ndarray, f: dict, sx: int, sy: int) -> None:
    ang = math.radians(f["w_ang"])
    col = f["bgr"]
    segs = weapon_segments(f)
    for (x1, y1), (x2, y2) in segs:
        p1, p2 = (int(x1) + sx, int(y1) + sy), (int(x2) + sx, int(y2) + sy)
        if f["weapon"] == "MACE":
            cv2.line(frame, p1, p2, (200, 210, 225), 7, cv2.LINE_AA)
            cv2.circle(frame, p2, 22, col, -1, cv2.LINE_AA)
            cv2.circle(frame, p2, 22, (255, 255, 255), 3, cv2.LINE_AA)
            for k in range(6):
                sa = ang + k * (math.pi / 3.0)
                sp = (int(p2[0] + math.cos(sa) * 30), int(p2[1] + math.sin(sa) * 30))
                cv2.line(frame, p2, sp, (255, 255, 255), 4, cv2.LINE_AA)
        elif f["weapon"] == "AXE":
            cv2.line(frame, p1, p2, (215, 225, 240), 8, cv2.LINE_AA)
            perp = ang + math.pi * 0.5
            h1 = (int(p2[0] + math.cos(perp) * 34), int(p2[1] + math.sin(perp) * 34))
            h2 = (int(p2[0] - math.cos(perp) * 34), int(p2[1] - math.sin(perp) * 34))
            cv2.line(frame, h1, h2, col, 16, cv2.LINE_AA)
            cv2.line(frame, h1, h2, (255, 255, 255), 4, cv2.LINE_AA)
        elif f["weapon"] == "SPEAR":
            # Sleek single-sided Energy Trident / Spear (identical reach to Sword/Axe/Mace!)
            cv2.line(frame, p1, p2, (215, 225, 240), 7, cv2.LINE_AA)
            perp = ang + math.pi * 0.5
            base_x = p2[0] - math.cos(ang) * 28
            base_y = p2[1] - math.sin(ang) * 28
            tip_pts = np.array([
                [p2[0] + int(math.cos(ang) * 10), p2[1] + int(math.sin(ang) * 10)],
                [int(base_x + math.cos(perp) * 18), int(base_y + math.sin(perp) * 18)],
                [int(base_x - math.cos(perp) * 18), int(base_y - math.sin(perp) * 18)],
            ], dtype=np.int32)
            cv2.fillPoly(frame, [tip_pts], col, cv2.LINE_AA)
            cv2.polylines(frame, [tip_pts], True, (255, 255, 255), 3, cv2.LINE_AA)
        else:
            # Laser Sword
            cv2.line(frame, p1, p2, col, 15, cv2.LINE_AA)
            cv2.line(frame, p1, p2, (255, 255, 255), 5, cv2.LINE_AA)
            perp = ang + math.pi * 0.5
            g1 = (int(p1[0] + math.cos(perp) * 19), int(p1[1] + math.sin(perp) * 19))
            g2 = (int(p1[0] - math.cos(perp) * 19), int(p1[1] - math.sin(perp) * 19))
            cv2.line(frame, g1, g2, (230, 238, 250), 6, cv2.LINE_AA)


def simulate_duel_duration(seed: int, max_hp: int = 120) -> Optional[float]:
    rng = random.Random(seed)
    fs = []
    for i, wpn in enumerate(WEAPONS):
        a = rng.uniform(0, 6.28)
        spd = 460.0
        fs.append({
            "x": SPAWNS[i][0], "y": SPAWNS[i][1],
            "vx": math.cos(a) * spd, "vy": math.sin(a) * spd,
            "r": 50.0, "hp": max_hp, "weapon": wpn,
            "w_ang": rng.uniform(0, 360), "w_dir": 1.0 if i % 2 == 0 else -1.0,
            "hit_cd": 0.0, "parry_cd": 0.0,
        })
    dt = 1.0 / FPS
    for f_i in range(int(76.0 * FPS)):
        for _ in range(3):
            sdt = dt / 3.0
            for f in fs:
                if f["hp"] <= 0:
                    continue
                f["hit_cd"] = max(0.0, f["hit_cd"] - sdt)
                f["parry_cd"] = max(0.0, f["parry_cd"] - sdt)
                f["w_ang"] = (f["w_ang"] + f["w_dir"] * 255.0 * sdt) % 360.0
                f["x"] += f["vx"] * sdt
                f["y"] += f["vy"] * sdt
                if f["x"] < AX1 + f["r"]:
                    f["x"] = AX1 + f["r"]; f["vx"] = abs(f["vx"])
                elif f["x"] > AX2 - f["r"]:
                    f["x"] = AX2 - f["r"]; f["vx"] = -abs(f["vx"])
                if f["y"] < AY1 + f["r"]:
                    f["y"] = AY1 + f["r"]; f["vy"] = abs(f["vy"])
                elif f["y"] > AY2 - f["r"]:
                    f["y"] = AY2 - f["r"]; f["vy"] = -abs(f["vy"])
                spd = math.hypot(f["vx"], f["vy"])
                if spd > 600:
                    f["vx"] *= 600 / spd; f["vy"] *= 600 / spd
                elif spd < 410:
                    f["vx"] *= 410 / max(1.0, spd); f["vy"] *= 410 / max(1.0, spd)

            live = [f for f in fs if f["hp"] > 0]
            for i in range(len(live)):
                for j in range(i + 1, len(live)):
                    a, b = live[i], live[j]
                    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                    d = math.hypot(dx, dy)
                    md = a["r"] + b["r"]
                    if d < md and d > 1e-6:
                        nx, ny = dx / d, dy / d
                        ov = (md - d) * 0.5
                        a["x"] -= nx * ov; a["y"] -= ny * ov
                        b["x"] += nx * ov; b["y"] += ny * ov
                        rvx, rvy = b["vx"] - a["vx"], b["vy"] - a["vy"]
                        vn = rvx * nx + rvy * ny
                        if vn < 0:
                            a["vx"] += vn * nx; a["vy"] += vn * ny
                            b["vx"] -= vn * nx; b["vy"] -= vn * ny

                    sa_list, sb_list = weapon_segments(a), weapon_segments(b)
                    if a["parry_cd"] <= 0 and b["parry_cd"] <= 0:
                        clashed = any(seg_seg_intersect(sa[0], sa[1], sb[0], sb[1]) for sa in sa_list for sb in sb_list)
                        if clashed:
                            a["w_dir"] *= -1.0; b["w_dir"] *= -1.0
                            a["parry_cd"] = 0.22; b["parry_cd"] = 0.22

                    for atk, dfn, segs in ((a, b, sa_list), (b, a, sb_list)):
                        if dfn["hit_cd"] <= 0 and dfn["hp"] > 0:
                            for (x1, y1), (x2, y2) in segs:
                                dist_s, _, _ = point_seg_dist(dfn["x"], dfn["y"], x1, y1, x2, y2)
                                if dist_s < dfn["r"] + 6.0:
                                    dfn["hp"] = max(0, dfn["hp"] - 8)
                                    dfn["hit_cd"] = 0.34
                                    nx = (dfn["x"] - atk["x"]) / max(1.0, d)
                                    ny = (dfn["y"] - atk["y"]) / max(1.0, d)
                                    dfn["vx"] += nx * 250.0; dfn["vy"] += ny * 250.0
                                    break
        if sum(1 for f in fs if f["hp"] > 0) <= 1:
            return f_i * dt
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--pack", choices=list(DUEL_PACKS.keys()) + ["random"], default="random")
    args, _ = parser.parse_known_args()

    pack_key = args.pack if args.pack in DUEL_PACKS else random.choice(list(DUEL_PACKS.keys()))
    dpack = DUEL_PACKS[pack_key]
    ep, base_seed, ts, theme = next_episode(f"weapon_duel_{pack_key}", args.theme)

    max_hp = 120
    sim_seed, pred_fin = base_seed, None
    for off in range(120):
        tf = simulate_duel_duration(base_seed + off, max_hp=max_hp)
        if tf is not None and 42.0 <= tf <= 72.0:
            sim_seed, pred_fin = base_seed + off, tf
            break
    if pred_fin is None:
        for off in range(120):
            tf = simulate_duel_duration(base_seed + off, max_hp=max_hp)
            if tf is not None and 32.0 <= tf <= 76.0:
                sim_seed, pred_fin = base_seed + off, tf
                break
    assert pred_fin is not None, "Could not find duel seed"

    hold_end = 4.2
    duration = round(pred_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    bg_base = build_theme_backdrop(theme, seed=base_seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1=dpack["title_l1"],
        title_l2=dpack["title_l2"],
        footer_cta=dpack["cta"],
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    src_pack = dpack["source_pack"]
    pack_by_id = {f[0]: f for f in PACKS[src_pack]["fighters"]}
    matchup_ids = random.Random(base_seed).choice(dpack["matchups"])

    rng = random.Random(sim_seed)
    vfx_rng = random.Random(sim_seed + 555)
    fighters = []
    for i, fid in enumerate(matchup_ids):
        fspec = pack_by_id[fid]
        _, name, abbr, c1, _, _ = fspec
        a = rng.uniform(0, 6.28)
        spd = 460.0
        sp_bgr, sp_m = make_fighter_sprite(src_pack, fspec, radius=50)
        fighters.append({
            "id": fid, "name": name, "rgb": c1, "bgr": rgb_to_bgr(c1),
            "x": SPAWNS[i][0], "y": SPAWNS[i][1],
            "vx": math.cos(a) * spd, "vy": math.sin(a) * spd,
            "r": 50.0, "hp": max_hp, "max_hp": max_hp, "weapon": WEAPONS[i],
            "w_ang": rng.uniform(0, 360), "w_dir": 1.0 if i % 2 == 0 else -1.0,
            "hit_cd": 0.0, "parry_cd": 0.0, "flash": 0.0,
            "sprite": sp_bgr, "mask": sp_m,
            "win_fn": lambda fs=fspec, spk=src_pack: make_fighter_sprite(spk, fs, radius=128),
        })

    sparks = []
    sound_events = []
    shake = 0.0
    winner = None
    win_sprite = None
    frame_col = (142, 255, 74) if theme == "cyber" else (255, 217, 56)

    raw_mp4 = WORK_DIR / f"f02c_weapon_{pack_key}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS

    print(f"[02c Weapon Duel PRO | {pack_key} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, KO at ~{pred_fin:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt

            if winner is None:
                for _ in range(3):
                    sdt = dt / 3.0
                    for f in fighters:
                        if f["hp"] <= 0:
                            continue
                        f["hit_cd"] = max(0.0, f["hit_cd"] - sdt)
                        f["parry_cd"] = max(0.0, f["parry_cd"] - sdt)
                        f["flash"] = max(0.0, f["flash"] - sdt * 5.0)
                        f["w_ang"] = (f["w_ang"] + f["w_dir"] * 255.0 * sdt) % 360.0
                        f["x"] += f["vx"] * sdt
                        f["y"] += f["vy"] * sdt
                        if f["x"] < AX1 + f["r"]:
                            f["x"] = AX1 + f["r"]; f["vx"] = abs(f["vx"])
                        elif f["x"] > AX2 - f["r"]:
                            f["x"] = AX2 - f["r"]; f["vx"] = -abs(f["vx"])
                        if f["y"] < AY1 + f["r"]:
                            f["y"] = AY1 + f["r"]; f["vy"] = abs(f["vy"])
                        elif f["y"] > AY2 - f["r"]:
                            f["y"] = AY2 - f["r"]; f["vy"] = -abs(f["vy"])
                        spd = math.hypot(f["vx"], f["vy"])
                        if spd > 600:
                            f["vx"] *= 600 / spd; f["vy"] *= 600 / spd
                        elif spd < 410:
                            f["vx"] *= 410 / max(1.0, spd); f["vy"] *= 410 / max(1.0, spd)

                    live = [f for f in fighters if f["hp"] > 0]
                    for i in range(len(live)):
                        for j in range(i + 1, len(live)):
                            a, b = live[i], live[j]
                            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                            d = math.hypot(dx, dy)
                            md = a["r"] + b["r"]
                            if d < md and d > 1e-6:
                                nx, ny = dx / d, dy / d
                                ov = (md - d) * 0.5
                                a["x"] -= nx * ov; a["y"] -= ny * ov
                                b["x"] += nx * ov; b["y"] += ny * ov
                                rvx, rvy = b["vx"] - a["vx"], b["vy"] - a["vy"]
                                vn = rvx * nx + rvy * ny
                                if vn < 0:
                                    a["vx"] += vn * nx; a["vy"] += vn * ny
                                    b["vx"] -= vn * nx; b["vy"] -= vn * ny

                            sa_list, sb_list = weapon_segments(a), weapon_segments(b)
                            if a["parry_cd"] <= 0 and b["parry_cd"] <= 0:
                                clashed = any(seg_seg_intersect(sa[0], sa[1], sb[0], sb[1]) for sa in sa_list for sb in sb_list)
                                if clashed:
                                    a["w_dir"] *= -1.0; b["w_dir"] *= -1.0
                                    a["parry_cd"] = 0.22; b["parry_cd"] = 0.22
                                    sound_events.append((t_sec, "clang", vfx_rng.uniform(1050, 1450)))
                                    mx, my = (a["x"] + b["x"]) * 0.5, (a["y"] + b["y"]) * 0.5
                                    for _s in range(14):
                                        sa_r = vfx_rng.uniform(0, 6.28)
                                        sp_v = vfx_rng.uniform(180, 620)
                                        sparks.append([mx, my, math.cos(sa_r) * sp_v, math.sin(sa_r) * sp_v, 0.35, 0.35, (140, 245, 255)])

                            for atk, dfn, segs in ((a, b, sa_list), (b, a, sb_list)):
                                if dfn["hit_cd"] <= 0 and dfn["hp"] > 0:
                                    for (x1, y1), (x2, y2) in segs:
                                        dist_s, hx, hy = point_seg_dist(dfn["x"], dfn["y"], x1, y1, x2, y2)
                                        if dist_s < dfn["r"] + 6.0:
                                            dfn["hp"] = max(0, dfn["hp"] - 8)
                                            dfn["hit_cd"] = 0.34
                                            dfn["flash"] = 1.0
                                            nx = (dfn["x"] - atk["x"]) / max(1.0, d)
                                            ny = (dfn["y"] - atk["y"]) / max(1.0, d)
                                            dfn["vx"] += nx * 250.0; dfn["vy"] += ny * 250.0
                                            shake = max(shake, 11.0 if dfn["hp"] > 0 else 22.0)
                                            if dfn["hp"] <= 0:
                                                sound_events.append((t_sec, "ko", 293.66))
                                                for _s in range(65):
                                                    sa_r = vfx_rng.uniform(0, 6.28)
                                                    sp_v = vfx_rng.uniform(180, 860)
                                                    sparks.append([dfn["x"], dfn["y"], math.cos(sa_r) * sp_v, math.sin(sa_r) * sp_v, 0.95, 0.95, dfn["bgr"]])
                                            else:
                                                sound_events.append((t_sec, "hit", 340.0 + dfn["hp"] * 2.5))
                                                for _s in range(18):
                                                    sa_r = vfx_rng.uniform(0, 6.28)
                                                    sp_v = vfx_rng.uniform(150, 560)
                                                    sparks.append([hx, hy, math.cos(sa_r) * sp_v, math.sin(sa_r) * sp_v, 0.42, 0.42, atk["bgr"]])
                                            break

                live = [f for f in fighters if f["hp"] > 0]
                if len(live) == 1:
                    winner = live[0]
                    win_sprite = winner["win_fn"]()
                    sound_events.append((t_sec, "win", 523.25))
                    shake = 22.0

            # Draw Frame (spacious arena, zero bottom HP box!)
            frame = bg_base.copy()
            sx = int(vfx_rng.uniform(-shake, shake)) if shake > 0.5 else 0
            sy = int(vfx_rng.uniform(-shake, shake)) if shake > 0.5 else 0
            shake = max(0.0, shake - 55.0 * dt)

            cv2.rectangle(frame, (int(AX1) + sx, int(AY1) + sy), (int(AX2) + sx, int(AY2) + sy), frame_col, 5)

            for f in fighters:
                if f["hp"] <= 0:
                    continue
                draw_weapon(frame, f, sx, sy)
                fx, fy = int(f["x"]) + sx, int(f["y"]) + sy
                blit_sprite(frame, f["sprite"], f["mask"], fx, fy)
                if f["flash"] > 0.1:
                    cv2.circle(frame, (fx, fy), int(f["r"] + 3), (255, 255, 255), 6, cv2.LINE_AA)
                # Crisp overhead health bar right above each warrior!
                bw_o, bh_o = 98, 13
                bx_o, by_o = fx - bw_o // 2, fy - int(f["r"]) - 24
                cv2.rectangle(frame, (bx_o, by_o), (bx_o + bw_o, by_o + bh_o), (16, 20, 32), -1)
                frac = max(0.0, f["hp"] / float(f["max_hp"]))
                hcol = (134, 245, 68) if frac > 0.5 else ((48, 204, 255) if frac > 0.25 else (82, 68, 255))
                cv2.rectangle(frame, (bx_o + 2, by_o + 2), (bx_o + 2 + int((bw_o - 4) * frac), by_o + bh_o - 2), hcol, -1)
                cv2.rectangle(frame, (bx_o, by_o), (bx_o + bw_o, by_o + bh_o), (235, 242, 252), 2)

            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[4] -= dt
                if sp[4] > 0:
                    al = sp[4] / sp[5]
                    cv2.circle(frame, (int(sp[0]) + sx, int(sp[1]) + sy), max(2, int(7 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            frame = apply_fast_bloom(frame, strength=0.38)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            comp = frame

            if winner is not None and win_sprite is not None:
                cv2.circle(comp, (W // 2, 680), 130, winner["bgr"], 8, cv2.LINE_AA)
                blit_sprite(comp, win_sprite[0], win_sprite[1], W // 2, 680)
                stamp_center_banner(comp, theme, dpack["win_eyebrow"], f"{winner['name']} WINS!", winner["rgb"], cy=945)

            proc.stdin.write(comp.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_h = -1.0
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 0.95
        elif kind == "ko":
            clip, gain = synth_explosion_chord(freq, 0.78), 0.88
        elif kind == "clang":
            if ev_t - last_h < 0.05:
                continue
            last_h = ev_t
            clip, gain = synth_metal_clang(freq), 0.45
        else:
            if ev_t - last_h < 0.04:
                continue
            last_h = ev_t
            clip, gain = synth_pop_click(freq), 0.55
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"02c_weapon_duel_{pack_key}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    fnames = [f["name"] for f in fighters[:4]]
    vs_s = " vs ".join(fnames[:2]) if len(fnames) >= 2 else dpack["title_l1"]
    dyn_title = f"{vs_s} — 4-Way Weapon Ball Duel! #shorts"[:96]
    dyn_caption = (
        f"{' vs '.join(fnames)} — who wins this physics weapon duel? Comment your pick!\n\n"
        f"#shorts #physics #weaponball #simulation #satisfying"
    )
    write_video_meta(out_mp4, dyn_title, dyn_caption, {"pack": pack_key, "theme": theme})
    print(f"[02c Weapon Duel PRO | {pack_key} | {theme.upper()}] DONE ({duration:.1f}s -> {winner['name']}) -> {out_mp4}")


if __name__ == "__main__":
    main()
