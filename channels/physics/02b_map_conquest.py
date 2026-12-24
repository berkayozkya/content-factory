"""
Showcase Option 2 (PRO): Organic Frontline Map Conquest (Territorial.io Style!)
(content-factory/channels/physics/02b_map_conquest.py)

0.1-Second Viewer Comprehension:
  - 8 Nations expand across a stylized glowing obsidian-ocean continent!
  - Empires clash along living frontlines, flank neighbors, stage comebacks, and swallow
    rivals completely until ONE EMPIRE literally owns 100% of the entire continent!
  - Real FlagCDN circular flags glide smoothly at each empire's center of mass!
  - Live 2x4 bottom nation legend dims eliminated nations automatically.
  - 45-65s natural duration, Themes A (obsidian) & C (cyber).
"""
import argparse
import math
import random
from typing import List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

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

NATIONS = [
    ("tr", "TURKEY",  (232, 46, 58)),
    ("de", "GERMANY", (255, 198, 36)),
    ("fr", "FRANCE",  (56, 128, 255)),
    ("gb", "UK",      (228, 62, 138)),
    ("it", "ITALY",   (42, 206, 118)),
    ("es", "SPAIN",   (255, 128, 36)),
    ("br", "BRAZIL",  (68, 240, 172)),
    ("us", "USA",     (156, 98, 255)),
]


def rgb_to_bgr(rgb: tuple) -> tuple:
    return (rgb[2], rgb[1], rgb[0])


