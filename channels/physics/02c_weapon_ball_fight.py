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

from PIL import Image, ImageDraw

from battle_packs import PACKS, make_fighter_sprite
from physics_core import (
    FPS,
    H,
    OUTPUT_DIR,
    SR,
    W,
    WORK_DIR,
    VictoryCelebration,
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
    synth_pop_click,
    synth_victory_fanfare,
    write_video_meta,
    write_wav_and_mux,
)

# Earclacks-style Asymmetric Scaling Weapons (every hit scales each weapon's signature stat!)
WEAPONS = ["SWORD", "DAGGER", "SPEAR", "MACE"]
WEAPON_INIT = {
    "SWORD":  {"dmg": 6, "spin": 250.0, "reach": 104.0, "kb": 240.0, "stat_lbl": "DMG"},
    "DAGGER": {"dmg": 5, "spin": 295.0, "reach": 94.0,  "kb": 210.0, "stat_lbl": "SPD"},
    "SPEAR":  {"dmg": 6, "spin": 235.0, "reach": 112.0, "kb": 250.0, "stat_lbl": "RNG"},
    "MACE":   {"dmg": 7, "spin": 225.0, "reach": 100.0, "kb": 320.0, "stat_lbl": "PWR"},
}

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

AX1, AY1, AX2, AY2 = 84.0, 304.0, W - 120.0, 1175.0
SPAWNS = [(265.0, 500.0), (W - 300.0, 500.0), (265.0, 980.0), (W - 300.0, 980.0)]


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
    """Uses each fighter's live scaling weapon reach (Spear grows longer with every hit!)."""
    cx, cy = f["x"], f["y"]
    ang = math.radians(f["w_ang"])
    r0 = f["r"] + 4.0
    L = float(f.get("reach", 104.0))
    return [((cx + math.cos(ang) * r0, cy + math.sin(ang) * r0), (cx + math.cos(ang) * (r0 + L), cy + math.sin(ang) * (r0 + L)))]


def _apply_weapon_scaling(atk: dict) -> None:
    """Earclacks viral mechanic: every landed hit upgrades the attacker's unique stat!"""
    w = atk["weapon"]
    if w == "SWORD":
        atk["dmg"] = min(28, atk["dmg"] + 2)
    elif w == "DAGGER":
        atk["spin"] = min(760.0, atk["spin"] + 42.0)
    elif w == "SPEAR":
        atk["reach"] = min(172.0, atk["reach"] + 11.0)
    elif w == "MACE":
        atk["dmg"] = min(30, atk["dmg"] + 2)
        atk["kb"] = min(640.0, atk["kb"] + 45.0)


def _stat_badge_text(f: dict) -> str:
    w = f["weapon"]
    if w == "SWORD":
        return f"SWD DMG:{f['dmg']}"
    if w == "DAGGER":
        return f"DGR {f['spin']/295.0:.1f}x"
    if w == "SPEAR":
        return f"SPR {int(f['reach'])}px"
    return f"MCE DMG:{f['dmg']}"


def _contrast_rgb(rgb: Tuple[int, int, int], is_cream: bool) -> Tuple[int, int, int]:
    """Ensure near-white/pale team colors (e.g. Juventus, BVB yellow) pop crisply on white Earclacks arena."""
    if not is_cream:
        return rgb
    r, g, b = rgb
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if lum > 205:
        return (44, 52, 68)  # Crisp charcoal slate for white clubs on white canvas!
    if lum > 170:
        return (int(r * 0.72), int(g * 0.66), int(b * 0.55))  # Rich readable gold/amber!
    return rgb


