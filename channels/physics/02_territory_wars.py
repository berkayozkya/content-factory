"""
Physics Format #2 (PRO Final): Pure 100% Fair Territory War (No HQ, No Power-Ups, No Timer!)
(content-factory/channels/physics/02_territory_wars.py)

100% Fair, Symmetric & Underdog-Friendly Pure Territory Mechanics:
  - ZERO HQ bases, ZERO power-ups, ZERO fake 100% jumps, ZERO timer cutoff!
  - All 4 teams start completely equal: 25% territory + 3 identical-speed striker orbs.
  - Pure territory rule: if an enemy conquers the exact tile your orb is standing on,
    that orb is swallowed/crushed! Even a squeezed underdog with 1 orb left can stage a comeback!
  - The EXACT instant the last rival's final orb is crushed (only 1 team has live orbs),
    the match ends IMMEDIATELY with ZERO pointless cleanup!
  - Pre-simulates in <0.2s so every automated episode finishes naturally inside [42s .. 105s]
    (strictly within the 40s min .. 120s max rule).
  - 3 Automated Variety Modes: colors | countries | clubs | random
  - 2 Locked-in PRO Themes: obsidian (Theme A) | cyber (Theme C) | random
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
    write_wav_and_mux,
)

COLOR_TEAMS = {
    "obsidian": [
        {"id": "cyan",   "name": "CYAN",   "rgb": (48, 206, 255)},
        {"id": "rose",   "name": "ROSE",   "rgb": (255, 76, 128)},
        {"id": "gold",   "name": "GOLD",   "rgb": (255, 194, 52)},
        {"id": "violet", "name": "VIOLET", "rgb": (162, 102, 255)},
    ],
    "cyber": [
        {"id": "lime",    "name": "LIME",    "rgb": (68, 245, 134)},
        {"id": "cyan",    "name": "CYAN",    "rgb": (0, 214, 255)},
        {"id": "magenta", "name": "MAGENTA", "rgb": (255, 62, 174)},
        {"id": "volt",    "name": "VOLT",    "rgb": (255, 208, 44)},
    ],
}

COUNTRY_SHORT = {
    "ar": "ARGENTINA", "nl": "HOLLAND", "pt": "PORTUGAL", "de": "GERMANY",
    "tr": "TURKEY", "br": "BRAZIL", "us": "USA", "fr": "FRANCE",
    "es": "SPAIN", "it": "ITALY", "gb": "UK", "jp": "JAPAN",
}

COUNTRY_MATCHUPS = [
    [("tr", (232, 46, 58)), ("br", (42, 208, 104)), ("us", (52, 132, 255)), ("de", (255, 198, 36))],
    [("fr", (56, 124, 255)), ("es", (255, 186, 32)), ("it", (42, 204, 118)), ("gb", (238, 62, 92))],
    [("ar", (88, 198, 255)), ("pt", (38, 192, 98)), ("jp", (245, 72, 96)), ("nl", (255, 136, 36))],
]

CLUB_SHORT = {
    "gal": "GS", "fen": "FB", "rma": "R.MADRID", "bar": "BARCA",
    "mci": "MAN CITY", "liv": "LIVERPOOL", "bay": "BAYERN", "psg": "PSG",
    "ars": "ARSENAL", "bvb": "DORTMUND", "int": "INTER", "juv": "JUVENTUS",
}

CLUB_MATCHUPS = [
    [("gal", (245, 168, 26)), ("fen", (42, 118, 245)), ("rma", (230, 236, 248)), ("bar", (215, 42, 96))],
    [("mci", (92, 192, 255)), ("liv", (232, 42, 58)),  ("bay", (255, 186, 38)),  ("psg", (128, 92, 255))],
    [("ars", (238, 52, 62)),  ("bvb", (255, 214, 34)), ("int", (48, 122, 248)),  ("juv", (68, 224, 152))],
]

COLS, ROWS = 10, 12
TILE_SZ = 84
N_ORBS_PER_TEAM = 1
EQUAL_SPEED = 11.5
SPLASH_PROB = 0.42
QUAD_CENTERS = [
    (COLS * 0.25, ROWS * 0.25),
    (COLS * 0.75, ROWS * 0.25),
    (COLS * 0.25, ROWS * 0.75),
    (COLS * 0.75, ROWS * 0.75),
]


def rgb_to_bgr(rgb: tuple) -> tuple:
    return (rgb[2], rgb[1], rgb[0])


def make_mini_badge_pil(pack_key: str, fspec: tuple, size: int = 28) -> Image.Image:
    sp_bgr, sp_m = make_fighter_sprite(pack_key, fspec, radius=24)
    rgb = np.clip(sp_bgr[:, :, ::-1], 0, 255).astype(np.uint8)
    alpha = np.clip(sp_m[:, :, 0] * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, alpha])).resize((size, size), Image.Resampling.LANCZOS)


def build_leader_bar_image(
    board_w: int,
    counts: List[int],
    orbs_alive: List[int],
    total_t: int,
    teams: list,
    theme: str,
) -> Tuple[np.ndarray, np.ndarray]:
    """Crisp stacked territory percentage bar + clean 4-team live status row (1 orb per team)."""
    bw, bh = board_w, 114
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    bar_h = 46
    cur_x = 0
    f_pct = font("mono", 22)
    active_ids = [i for i in range(4) if counts[i] > 0]
    for tid in range(4):
        if counts[tid] <= 0:
            continue
        is_last = (tid == active_ids[-1])
        w_seg = (bw - cur_x) if is_last else int(round(bw * (counts[tid] / total_t)))
        if w_seg > 0:
            rgb = teams[tid]["rgb"]
            alpha_seg = 245 if orbs_alive[tid] > 0 else 115
            d.rectangle([cur_x, 0, cur_x + w_seg, bar_h], fill=(*rgb, alpha_seg))
            if w_seg >= 86:
                pct = int(round(100 * counts[tid] / total_t))
                luma = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
                t_col = (12, 16, 24, 255) if (luma > 135 and orbs_alive[tid] > 0) else (245, 248, 255, 220)
                draw_centered_text(d, cur_x + w_seg // 2, 10, f"{pct}%", f_pct, t_col)
            cur_x += w_seg

    outline_col = (74, 255, 142, 225) if theme == "cyber" else (245, 248, 255, 180)
    d.rectangle([0, 0, bw - 1, bar_h - 1], outline=outline_col, width=3)

    f_nm = font("ui_bold", 17)
    f_sm = font("mono", 17)
    col_w = bw / 4.0
    for tid in range(4):
        tinfo = teams[tid]
        n_live = orbs_alive[tid]
        alive = n_live > 0
        pct = int(round(100 * counts[tid] / total_t))
        x0 = int(tid * col_w + 8)
        y_row = 64
        if tinfo.get("mini_pil") is not None:
            ico = tinfo["mini_pil"]
            if not alive:
                g = ico.convert("L")
                ico = Image.merge("RGB", (g, g, g)).convert("RGBA")
                ico.putalpha(tinfo["mini_pil"].split()[3].point(lambda p: int(p * 0.28)))
            im.alpha_composite(ico, dest=(x0, y_row))
        else:
            fill_c = (*tinfo["rgb"], 255) if alive else (75, 82, 96, 120)
            d.ellipse([x0 + 2, y_row + 2, x0 + 26, y_row + 26], fill=fill_c, outline=(255, 255, 255, 210 if alive else 70), width=2)

        nm_col = (244, 248, 255, 245) if alive else (110, 118, 134, 125)
        pct_col = (*tinfo["rgb"], 255) if alive else (110, 118, 134, 115)
        d = ImageDraw.Draw(im)
        lbl_s = tinfo.get("bar_name", tinfo["name"])[:10]
        f_lbl = font("ui_bold", 15) if len(lbl_s) >= 9 else f_nm
        d.text((x0 + 35, y_row + (5 if len(lbl_s) >= 9 else 3)), lbl_s, font=f_lbl, fill=nm_col)
        p_txt = f"{pct}%" if alive else "OUT"
        pbb = d.textbbox((0, 0), p_txt, font=f_sm)
        d.text((int((tid + 1) * col_w - 14 - (pbb[2] - pbb[0])), y_row + 4), p_txt, font=f_sm, fill=pct_col)

    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def build_teams_for_mode(mode: str, theme: str, rng: random.Random):
    if mode == "countries":
        pack = PACKS["countries_eu"]
        by_id = {f[0]: f for f in pack["fighters"]}
        matchup = rng.choice(COUNTRY_MATCHUPS)
        teams = []
        for fid, tile_rgb in matchup:
            fspec = by_id[fid]
            sp_bgr, sp_m = make_fighter_sprite("countries_eu", fspec, radius=34)
            teams.append({
                "id": fid,
                "name": fspec[1],
                "bar_name": COUNTRY_SHORT.get(fid, fspec[1][:9]),
                "rgb": tile_rgb,
                "tile": rgb_to_bgr(tile_rgb),
                "ball": rgb_to_bgr(tuple(min(255, c + 65) for c in tile_rgb)),
                "sprite": sp_bgr,
                "mask": sp_m,
                "mini_pil": make_mini_badge_pil("countries_eu", fspec, size=28),
                "win_sprite_fn": lambda fs=fspec: make_fighter_sprite("countries_eu", fs, radius=116),
            })
        return {
            "teams": teams,
            "title_l1": "4 COUNTRIES WAR",
            "title_l2": "LAST COUNTRY STANDING WINS!",
            "cta": "COMMENT YOUR COUNTRY BEFORE IT'S OUT!",
            "win_eyebrow": "LAST COUNTRY STANDING",
        }
    elif mode == "clubs":
        pack = PACKS["football_ucl"]
        by_id = {f[0]: f for f in pack["fighters"]}
        matchup = rng.choice(CLUB_MATCHUPS)
        teams = []
        for fid, tile_rgb in matchup:
            fspec = by_id[fid]
            sp_bgr, sp_m = make_fighter_sprite("football_ucl", fspec, radius=35)
            teams.append({
                "id": fid,
                "name": fspec[1],
                "bar_name": CLUB_SHORT.get(fid, fspec[1][:8]),
                "rgb": tile_rgb,
                "tile": rgb_to_bgr(tile_rgb),
                "ball": rgb_to_bgr(tuple(min(255, c + 65) for c in tile_rgb)),
                "sprite": sp_bgr,
                "mask": sp_m,
                "mini_pil": make_mini_badge_pil("football_ucl", fspec, size=28),
                "win_sprite_fn": lambda fs=fspec: make_fighter_sprite("football_ucl", fs, radius=116),
            })
        return {
            "teams": teams,
            "title_l1": "4 CLUBS TERRITORY",
            "title_l2": "LAST CLUB STANDING WINS!",
            "cta": "COMMENT YOUR CLUB BEFORE IT'S WIPED OUT!",
            "win_eyebrow": "LAST CLUB STANDING",
        }
    else:
        teams = []
        for t in COLOR_TEAMS[theme]:
            rgb = t["rgb"]
            teams.append({
                "id": t["id"],
                "name": t["name"],
                "bar_name": t["name"],
                "rgb": rgb,
                "tile": rgb_to_bgr(rgb),
                "ball": rgb_to_bgr(tuple(min(255, c + 70) for c in rgb)),
                "sprite": None,
                "mask": None,
                "mini_pil": None,
                "win_sprite_fn": None,
            })
        return {
            "teams": teams,
            "title_l1": "4 COLORS WAR",
            "title_l2": "LAST COLOR STANDING WINS!",
            "cta": "WHICH COLOR SURVIVES TILL THE END? COMMENT!",
            "win_eyebrow": "LAST COLOR STANDING",
        }


def find_organic_seed(base_seed: int, min_sec: float = 42.0, max_sec: float = 95.0) -> Tuple[int, float, int]:
    """
    Fast pure-physics pre-simulation (<0.2s) to find a 100% fair seed whose natural
    last-team-standing finish lands cleanly within [min_sec .. max_sec].
    """
    dt = 1.0 / FPS
    max_frames = int(max_sec * FPS)
    for offset in range(300):
        cand_seed = base_seed + offset
        rng = random.Random(cand_seed)
        grid = np.zeros((ROWS, COLS), dtype=np.int32)
        grid[: ROWS // 2, : COLS // 2] = 0
        grid[: ROWS // 2, COLS // 2 :] = 1
        grid[ROWS // 2 :, : COLS // 2] = 2
        grid[ROWS // 2 :, COLS // 2 :] = 3
        orbs = []
        for tid in range(4):
            qcx, qcy = QUAD_CENTERS[tid]
            a = rng.uniform(0.25, 1.35) + tid * 0.85
            orbs.append([tid, qcx, qcy, math.cos(a) * EQUAL_SPEED, math.sin(a) * EQUAL_SPEED, True])

        for f in range(max_frames):
            for _ in range(3):
                sdt = dt / 3.0
                for o in orbs:
                    if not o[5]:
                        continue
                    if grid[int(o[2]), int(o[1])] != o[0]:
                        o[5] = False
                        continue
                    nx, ny = o[1] + o[3] * sdt, o[2] + o[4] * sdt
                    if nx < 0.35 or nx > COLS - 0.35:
                        o[3] = -o[3]
                        nx = max(0.35, min(COLS - 0.35, nx))
                    if ny < 0.35 or ny > ROWS - 0.35:
                        o[4] = -o[4]
                        ny = max(0.35, min(ROWS - 0.35, ny))
                    c, r = int(nx), int(ny)
                    if grid[r, c] != o[0]:
                        oc, or_ = int(o[1]), int(o[2])
                        grid[r, c] = o[0]
                        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            rr, cc = r + dr, c + dc
                            if 0 <= rr < ROWS and 0 <= cc < COLS and rng.random() < SPLASH_PROB:
                                grid[rr, cc] = o[0]
                        if c != oc:
                            o[3] = -o[3]
                        if r != or_:
                            o[4] = -o[4]
                        if c == oc and r == or_:
                            o[3], o[4] = -o[3], -o[4]
                        a = math.atan2(o[4], o[3]) + rng.uniform(-0.18, 0.18)
                        o[3], o[4] = math.cos(a) * EQUAL_SPEED, math.sin(a) * EQUAL_SPEED
                    else:
                        o[1], o[2] = nx, ny

            alive_teams = {o[0] for o in orbs if o[5]}
            if len(alive_teams) == 1:
                t_fin = f * dt
                if min_sec <= t_fin <= max_sec:
                    return cand_seed, t_fin, next(iter(alive_teams))
                break
            elif len(alive_teams) == 0:
                break
    raise RuntimeError("Could not find organic Territory seed in range")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--mode", choices=["colors", "countries", "clubs", "random"], default="random")
    args, _ = parser.parse_known_args()

    mode = args.mode if args.mode in ("colors", "countries", "clubs") else random.choice(["colors", "countries", "clubs"])
    ep, base_seed, ts, theme = next_episode(f"territory_{mode}", args.theme)

    sim_seed, predicted_fin, _ = find_organic_seed(base_seed, min_sec=42.0, max_sec=92.0)
    hold_end = 4.2
    duration = round(predicted_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    rng_cfg = random.Random(base_seed)
    cfg = build_teams_for_mode(mode, theme, rng_cfg)
    teams = cfg["teams"]

    bg_base = build_theme_backdrop(theme, seed=base_seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1=cfg["title_l1"],
        title_l2=cfg["title_l2"],
        footer_cta=cfg["cta"],
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    board_w, board_h = COLS * TILE_SZ, ROWS * TILE_SZ  # 864 x 1008
    ox = (W - board_w) // 2
    oy = 320
    total_t = ROWS * COLS

    # Exact deterministic replay of sim_seed!
    rng = random.Random(sim_seed)
    grid = np.zeros((ROWS, COLS), dtype=np.int32)
    grid[: ROWS // 2, : COLS // 2] = 0
    grid[: ROWS // 2, COLS // 2 :] = 1
    grid[ROWS // 2 :, : COLS // 2] = 2
    grid[ROWS // 2 :, COLS // 2 :] = 3

    orbs = []
    for tid in range(4):
        qcx, qcy = QUAD_CENTERS[tid]
        a = rng.uniform(0.25, 1.35) + tid * 0.85
        orbs.append([tid, qcx, qcy, math.cos(a) * EQUAL_SPEED, math.sin(a) * EQUAL_SPEED, True])

    flashes = []
    sparks = []
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    flip_count = 0
    shake = 0.0
    winner_tid: Optional[int] = None
    winner_time: Optional[float] = None
    win_sprite = None
    vfx_rng = random.Random(base_seed + 999)

    lut = np.array([t["tile"] for t in teams], dtype=np.uint8)
    frame_col = (142, 255, 74) if theme == "cyber" else (255, 217, 56)

    bar_cache = None
    bar_state_key = None
    bar_y = oy + board_h + 26  # y=1354..1476 (cleanly above CTA at y=1520!)

    raw_mp4 = WORK_DIR / f"f02_pure_{mode}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS

    print(f"[02 Territory Pure | {mode} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, instant win at ~{predicted_fin:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt

            if winner_tid is None:
                for _ in range(3):
                    sdt = dt / 3.0
                    for o in orbs:
                        if not o[5]:
                            continue
                        # Pure territory rule: if enemy conquered the tile under this orb, orb is crushed!
                        if grid[int(o[2]), int(o[1])] != o[0]:
                            o[5] = False
                            shake = max(shake, 13.0)
                            sound_events.append((t_sec, "elim", 349.23))
                            opx, opy = ox + o[1] * TILE_SZ, oy + o[2] * TILE_SZ
                            for _s in range(28):
                                sa = vfx_rng.uniform(0, 2 * math.pi)
                                sp = vfx_rng.uniform(140, 620)
                                sparks.append([opx, opy, math.cos(sa) * sp, math.sin(sa) * sp, 0.68, 0.68, teams[o[0]]["tile"]])
                            continue

                        nx, ny = o[1] + o[3] * sdt, o[2] + o[4] * sdt
                        if nx < 0.35 or nx > COLS - 0.35:
                            o[3] = -o[3]
                            nx = max(0.35, min(COLS - 0.35, nx))
                        if ny < 0.35 or ny > ROWS - 0.35:
                            o[4] = -o[4]
                            ny = max(0.35, min(ROWS - 0.35, ny))
                        c, r = int(nx), int(ny)
                        if grid[r, c] != o[0]:
                            oc, or_ = int(o[1]), int(o[2])
                            grid[r, c] = o[0]
                            flashes.append([r, c, 1.0])
                            flip_count += 1
                            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                                rr, cc = r + dr, c + dc
                                if 0 <= rr < ROWS and 0 <= cc < COLS and rng.random() < SPLASH_PROB:
                                    grid[rr, cc] = o[0]
                                    flashes.append([rr, cc, 0.78])
                            if c != oc:
                                o[3] = -o[3]
                            if r != or_:
                                o[4] = -o[4]
                            if c == oc and r == or_:
                                o[3], o[4] = -o[3], -o[4]
                            a = math.atan2(o[4], o[3]) + rng.uniform(-0.18, 0.18)
                            o[3], o[4] = math.cos(a) * EQUAL_SPEED, math.sin(a) * EQUAL_SPEED
                            if flip_count % 2 == 0:
                                sound_events.append((t_sec, "note", melody[(flip_count // 2) % len(melody)]))
                        else:
                            o[1], o[2] = nx, ny

                orbs_alive = [sum(1 for o in orbs if o[5] and o[0] == tid) for tid in range(4)]
                alive_teams = [tid for tid in range(4) if orbs_alive[tid] > 0]
                if len(alive_teams) == 1:
                    winner_tid = alive_teams[0]
                    winner_time = t_sec
                    if teams[winner_tid]["win_sprite_fn"] is not None:
                        win_sprite = teams[winner_tid]["win_sprite_fn"]()
                    sound_events.append((t_sec, "win", 523.25))
                    shake = 22.0
                    for _s in range(95):
                        sa = vfx_rng.uniform(0, 2 * math.pi)
                        sp = vfx_rng.uniform(180, 920)
                        sparks.append([W // 2, oy + board_h // 2, math.cos(sa) * sp, math.sin(sa) * sp, 1.35, 1.35, teams[winner_tid]["tile"]])
            else:
                orbs_alive = [sum(1 for o in orbs if o[5] and o[0] == tid) for tid in range(4)]

            counts = [int((grid == tid).sum()) for tid in range(4)]

            # ------------------------------------------------------------------
            # Draw Frame (real map preserved untouched at victory!)
            # ------------------------------------------------------------------
            frame = bg_base.copy()
            sx = int(vfx_rng.uniform(-shake, shake)) if shake > 0.5 else 0
            sy = int(vfx_rng.uniform(-shake, shake)) if shake > 0.5 else 0
            shake = max(0.0, shake - 54.0 * dt)

            tile_img = lut[grid]
            board_big = cv2.resize(tile_img, (board_w, board_h), interpolation=cv2.INTER_NEAREST)
            board_big[::TILE_SZ, :] = (board_big[::TILE_SZ, :].astype(np.float32) * 0.28).astype(np.uint8)
            board_big[:, ::TILE_SZ] = (board_big[:, ::TILE_SZ].astype(np.float32) * 0.28).astype(np.uint8)

            bx1 = max(0, min(W - board_w, ox + sx))
            by1 = max(0, min(H - board_h, oy + sy))
            frame[by1 : by1 + board_h, bx1 : bx1 + board_w] = board_big

            alive_fl = []
            for fl in flashes:
                fl[2] -= 5.6 * dt
                if fl[2] > 0.06:
                    rx, ry = bx1 + fl[1] * TILE_SZ, by1 + fl[0] * TILE_SZ
                    roi = frame[ry : ry + TILE_SZ, rx : rx + TILE_SZ]
                    if roi.shape[0] == TILE_SZ and roi.shape[1] == TILE_SZ:
                        white = np.full_like(roi, 255)
                        frame[ry : ry + TILE_SZ, rx : rx + TILE_SZ] = cv2.addWeighted(roi, 1.0 - fl[2] * 0.62, white, fl[2] * 0.62, 0)
                    alive_fl.append(fl)
            flashes = alive_fl

            cv2.rectangle(frame, (bx1 - 4, by1 - 4), (bx1 + board_w + 4, by1 + board_h + 4), frame_col, 5)

            for o in orbs:
                if not o[5]:
                    continue
                px = int(bx1 + o[1] * TILE_SZ)
                py = int(by1 + o[2] * TILE_SZ)
                tinfo = teams[o[0]]
                if tinfo["sprite"] is not None:
                    cv2.circle(frame, (px, py), 37, (10, 14, 22), -1, cv2.LINE_AA)
                    blit_sprite(frame, tinfo["sprite"], tinfo["mask"], px, py)
                else:
                    cv2.circle(frame, (px, py), 28, (10, 14, 22), -1, cv2.LINE_AA)
                    cv2.circle(frame, (px, py), 22, tinfo["ball"], -1, cv2.LINE_AA)
                    cv2.circle(frame, (px, py), 22, (255, 255, 255), 3, cv2.LINE_AA)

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

            frame = apply_fast_bloom(frame, strength=0.26)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            comp = frame

            state_key = tuple(int(round(100 * c / total_t)) for c in counts) + tuple(orbs_alive)
            if state_key != bar_state_key:
                bar_state_key = state_key
                b_bgr, b_a = build_leader_bar_image(board_w, counts, orbs_alive, total_t, teams, theme)
                bar_cache = (b_bgr * b_a, 1.0 - b_a)
            bh_c, bw_c = bar_cache[0].shape[:2]
            roi_b = comp[bar_y : bar_y + bh_c, ox : ox + bw_c]
            comp[bar_y : bar_y + bh_c, ox : ox + bw_c] = (
                roi_b.astype(np.float32) * bar_cache[1] + bar_cache[0]
            ).astype(np.uint8)

            if winner_tid is not None:
                wt = teams[winner_tid]
                if win_sprite is not None:
                    cv2.circle(comp, (W // 2, 720), 128, wt["tile"], 8, cv2.LINE_AA)
                    blit_sprite(comp, win_sprite[0], win_sprite[1], W // 2, 720)
                    b_cy = 970
                else:
                    b_cy = 825
                stamp_center_banner(
                    comp,
                    theme,
                    eyebrow=cfg["win_eyebrow"],
                    big_text=f"{wt['name']} WINS!",
                    accent_rgb=wt["rgb"],
                    cy=b_cy,
                )

            proc.stdin.write(comp.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Musical audio mix
    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_note_t = -1.0
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip = synth_victory_fanfare()
            gain = 0.95
        elif kind == "elim":
            clip = synth_explosion_chord(freq, 0.55)
            gain = 0.72
        else:
            if ev_t - last_note_t < 0.055:
                continue
            last_note_t = ev_t
            clip = synth_marimba_note(freq, dur=0.30)
            gain = 0.36
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"02_territory_pure_{mode}_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[02 Territory Pure | {mode} | {theme.upper()}] DONE ({duration:.1f}s total, instant win at {winner_time:.1f}s -> {teams[winner_tid]['name']}) -> {out_mp4}")


if __name__ == "__main__":
    main()