def generate_continent_mask(gh: int, gw: int, seed: int) -> np.ndarray:
    """Generates a lush organic multi-lobe continent mask (no boring square box!)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    nx = (xx / gw - 0.5) * 2.0
    ny = (yy / gh - 0.5) * 2.0
    # Smooth low-frequency organic coastline noise
    noise = np.zeros((gh, gw), dtype=np.float32)
    for freq, amp in [(2.2, 0.24), (4.5, 0.14), (8.5, 0.06)]:
        phx, phy = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        noise += amp * np.sin(nx * freq + phx) * np.cos(ny * freq + phy)
    dist = np.sqrt((nx * 1.08) ** 2 + (ny * 1.02) ** 2) + noise
    land = dist < 0.84
    # Keep single connected main landmass
    num_l, labels = cv2.connectedComponents(land.astype(np.uint8))
    if num_l > 1:
        sizes = [(labels == k).sum() for k in range(1, num_l)]
        biggest = 1 + int(np.argmax(sizes))
        land = (labels == biggest)
    return land


def make_mini_pil(fid: str, size: int = 26) -> Image.Image:
    fspec = next(f for f in PACKS["countries_eu"]["fighters"] if f[0] == fid)
    sp_bgr, sp_m = make_fighter_sprite("countries_eu", fspec, radius=24)
    rgb = np.clip(sp_bgr[:, :, ::-1], 0, 255).astype(np.uint8)
    alpha = np.clip(sp_m[:, :, 0] * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, alpha])).resize((size, size), Image.Resampling.LANCZOS)


def build_legend_8(bw: int, pcts: List[int], alive: List[bool], nations_info: list, theme: str):
    bh = 112
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if theme == "cyber":
        lime = (74, 255, 142)
        d.rectangle([0, 0, bw - 1, bh - 1], fill=(8, 18, 16, 220), outline=(*lime, 150), width=2)
        d.rectangle([0, 0, 8, bh - 1], fill=(*lime, 240))
    else:
        d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=22, fill=(14, 20, 36, 220), outline=(255, 255, 255, 55), width=2)

    col_w = (bw - 32) / 4.0
    f_nm = font("ui_bold", 17)
    f_pc = font("mono", 17)
    for i, n in enumerate(nations_info):
        r, c = i // 4, i % 4
        x0 = int(18 + c * col_w)
        y0 = 18 if r == 0 else 64
        al = alive[i]
        ico = n["mini_pil"]
        if not al:
            g = ico.convert("L")
            ico = Image.merge("RGB", (g, g, g)).convert("RGBA")
            ico.putalpha(n["mini_pil"].split()[3].point(lambda p: int(p * 0.28)))
        im.alpha_composite(ico, dest=(x0, y0))
        d = ImageDraw.Draw(im)
        d.text((x0 + 34, y0 + 4), n["name"][:8], font=f_nm, fill=(244, 248, 255, 245) if al else (105, 114, 130, 115))
        pt = f"{pcts[i]}%" if al else "OUT"
        pbb = d.textbbox((0, 0), pt, font=f_pc)
        d.text((int(x0 + col_w - 18 - (pbb[2] - pbb[0])), y0 + 4), pt, font=f_pc, fill=(*n["rgb"], 255) if al else (105, 114, 130, 110))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random"], default="obsidian")
    args, _ = parser.parse_known_args()

    ep, seed, ts, theme = next_episode("map_conquest", args.theme)
    rng = np.random.default_rng(seed)

    # Grid resolution (smooth organic frontline, upscaled crisply to 880x1012)
    gw, gh = 160, 184
    map_w, map_h = 880, 1012
    ox = (W - map_w) // 2
    oy = 320

    land = generate_continent_mask(gh, gw, seed=seed)
    total_land = int(land.sum())

    # Coastal outline mask for sleek dark-ocean map aesthetic
    coast = binary_dilation(land, iterations=2) & (~land)

    # Owner grid: -2 = ocean, -1 = neutral land, 0..7 = nation id
    owner = np.full((gh, gw), -2, dtype=np.int16)
    owner[land] = -1

    # Seed 8 well-spaced starting capitals on land
    land_pts = np.argwhere(land)
    capitals = []
    for _ in range(len(NATIONS)):
        best_p, best_d = None, -1.0
        sample_idx = rng.choice(len(land_pts), size=min(250, len(land_pts)), replace=False)
        for si in sample_idx:
            py, px = int(land_pts[si][0]), int(land_pts[si][1])
            # Prefer interior land away from exact edge
            if not capitals:
                d_edge = min(py, gh - py, px, gw - px)
                if d_edge > best_d:
                    best_d, best_p = d_edge, (py, px)
            else:
                d_min = min(math.hypot(py - cy, px - cx) for cy, cx in capitals)
                if d_min > best_d:
                    best_d, best_p = d_min, (py, px)
        capitals.append(best_p)
        cy, cx = best_p
        yy, xx = np.mgrid[0:gh, 0:gw]
        seed_blob = ((yy - cy) ** 2 + (xx - cx) ** 2 <= 49) & land
        owner[seed_blob] = len(capitals) - 1

    # Dynamic fair momentum per nation (changes smoothly every ~4s so flanking & comebacks happen organically!)
    pack_by_id = {f[0]: f for f in PACKS["countries_eu"]["fighters"]}
    nations_info = []
    for fid, name, rgb in NATIONS:
        fspec = pack_by_id[fid]
        sp_bgr, sp_m = make_fighter_sprite("countries_eu", fspec, radius=27)
        nations_info.append({
            "id": fid, "name": name, "rgb": rgb, "bgr": rgb_to_bgr(rgb),
            "sprite": sp_bgr, "mask": sp_m,
            "mini_pil": make_mini_pil(fid, size=26),
            "win_fn": lambda fs=fspec: make_fighter_sprite("countries_eu", fs, radius=120),
        })

    # Pre-simulate cellular map frames until 1 nation organically conquers 100% of the continent!
    # Run at 15 sim steps/sec (~4 frames per sim step) so frontline flows like liquid silk across 45-58s!
    sim_snapshots = []
    elim_events = []  # (sim_step, nation_idx)
    alive_flags = [True] * len(NATIONS)
    momentum = rng.uniform(0.85, 1.15, size=len(NATIONS))
    win_idx = None
    win_step = None

    cur_owner = owner.copy()
    struct4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool)

    for step in range(900):  # up to 60s of sim at 15 steps/sec
        # Refresh fair wave momentum every 45 steps (~3s)
        if step % 45 == 0:
            momentum = rng.uniform(0.65, 1.45, size=len(NATIONS))
            # Gentle late-game decisiveness so 100% conquest finishes cleanly inside 45-60s!
            if step > 420:
                cnts_tmp = [(cur_owner == k).sum() for k in range(len(NATIONS))]
                top_k = int(np.argmax(cnts_tmp))
                momentum[top_k] = max(momentum[top_k], 1.55 + (step - 420) * 0.004)

        # Phase 1: Neutral expansion (fast) + Phase 2: Border warfare
        has_neutral = np.any(cur_owner == -1)
        order_n = list(range(len(NATIONS)))
        rng.shuffle(order_n)
        for nid in order_n:
            if not alive_flags[nid]:
                continue
            mine = (cur_owner == nid)
            cnt = int(mine.sum())
            if cnt == 0:
                alive_flags[nid] = False
                elim_events.append((step, nid))
                continue
            front = binary_dilation(mine, structure=struct4) & land & (~mine)
            if not np.any(front):
                continue

            # Neutral land claims quickly; enemy frontline fights using fair momentum + size pressure
            if has_neutral:
                neut_front = front & (cur_owner == -1)
                if np.any(neut_front):
                    claim = neut_front & (rng.random((gh, gw)) < 0.72)
                    cur_owner[claim] = nid

            enemy_front = front & (cur_owner >= 0)
            if np.any(enemy_front):
                # Probability scales cleanly with nation's current momentum wave
                p_push = min(0.88, 0.24 * momentum[nid] * (1.0 + 0.35 * (cnt / total_land)))
                push_mask = enemy_front & (rng.random((gh, gw)) < p_push)
                cur_owner[push_mask] = nid

        # Check newly eliminated nations
        for nid in range(len(NATIONS)):
            if alive_flags[nid] and not np.any(cur_owner == nid):
                alive_flags[nid] = False
                elim_events.append((step, nid))

        sim_snapshots.append(cur_owner.copy())
        if sum(alive_flags) == 1 and not np.any(cur_owner == -1):
            win_idx = alive_flags.index(True)
            win_step = step
            break

    # If somehow still >1 at step 900, continue fast finish
    while win_idx is None and len(sim_snapshots) < 1300:
        cnts_tmp = [(cur_owner == k).sum() for k in range(len(NATIONS))]
        top_k = int(np.argmax(cnts_tmp))
        mine = (cur_owner == top_k)
        front = binary_dilation(mine, structure=struct4) & land & (~mine)
        cur_owner[front] = top_k
        sim_snapshots.append(cur_owner.copy())
        if np.all(cur_owner[land] == top_k):
            win_idx = top_k
            win_step = len(sim_snapshots) - 1

    # Pace playback to land cleanly inside [44s .. 58s] total (strictly >40s!)
    n_steps = len(sim_snapshots)
    sim_dur = max(41.0, min(58.0, n_steps / 14.0))
    hold_end = 4.2
    duration = round(sim_dur + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    bg_base = build_theme_backdrop(theme, seed=seed)
    hud_bgr, hud_a = build_theme_hud_overlay(
        theme=theme,
        eyebrow="",
        title_l1="8 NATIONS MAP WAR",
        title_l2="CONQUER 100% OF THE CONTINENT!",
        footer_cta="COMMENT YOUR COUNTRY — WHO RULES THE MAP?",
        show_telemetry=False,
        show_eyebrow=False,
    )
    hud_rows = np.where(hud_a[:, :, 0].max(axis=1) > 0.002)[0]
    hud_premult = hud_bgr[hud_rows] * hud_a[hud_rows]
    inv_hud_rows = 1.0 - hud_a[hud_rows]

    # Build BGR LUT: index 0 -> ocean (-2), 1 -> neutral (-1), 2..9 -> nations 0..7
    lut = np.zeros((10, 3), dtype=np.uint8)
    lut[0] = (24, 16, 12)     # Deep ocean navy (BGR)
    lut[1] = (54, 48, 42)     # Unclaimed neutral land
    for i, n in enumerate(nations_info):
        lut[i + 2] = n["bgr"]

    win_sprite = nations_info[win_idx]["win_fn"]()
    sound_events = [(sim_dur, "win", 523.25)]
    for es, nid in elim_events:
        sound_events.append((sim_dur * (es / max(1, n_steps)), "elim", MELODIES[0][nid % len(MELODIES[0])]))

    # Gentle rhythmic conquest pulse notes
    melody = MELODIES[ep % len(MELODIES)]
    for k in range(int(sim_dur * 3.5)):
        sound_events.append((k / 3.5, "note", melody[k % len(melody)]))

    # Smooth center-of-mass flag tracking
    flag_pos = {i: (float(capitals[i][1]), float(capitals[i][0])) for i in range(len(NATIONS))}
    leg_cache = None
    leg_key = None
    leg_y = oy + map_h + 36
    leg_x = (W - 920) // 2
    border_col = (142, 255, 74) if theme == "cyber" else (255, 217, 56)

    raw_mp4 = WORK_DIR / f"f02b_map_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)

    print(f"[02b Map Conquest | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, winner={nations_info[win_idx]['name']})...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i / float(FPS)
            s_idx = min(n_steps - 1, int((t_sec / sim_dur) * (n_steps - 1)))
            snap = sim_snapshots[s_idx]
            is_done = (t_sec >= sim_dur)

            # Render organic continent + dark crisp country borders!
            img_small = lut[snap + 2]
            # Subtle border lines between different nations
            diff_h = (snap[:, 1:] != snap[:, :-1]) & land[:, 1:] & land[:, :-1]
            diff_v = (snap[1:, :] != snap[:-1, :]) & land[1:, :] & land[:-1, :]
            img_small[:, 1:][diff_h] = (18, 22, 32)
            img_small[1:, :][diff_v] = (18, 22, 32)
            img_small[coast] = (110, 95, 70)

            map_big = cv2.resize(img_small, (map_w, map_h), interpolation=cv2.INTER_NEAREST)
            frame = bg_base.copy()
            frame[oy : oy + map_h, ox : ox + map_w] = map_big
            cv2.rectangle(frame, (ox - 3, oy - 3), (ox + map_w + 3, oy + map_h + 3), border_col, 4)

            # Smoothly track and blit each surviving nation's circular flag at its empire center!
            pcts = []
            al_list = []
            for nid in range(len(NATIONS)):
                ys, xs = np.where(snap == nid)
                cnt = len(ys)
                pcts.append(int(round(100 * cnt / total_land)))
                al = cnt > 0
                al_list.append(al)
                if al and not is_done:
                    ty, tx = float(np.mean(ys)), float(np.mean(xs))
                    fx, fy = flag_pos[nid]
                    fx += (tx - fx) * 0.14
                    fy += (ty - fy) * 0.14
                    flag_pos[nid] = (fx, fy)
                    px = int(ox + (fx / gw) * map_w)
                    py = int(oy + (fy / gh) * map_h)
                    cv2.circle(frame, (px, py), 29, (12, 16, 24), -1, cv2.LINE_AA)
                    blit_sprite(frame, nations_info[nid]["sprite"], nations_info[nid]["mask"], px, py)

            frame = apply_fast_bloom(frame, strength=0.22)
            frame[hud_rows] = (frame[hud_rows].astype(np.float32) * inv_hud_rows + hud_premult).astype(np.uint8)
            comp = frame

            l_key = tuple(pcts) + tuple(al_list)
            if l_key != leg_key:
                leg_key = l_key
                lb, la = build_legend_8(920, pcts, al_list, nations_info, theme)
                leg_cache = (lb * la, 1.0 - la)
            lh, lw = leg_cache[0].shape[:2]
            roi_l = comp[leg_y : leg_y + lh, leg_x : leg_x + lw]
            comp[leg_y : leg_y + lh, leg_x : leg_x + lw] = (roi_l.astype(np.float32) * leg_cache[1] + leg_cache[0]).astype(np.uint8)

            if is_done:
                wn = nations_info[win_idx]
                cv2.circle(comp, (W // 2, 740), 132, wn["bgr"], 8, cv2.LINE_AA)
                blit_sprite(comp, win_sprite[0], win_sprite[1], W // 2, 740)
                stamp_center_banner(comp, theme, "100% CONTINENT CONQUERED", f"{wn['name']} WINS!", wn["rgb"], cy=995)

            proc.stdin.write(comp.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 0.95
        elif kind == "elim":
            clip, gain = synth_explosion_chord(freq, 0.70), 0.78
        else:
            clip, gain = synth_marimba_note(freq, 0.28), 0.22
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"02b_map_conquest_{theme}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    print(f"[02b Map Conquest | {theme.upper()}] DONE ({duration:.1f}s -> {nations_info[win_idx]['name']}) -> {out_mp4}")


if __name__ == "__main__":
    main()