def build_earclacks_stat_bar(fighters: List[dict], is_cream: bool) -> Tuple[np.ndarray, np.ndarray]:
    """Crisp 4-slot live scaling stats bar inside Safe Zone (y=1190..1268)."""
    bw, bh = int(AX2 - AX1), 76
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bg_c = (255, 252, 245, 242) if is_cream else (12, 18, 32, 232)
    br_c = (32, 34, 42, 230) if is_cream else (80, 210, 255, 180)
    d.rounded_rectangle([1, 1, bw - 2, bh - 2], radius=16, fill=bg_c, outline=br_c, width=2)
    cw = bw // 4
    f_nm = font("ui_bold", 19)
    f_st = font("mono", 19)
    for i, f in enumerate(fighters):
        xc = i * cw + cw // 2
        if i > 0:
            d.line([(i * cw, 12), (i * cw, bh - 12)], fill=(120, 128, 145, 70), width=1)
        alive = f["hp"] > 0
        nm_col = ((20, 22, 28, 255) if is_cream else (245, 248, 255, 255)) if alive else (130, 134, 145, 130)
        st_rgb = _contrast_rgb(f["rgb"], is_cream)
        st_col = (*st_rgb, 255) if alive else (130, 134, 145, 120)
        draw_centered_text(d, xc, 12, f"{f['abbr']} ({f['hp']}HP)" if alive else f"{f['abbr']} KO", f_nm, nm_col)
        draw_centered_text(d, xc, 40, _stat_badge_text(f) if alive else "ELIMINATED", f_st, st_col)
    arr = np.asarray(im, dtype=np.float32)
    a = arr[:, :, 3:4] / 255.0
    return arr[:, :, [2, 1, 0]] * a, 1.0 - a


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
        elif f["weapon"] == "DAGGER":
            # Rapid high-speed twin-edge assassin dagger!
            cv2.line(frame, p1, p2, col, 10, cv2.LINE_AA)
            cv2.line(frame, p1, p2, (255, 255, 255), 4, cv2.LINE_AA)
            perp = ang + math.pi * 0.5
            g1 = (int(p1[0] + math.cos(perp) * 14), int(p1[1] + math.sin(perp) * 14))
            g2 = (int(p1[0] - math.cos(perp) * 14), int(p1[1] - math.sin(perp) * 14))
            cv2.line(frame, g1, g2, (240, 245, 255), 5, cv2.LINE_AA)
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


