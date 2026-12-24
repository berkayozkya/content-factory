"""
Showcase Option 1 (PRO): 4-Corner Rotating Cannon Territory War
(content-factory/channels/physics/02a_cannon_territory.py)

0.1-Second Viewer Comprehension:
  - 4 rotating cannons in the 4 corners fire streams of glowing paintballs to conquer the grid!
  - If enemy paintballs conquer a corner cannon's tile -> that cannon VISIBLY EXPLODES (OUT)!
  - Once 3 enemy cannons are destroyed, the lone surviving cannon switches to RAPID VICTORY BARRAGE,
    visibly flooding the remaining board to a REAL 100% in ~4-5 seconds!
  - 100% Fair, Symmetric, Zero Random Power-Ups, 42-70s organic duration, Themes A & C.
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
    synth_pop_click,
    synth_victory_fanfare,
    write_wav_and_mux,
)

COLS, ROWS = 12, 14
TILE_SZ = 72  # 864 x 1008
CORNER_TILES = [(0, 0), (COLS - 1, 0), (0, ROWS - 1), (COLS - 1, ROWS - 1)]
# Aim base angle ranges pointing inward from each corner (degrees in screen coords where +x=0, +y=90)
AIM_CENTERS = [45.0, 135.0, -45.0, -135.0]

TEAMS_COUNTRIES = [
    ("tr", "TURKEY",  (232, 46, 58)),
    ("br", "BRAZIL",  (42, 208, 104)),
    ("us", "USA",     (52, 132, 255)),
    ("de", "GERMANY", (255, 198, 36)),
]


def rgb_to_bgr(rgb: tuple) -> tuple:
    return (rgb[2], rgb[1], rgb[0])


def make_mini_pil(fid: str, size: int = 28) -> Image.Image:
    fspec = next(f for f in PACKS["countries_eu"]["fighters"] if f[0] == fid)
    sp_bgr, sp_m = make_fighter_sprite("countries_eu", fspec, radius=24)
    rgb = np.clip(sp_bgr[:, :, ::-1], 0, 255).astype(np.uint8)
    alpha = np.clip(sp_m[:, :, 0] * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, alpha])).resize((size, size), Image.Resampling.LANCZOS)


def build_bar(board_w: int, counts: List[int], alive: List[bool], total_t: int, teams: list, theme: str):
    bw, bh = board_w, 114
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bar_h = 46
    cur_x = 0
    f_pct = font("mono", 22)
    act = [i for i in range(4) if counts[i] > 0]
    for tid in range(4):
        if counts[tid] <= 0:
            continue
        w_seg = (bw - cur_x) if tid == act[-1] else int(round(bw * (counts[tid] / total_t)))
        if w_seg > 0:
            rgb = teams[tid]["rgb"]
            d.rectangle([cur_x, 0, cur_x + w_seg, bar_h], fill=(*rgb, 245))
            if w_seg >= 86:
                pct = int(round(100 * counts[tid] / total_t))
                luma = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
                tcol = (12, 16, 24, 255) if luma > 135 else (255, 255, 255, 255)
                draw_centered_text(d, cur_x + w_seg // 2, 10, f"{pct}%", f_pct, tcol)
            cur_x += w_seg
    edge = (74, 255, 142, 225) if theme == "cyber" else (245, 248, 255, 180)
    d.rectangle([0, 0, bw - 1, bar_h - 1], outline=edge, width=3)

    f_nm, f_sm = font("ui_bold", 17), font("mono", 18)
    col_w = bw / 4.0
    for tid in range(4):
        t = teams[tid]
        al = alive[tid]
        pct = int(round(100 * counts[tid] / total_t))
        x0 = int(tid * col_w + 8)
        y_row = 66
        ico = t["mini_pil"]
        if not al:
            g = ico.convert("L")
            ico = Image.merge("RGB", (g, g, g)).convert("RGBA")
            ico.putalpha(t["mini_pil"].split()[3].point(lambda p: int(p * 0.28)))
        im.alpha_composite(ico, dest=(x0, y_row))
        d = ImageDraw.Draw(im)
        d.text((x0 + 35, y_row + 4), t["name"], font=f_nm, fill=(244, 248, 255, 245) if al else (110, 118, 134, 120))
        p_txt = f"{pct}%" if al else "OUT"
        pbb = d.textbbox((0, 0), p_txt, font=f_sm)
        d.text((int((tid + 1) * col_w - 14 - (pbb[2] - pbb[0])), y_row + 4), p_txt, font=f_sm, fill=(*t["rgb"], 255) if al else (110, 118, 134, 115))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def simulate_cannon(seed: int, max_sec: float = 82.0) -> Tuple[Optional[float], Optional[int]]:
    """Fast dry-run to pick an organic seed whose real 100% cannon conquest lands inside 42..76s."""
    rng = random.Random(seed)
    grid = np.zeros((ROWS, COLS), dtype=np.int32)
    grid[: ROWS // 2, : COLS // 2] = 0
    grid[: ROWS // 2, COLS // 2 :] = 1
    grid[ROWS // 2 :, : COLS // 2] = 2
    grid[ROWS // 2 :, COLS // 2 :] = 3

    alive = [True, True, True, True]
    phases = [rng.uniform(0, 6.28) for _ in range(4)]
    freqs = [rng.uniform(0.95, 1.45) for _ in range(4)]
    fire_cd = [rng.uniform(0.05, 0.25) for _ in range(4)]
    bullets = []  # [team, x, y, vx, vy, bounces, pierce]
    dt = 1.0 / FPS
    spd = 17.0

    for f in range(int(max_sec * FPS)):
        t = f * dt
        n_al = sum(alive)
        solo_victory_sweep = (n_al == 1)
        counts = [int((grid == i).sum()) for i in range(4)]

        for tid in range(4):
            if not alive[tid]:
                continue
            fire_cd[tid] -= dt
            if fire_cd[tid] <= 0.0:
                share = counts[tid] / float(ROWS * COLS)
                fire_cd[tid] = 0.03 if solo_victory_sweep else max(0.06, 0.24 - share * 0.32)
                cx0, cy0 = CORNER_TILES[tid][0] + 0.5, CORNER_TILES[tid][1] + 0.5
                if solo_victory_sweep:
                    rem = np.argwhere(grid != tid)
                    if len(rem) > 0:
                        rr, cc = rem[rng.randrange(len(rem))]
                        ang = math.atan2((rr + 0.5) - cy0, (cc + 0.5) - cx0)
                        bullets.append([tid, cx0, cy0, math.cos(ang) * 24.0, math.sin(ang) * 24.0, 2, 3])
                else:
                    ang_deg = AIM_CENTERS[tid] + 42.0 * math.sin(t * freqs[tid] + phases[tid])
                    ang = math.radians(ang_deg)
                    bullets.append([tid, cx0, cy0, math.cos(ang) * spd, math.sin(ang) * spd, 2, 2])

        next_b = []
        for b in bullets:
            b[1] += b[3] * dt
            b[2] += b[4] * dt
            if b[1] < 0.1 or b[1] > COLS - 0.1:
                b[3] = -b[3]
                b[1] = max(0.1, min(COLS - 0.1, b[1]))
                b[5] -= 1
            if b[2] < 0.1 or b[2] > ROWS - 0.1:
                b[4] = -b[4]
                b[2] = max(0.1, min(ROWS - 0.1, b[2]))
                b[5] -= 1
            if b[5] < 0:
                continue
            c = int(max(0, min(COLS - 1, b[1])))
            r = int(max(0, min(ROWS - 1, b[2])))
            owner = grid[r, c]
            if owner != b[0]:
                grid[r, c] = b[0]
                b[6] -= 1
                if solo_victory_sweep:
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        rr, cc = r + dr, c + dc
                        if 0 <= rr < ROWS and 0 <= cc < COLS:
                            grid[rr, cc] = b[0]
                for ctid, (ccx, ccy) in enumerate(CORNER_TILES):
                    if alive[ctid] and ctid != b[0] and c == ccx and r == ccy:
                        alive[ctid] = False
                if b[6] <= 0:
                    continue
            next_b.append(b)
        bullets = next_b

        if np.all(grid == grid[0, 0]):
            return t, int(grid[0, 0])
    return None, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random"], default="cyber")
    args, _ = parser.parse_known_args()

    ep, base_seed, ts, theme = next_episode("cannon_territory", args.theme)
    sim_seed = base_seed
    pred_fin = None
    for off in range(180):
        t_f, _ = simulate_cannon(base_seed + off, max_sec=76.0)
        if t_f is not None and 42.0 <= t_f <= 74.0:
            sim_seed = base_seed + off
            pred_fin = t_f
            break
    if pred_fin is None:
        # fallback broader window
        for off in range(180):
            t_f, _ = simulate_cannon(base_seed + off, max_sec=110.0)
            if t_f is not None and 36.0 <= t_f <= 108.0:
                sim_seed = base_seed + off
                pred_fin = t_f
                break
    assert pred_fin is not None, "No organic cannon seed found"

    hold_end = 4.2
    duration = round(pred_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    pack_by_id = {f[0]: f for f in PACKS["countries_eu"]["fighters"]}
    teams = []
    for fid, name, rgb in TEAMS_COUNTRIES:
        fspec = pack_by_id[fid]
        sp_bgr, sp_m = make_fighter_sprite("countries_eu", fspec, radius=32)
        teams.append({
            "id": fid,
            "name": name,
            "rgb": rgb,
            "tile": rgb_to_bgr(rgb),
            "bullet": rgb_to_bgr(tuple(min(255, c + 75) for c in rgb)),
            "turret_sp": sp_bgr,
            "turret_m": sp_m,
            "mini_pil": make_mini_pil(fid, size=28),
            "win_fn": lambda fs=fspec: make_fighter_sprite("countries_eu", fs, radius=116),
        })

    bg_base = build_theme_backdrop(theme, seed=base_seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1="4 CANNONS WAR",
        title_l2="DESTROY ENEMY CANNONS!",
        footer_cta="COMMENT YOUR COUNTRY BEFORE ITS CANNON FALLS!",
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    board_w, board_h = COLS * TILE_SZ, ROWS * TILE_SZ  # 864 x 972
    ox = (W - board_w) // 2
    oy = 320
    total_t = ROWS * COLS
    bar_y = oy + board_h + 26

    # Exact deterministic replay of sim_seed!
    rng = random.Random(sim_seed)
    vfx_rng = random.Random(sim_seed + 777)
    grid = np.zeros((ROWS, COLS), dtype=np.int32)
    grid[: ROWS // 2, : COLS // 2] = 0
    grid[: ROWS // 2, COLS // 2 :] = 1
    grid[ROWS // 2 :, : COLS // 2] = 2
    grid[ROWS // 2 :, COLS // 2 :] = 3

    alive = [True, True, True, True]
    phases = [rng.uniform(0, 6.28) for _ in range(4)]
    freqs = [rng.uniform(0.95, 1.45) for _ in range(4)]
    fire_cd = [rng.uniform(0.05, 0.25) for _ in range(4)]
    cur_aim = list(AIM_CENTERS)
    bullets = []
    flashes = []
    sparks = []
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    flip_count = 0
    shake = 0.0
    winner_tid = None
    winner_time = None
    win_sprite = None

    lut = np.array([t["tile"] for t in teams], dtype=np.uint8)
    frame_col = (142, 255, 74) if theme == "cyber" else (255, 217, 56)
    bar_cache = None
    bar_key = None

    raw_mp4 = WORK_DIR / f"f02a_cannon_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS
    spd = 17.0

    print(f"[02a Cannon Territory | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, 100% at ~{pred_fin:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt

            if winner_tid is None:
                n_al = sum(alive)
                solo_victory_sweep = (n_al == 1)
                counts_step = [int((grid == i).sum()) for i in range(4)]

                for tid in range(4):
                    if not alive[tid]:
                        continue
                    fire_cd[tid] -= dt
                    if not solo_victory_sweep:
                        cur_aim[tid] = AIM_CENTERS[tid] + 42.0 * math.sin(t_sec * freqs[tid] + phases[tid])
                    if fire_cd[tid] <= 0.0:
                        share = counts_step[tid] / float(ROWS * COLS)
                        fire_cd[tid] = 0.03 if solo_victory_sweep else max(0.06, 0.24 - share * 0.32)
                        cx0, cy0 = CORNER_TILES[tid][0] + 0.5, CORNER_TILES[tid][1] + 0.5
                        if solo_victory_sweep:
                            rem = np.argwhere(grid != tid)
                            if len(rem) > 0:
                                rr, cc = rem[rng.randrange(len(rem))]
                                ang = math.atan2((rr + 0.5) - cy0, (cc + 0.5) - cx0)
                                cur_aim[tid] = math.degrees(ang)
                                bullets.append([tid, cx0, cy0, math.cos(ang) * 24.0, math.sin(ang) * 24.0, 2, 3])
                        else:
                            ang = math.radians(cur_aim[tid])
                            bullets.append([tid, cx0, cy0, math.cos(ang) * spd, math.sin(ang) * spd, 2, 2])
                            if vfx_rng.random() < 0.22:
                                sound_events.append((t_sec, "pop", 300.0 + tid * 65.0))

                next_b = []
                for b in bullets:
                    b[1] += b[3] * dt
                    b[2] += b[4] * dt
                    if b[1] < 0.1 or b[1] > COLS - 0.1:
                        b[3] = -b[3]
                        b[1] = max(0.1, min(COLS - 0.1, b[1]))
                        b[5] -= 1
                    if b[2] < 0.1 or b[2] > ROWS - 0.1:
                        b[4] = -b[4]
                        b[2] = max(0.1, min(ROWS - 0.1, b[2]))
                        b[5] -= 1
                    if b[5] < 0:
                        continue
                    c = int(max(0, min(COLS - 1, b[1])))
                    r = int(max(0, min(ROWS - 1, b[2])))
                    owner = grid[r, c]
                    if owner != b[0]:
                        grid[r, c] = b[0]
                        b[6] -= 1
                        flashes.append([r, c, 1.0])
                        flip_count += 1
                        if solo_victory_sweep:
                            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                                rr, cc = r + dr, c + dc
                                if 0 <= rr < ROWS and 0 <= cc < COLS:
                                    grid[rr, cc] = b[0]
                                    flashes.append([rr, cc, 0.85])
                        if flip_count % 3 == 0:
                            sound_events.append((t_sec, "note", melody[(flip_count // 3) % len(melody)]))

                        for ctid, (ccx, ccy) in enumerate(CORNER_TILES):
                            if alive[ctid] and ctid != b[0] and c == ccx and r == ccy:
                                alive[ctid] = False
                                shake = 20.0
                                sound_events.append((t_sec, "elim", 329.63))
                                ex = ox + (ccx + 0.5) * TILE_SZ
                                ey = oy + (ccy + 0.5) * TILE_SZ
                                for _s in range(55):
                                    sa = vfx_rng.uniform(0, 2 * math.pi)
                                    sp = vfx_rng.uniform(160, 820)
                                    sparks.append([ex, ey, math.cos(sa) * sp, math.sin(sa) * sp, 0.9, 0.9, teams[ctid]["tile"]])
                        if b[6] <= 0:
                            continue
                    next_b.append(b)
                bullets = next_b

                if np.all(grid == grid[0, 0]):
                    winner_tid = int(grid[0, 0])
                    winner_time = t_sec
                    win_sprite = teams[winner_tid]["win_fn"]()
                    sound_events.append((t_sec, "win", 523.25))
                    shake = 22.0
                    for _s in range(90):
                        sa = vfx_rng.uniform(0, 2 * math.pi)
                        sp = vfx_rng.uniform(180, 920)
                        sparks.append([W // 2, oy + board_h // 2, math.cos(sa) * sp, math.sin(sa) * sp, 1.35, 1.35, teams[winner_tid]["tile"]])

            counts = [int((grid == tid).sum()) for tid in range(4)]

            # Draw frame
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
                fl[2] -= 5.8 * dt
                if fl[2] > 0.06:
                    rx, ry = bx1 + fl[1] * TILE_SZ, by1 + fl[0] * TILE_SZ
                    roi = frame[ry : ry + TILE_SZ, rx : rx + TILE_SZ]
                    if roi.shape[0] == TILE_SZ and roi.shape[1] == TILE_SZ:
                        white = np.full_like(roi, 255)
                        frame[ry : ry + TILE_SZ, rx : rx + TILE_SZ] = cv2.addWeighted(roi, 1.0 - fl[2] * 0.62, white, fl[2] * 0.62, 0)
                    alive_fl.append(fl)
            flashes = alive_fl

            cv2.rectangle(frame, (bx1 - 4, by1 - 4), (bx1 + board_w + 4, by1 + board_h + 4), frame_col, 5)

            # Paintballs in flight
            for b in bullets:
                px = int(bx1 + b[1] * TILE_SZ)
                py = int(by1 + b[2] * TILE_SZ)
                cv2.circle(frame, (px, py), 13, (12, 16, 24), -1, cv2.LINE_AA)
                cv2.circle(frame, (px, py), 9, teams[b[0]]["bullet"], -1, cv2.LINE_AA)
                cv2.circle(frame, (px, py), 9, (255, 255, 255), 2, cv2.LINE_AA)

            # 4 Corner Rotating Cannons (barrel + crisp circular country flag hub!)
            for tid in range(4):
                if not alive[tid]:
                    continue
                ccx, ccy = CORNER_TILES[tid]
                tcx = int(bx1 + (ccx + 0.5) * TILE_SZ)
                tcy = int(by1 + (ccy + 0.5) * TILE_SZ)
                rad = math.radians(cur_aim[tid])
                ex = int(tcx + math.cos(rad) * 66)
                ey = int(tcy + math.sin(rad) * 66)
                cv2.line(frame, (tcx, tcy), (ex, ey), (14, 18, 28), 26, cv2.LINE_AA)
                cv2.line(frame, (tcx, tcy), (ex, ey), (235, 242, 255), 16, cv2.LINE_AA)
                cv2.circle(frame, (tcx, tcy), 38, (14, 18, 28), -1, cv2.LINE_AA)
                blit_sprite(frame, teams[tid]["turret_sp"], teams[tid]["turret_m"], tcx, tcy)

            # Sparks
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

            frame = apply_fast_bloom(frame, strength=0.28)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            comp = frame

            b_key = tuple(int(round(100 * c / total_t)) for c in counts) + tuple(alive)
            if b_key != bar_key:
                bar_key = b_key
                b_bgr, b_a = build_bar(board_w, counts, alive, total_t, teams, theme)
                bar_cache = (b_bgr * b_a, 1.0 - b_a)
            bh_c, bw_c = bar_cache[0].shape[:2]
            roi_b = comp[bar_y : bar_y + bh_c, ox : ox + bw_c]
            comp[bar_y : bar_y + bh_c, ox : ox + bw_c] = (roi_b.astype(np.float32) * bar_cache[1] + bar_cache[0]).astype(np.uint8)

            if winner_tid is not None and win_sprite is not None:
                wt = teams[winner_tid]
                cv2.circle(comp, (W // 2, 720), 128, wt["tile"], 8, cv2.LINE_AA)
                blit_sprite(comp, win_sprite[0], win_sprite[1], W // 2, 720)
                stamp_center_banner(comp, theme, "100% MAP CONQUERED", f"{wt['name']} WINS!", wt["rgb"], cy=970)

            proc.stdin.write(comp.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_n = -1.0
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 0.95
        elif kind == "elim":
            clip, gain = synth_explosion_chord(freq, 0.70), 0.82
        elif kind == "pop":
            if ev_t - last_n < 0.07:
                continue
            clip, gain = synth_pop_click(freq), 0.16
        else:
            if ev_t - last_n < 0.055:
                continue
            last_n = ev_t
            clip, gain = synth_marimba_note(freq, 0.28), 0.34
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"02a_cannon_territory_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[02a Cannon Territory | {theme.upper()}] DONE ({duration:.1f}s, 100% at {winner_time:.1f}s -> {teams[winner_tid]['name']}) -> {out_mp4}")


if __name__ == "__main__":
    main()