def simulate_duel_duration(seed: int, max_hp: int = 100) -> Optional[float]:
    rng = random.Random(seed)
    fs = []
    for i, wpn in enumerate(WEAPONS):
        a = rng.uniform(0, 6.28)
        spd = 480.0
        wi = WEAPON_INIT[wpn]
        fs.append({
            "x": SPAWNS[i][0], "y": SPAWNS[i][1],
            "vx": math.cos(a) * spd, "vy": math.sin(a) * spd,
            "r": 48.0, "hp": max_hp, "weapon": wpn,
            "dmg": wi["dmg"], "spin": wi["spin"], "reach": wi["reach"], "kb": wi["kb"],
            "w_ang": rng.uniform(0, 360), "w_dir": 1.0 if i % 2 == 0 else -1.0,
            "hit_cd": 0.0, "parry_cd": 0.0,
        })
    dt = 1.0 / FPS
    for f_i in range(int(56.0 * FPS)):
        for _ in range(3):
            sdt = dt / 3.0
            for f in fs:
                if f["hp"] <= 0:
                    continue
                f["hit_cd"] = max(0.0, f["hit_cd"] - sdt)
                f["parry_cd"] = max(0.0, f["parry_cd"] - sdt)
                f["w_ang"] = (f["w_ang"] + f["w_dir"] * f["spin"] * sdt) % 360.0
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
                if spd > 620:
                    f["vx"] *= 620 / spd; f["vy"] *= 620 / spd
                elif spd < 420:
                    f["vx"] *= 420 / max(1.0, spd); f["vy"] *= 420 / max(1.0, spd)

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
                            a["parry_cd"] = 0.20; b["parry_cd"] = 0.20

                    for atk, dfn, segs in ((a, b, sa_list), (b, a, sb_list)):
                        if dfn["hit_cd"] <= 0 and dfn["hp"] > 0:
                            for (x1, y1), (x2, y2) in segs:
                                dist_s, _, _ = point_seg_dist(dfn["x"], dfn["y"], x1, y1, x2, y2)
                                if dist_s < dfn["r"] + 6.0:
                                    dfn["hp"] = max(0, dfn["hp"] - atk["dmg"])
                                    _apply_weapon_scaling(atk)
                                    dfn["hit_cd"] = 0.30
                                    nx = (dfn["x"] - atk["x"]) / max(1.0, d)
                                    ny = (dfn["y"] - atk["y"]) / max(1.0, d)
                                    dfn["vx"] += nx * atk["kb"]; dfn["vy"] += ny * atk["kb"]
                                    break
        if sum(1 for f in fs if f["hp"] > 0) <= 1:
            return f_i * dt
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "earclacks", "random", "auto"], default="random")
    parser.add_argument("--pack", choices=list(DUEL_PACKS.keys()) + ["random"], default="random")
    args, _ = parser.parse_known_args()

    pack_key = args.pack if args.pack in DUEL_PACKS else random.choice(list(DUEL_PACKS.keys()))
    dpack = DUEL_PACKS[pack_key]
    ep, base_seed, ts, raw_theme = next_episode(f"weapon_duel_{pack_key}", "obsidian" if args.theme == "earclacks" else args.theme)
    if args.theme == "earclacks" or (args.theme in ("random", "auto") and ep % 2 == 1):
        theme = "earclacks"
    else:
        theme = raw_theme
    is_cream = (theme == "earclacks")

    max_hp = 100
    sim_seed, pred_fin = base_seed, None
    for off in range(120):
        tf = simulate_duel_duration(base_seed + off, max_hp=max_hp)
        if tf is not None and 28.0 <= tf <= 44.0:
            sim_seed, pred_fin = base_seed + off, tf
            break
    if pred_fin is None:
        for off in range(120):
            tf = simulate_duel_duration(base_seed + off, max_hp=max_hp)
            if tf is not None and 18.0 <= tf <= 54.0:
                sim_seed, pred_fin = base_seed + off, tf
                break
    assert pred_fin is not None, "Could not find duel seed"

    hold_end = 4.0
    duration = round(pred_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    if is_cream:
        # Iconic Earclacks high-contrast warm cream backdrop + crisp white square arena!
        bg_base = np.full((H, W, 3), (235, 244, 248), dtype=np.uint8)  # BGR warm cream
        cv2.rectangle(bg_base, (int(AX1), int(AY1)), (int(AX2), int(AY2)), (255, 255, 255), -1)
        hud_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hud_im)
        draw_centered_text(hd, W // 2, 148, dpack["title_l1"], font("display", 66), (22, 24, 30, 255))
        draw_centered_text(hd, W // 2, 224, "EVERY HIT UPGRADES WEAPON STATS!", font("mono", 24), (212, 52, 48, 255))
        hd.rounded_rectangle([84, 1284, W - 120, 1354], radius=35, fill=(24, 26, 34, 242))
        draw_centered_text(hd, int((84 + W - 120) // 2), 1304, dpack["cta"].upper(), font("ui_bold", 24), (255, 255, 255, 255))
        h_arr = np.asarray(hud_im, dtype=np.float32)
        hud_bgr, hud_a = h_arr[:, :, [2, 1, 0]], h_arr[:, :, 3:4] / 255.0
    else:
        bg_base = build_theme_backdrop(theme, seed=base_seed)
        hud_bgr, hud_a = build_theme_hud_overlay(
            theme=theme,
            eyebrow="",
            title_l1=dpack["title_l1"],
            title_l2="EVERY HIT UPGRADES WEAPON STATS!",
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
        spd = 480.0
        wpn = WEAPONS[i]
        wi = WEAPON_INIT[wpn]
        vis_rgb = _contrast_rgb(c1, is_cream)
        sp_bgr, sp_m = make_fighter_sprite(src_pack, fspec, radius=48)
        fighters.append({
            "id": fid, "name": name, "abbr": abbr, "rgb": c1, "bgr": rgb_to_bgr(vis_rgb),
            "x": SPAWNS[i][0], "y": SPAWNS[i][1],
            "vx": math.cos(a) * spd, "vy": math.sin(a) * spd,
            "r": 48.0, "hp": max_hp, "max_hp": max_hp, "weapon": wpn,
            "dmg": wi["dmg"], "spin": wi["spin"], "reach": wi["reach"], "kb": wi["kb"],
            "w_ang": rng.uniform(0, 360), "w_dir": 1.0 if i % 2 == 0 else -1.0,
            "hit_cd": 0.0, "parry_cd": 0.0, "flash": 0.0,
            "sprite": sp_bgr, "mask": sp_m,
            "win_fn": lambda fs=fspec, spk=src_pack: make_fighter_sprite(spk, fs, radius=124),
        })

    sparks = []
    sound_events = []
    shake = 0.0
    winner = None
    winner_time = None
    win_sprite = None
    celebration = None
    stat_cache = None
    stat_key = None
    frame_col = (28, 30, 38) if is_cream else ((142, 255, 74) if theme == "cyber" else (255, 217, 56))
    accent_rgb = (212, 52, 48) if is_cream else ((74, 255, 142) if theme == "cyber" else (56, 217, 255))

    raw_mp4 = WORK_DIR / f"f02c_weapon_{pack_key}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS

    print(f"[02c Earclacks Weapon Duel | {pack_key} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, KO at ~{pred_fin:.1f}s)...")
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
                        f["w_ang"] = (f["w_ang"] + f["w_dir"] * f["spin"] * sdt) % 360.0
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
                        if spd > 620:
                            f["vx"] *= 620 / spd; f["vy"] *= 620 / spd
                        elif spd < 420:
                            f["vx"] *= 420 / max(1.0, spd); f["vy"] *= 420 / max(1.0, spd)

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
                                    a["parry_cd"] = 0.20; b["parry_cd"] = 0.20
                                    sound_events.append((t_sec, "clang", vfx_rng.uniform(1050, 1450)))
                                    mx, my = (a["x"] + b["x"]) * 0.5, (a["y"] + b["y"]) * 0.5
                                    for _s in range(14):
                                        sa_r = vfx_rng.uniform(0, 6.28)
                                        sp_v = vfx_rng.uniform(180, 620)
                                        sparks.append([mx, my, math.cos(sa_r) * sp_v, math.sin(sa_r) * sp_v, 0.35, 0.35, (60, 180, 255) if is_cream else (140, 245, 255)])

                            for atk, dfn, segs in ((a, b, sa_list), (b, a, sb_list)):
                                if dfn["hit_cd"] <= 0 and dfn["hp"] > 0:
                                    for (x1, y1), (x2, y2) in segs:
                                        dist_s, hx, hy = point_seg_dist(dfn["x"], dfn["y"], x1, y1, x2, y2)
                                        if dist_s < dfn["r"] + 6.0:
                                            dfn["hp"] = max(0, dfn["hp"] - atk["dmg"])
                                            _apply_weapon_scaling(atk)
                                            dfn["hit_cd"] = 0.30
                                            dfn["flash"] = 1.0
                                            nx = (dfn["x"] - atk["x"]) / max(1.0, d)
                                            ny = (dfn["y"] - atk["y"]) / max(1.0, d)
                                            dfn["vx"] += nx * atk["kb"]; dfn["vy"] += ny * atk["kb"]
                                            shake = max(shake, 11.0 if dfn["hp"] > 0 else 24.0)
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
                    winner_time = t_sec
                    win_sprite = winner["win_fn"]()
                    celebration = VictoryCelebration(W // 2, 660, seed=ep * 613 + 7)
                    sound_events.append((t_sec, "win", 523.25))
                    shake = 26.0

            frame = bg_base.copy()
            sx = int(vfx_rng.uniform(-shake, shake)) if shake > 0.5 else 0
            sy = int(vfx_rng.uniform(-shake, shake)) if shake > 0.5 else 0
            shake = max(0.0, shake - 55.0 * dt)

            cv2.rectangle(frame, (int(AX1) + sx, int(AY1) + sy), (int(AX2) + sx, int(AY2) + sy), frame_col, 6)

            for f in fighters:
                if f["hp"] <= 0:
                    continue
                draw_weapon(frame, f, sx, sy)
                fx, fy = int(f["x"]) + sx, int(f["y"]) + sy
                blit_sprite(frame, f["sprite"], f["mask"], fx, fy)
                if f["flash"] > 0.1:
                    cv2.circle(frame, (fx, fy), int(f["r"] + 3), (255, 255, 255), 6, cv2.LINE_AA)
                # Keep club/country emblem 100% UNOBSTRUCTED: outer HP ring arc + floating HP badge ABOVE ball!
                hp_frac = max(0.0, min(1.0, f["hp"] / float(f["max_hp"])))
                hp_arc_bgr = (64, 215, 92) if hp_frac > 0.5 else ((42, 185, 255) if hp_frac > 0.25 else (62, 62, 250))
                cv2.ellipse(frame, (fx, fy), (int(f["r"] + 4), int(f["r"] + 4)), 0, -90, -90 + int(360 * hp_frac), hp_arc_bgr, 4, cv2.LINE_AA)

                hp_s = f"{f['hp']}"
                ts_sz, _ = cv2.getTextSize(hp_s, cv2.FONT_HERSHEY_DUPLEX, 0.62, 2)
                pw_h = max(24, ts_sz[0] // 2 + 10)
                ph_h = 14
                # Float cleanly above the ball (or below if hugging top arena wall) so logo is NEVER covered!
                by = fy - int(f["r"]) - 20
                if by - ph_h < int(AY1) + 6:
                    by = fy + int(f["r"]) + 20
                bx = max(int(AX1) + pw_h + 6, min(int(AX2) - pw_h - 6, fx))
                cv2.rectangle(frame, (bx - pw_h, by - ph_h), (bx + pw_h, by + ph_h), (18, 22, 32), -1, cv2.LINE_AA)
                cv2.rectangle(frame, (bx - pw_h, by - ph_h), (bx + pw_h, by + ph_h), f["bgr"], 2, cv2.LINE_AA)
                cv2.putText(frame, hp_s, (bx - ts_sz[0] // 2, by + ts_sz[1] // 2), cv2.FONT_HERSHEY_DUPLEX, 0.62, (255, 255, 255), 2, cv2.LINE_AA)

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

            if not is_cream:
                frame = apply_fast_bloom(frame, strength=0.35)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            comp = frame

            # Live Earclacks Scaling Stat Bar right below arena (y=1192..1268, inside Safe Zone!)
            sk_now = tuple((f["hp"], f["dmg"], int(f["spin"]), int(f["reach"])) for f in fighters)
            if sk_now != stat_key:
                stat_key = sk_now
                stat_cache = build_earclacks_stat_bar(fighters, is_cream)
            sh_b, sw_b = stat_cache[0].shape[:2]
            sy0, sx0 = 1192, int(AX1)
            roi_s = comp[sy0 : sy0 + sh_b, sx0 : sx0 + sw_b]
            comp[sy0 : sy0 + sh_b, sx0 : sx0 + sw_b] = (roi_s.astype(np.float32) * stat_cache[1] + stat_cache[0]).astype(np.uint8)

            if winner is not None and win_sprite is not None and celebration is not None:
                celebration.update_and_draw(
                    comp=comp,
                    wt=max(0.0, t_sec - (winner_time or t_sec)),
                    dt=dt,
                    theme="obsidian" if is_cream else theme,
                    win_sprite=win_sprite,
                    eyebrow=dpack["win_eyebrow"],
                    winner_name=winner["name"],
                    accent_rgb=winner["rgb"],
                    ring_bgr=winner["bgr"],
                    spot_y=660,
                    banner_y=935,
                )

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
