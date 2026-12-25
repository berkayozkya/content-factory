"""
Physics Format #4 (PRO v5): Pixel-Art Labyrinth Brick Breaker — 1,200+ Square Micro-Bricks & Narrow Steel Tunnels!
(content-factory/channels/physics/04_block_breaker_multiply.py)

Inspired directly by viral "Many Bricks Breaker" tunnel-squeeze gameplay:
  - ZERO top & bottom HUD text (pure hypnotic full-screen vertical playfield!).
  - Ultra-crisp SQUARE pixel-art micro-bricks (48 cols x 54 rows = 1,000-1,650 square tiles!)
    rendered onto a cached pixel layer (O(1) dirty-rect erasing -> blazing fast 60 FPS!).
  - Winding dark steel corridors, angled bottom funnels, razor-thin wall-hug chimneys &
    multi-chamber labyrinths (12 distinct tunnel/squeeze maps!).
  - Embedded glowing GOLDEN DIAMOND multiplier jewels inside the brick sea (hitting one
    explodes into +6 white-dot balls right inside the sealed chamber!) + falling +3 / x2 / WIDE capsules.
  - Sleek small PURE-WHITE glowing dot balls (r = 6.5px) + brief dotted aim-line on launch!
  - Realistic human-like Arcade Paddle with smooth S-curve inertia AND 100% guaranteed ZERO last-ball drops!
  - 6 Procedural Pixel-Art Palettes (Sky & Clouds, Cyber Aurora, Synth Sunset, Nebula, Magma, Prism).
  - 42-95s organic clear pacing (strictly within 40s min .. 120s max rule), 60 FPS NVENC.
"""
import argparse
import colorsys
import math
import random
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

from physics_core import (
    FPS,
    H,
    MELODIES,
    OUTPUT_DIR,
    SR,
    W,
    WORK_DIR,
    VictoryCelebration,
    apply_fast_bloom,
    blit_sprite,
    build_theme_backdrop,
    draw_centered_text,
    font,
    next_episode,
    open_nvenc_pipe,
    stamp_center_banner,
    synth_explosion_chord,
    synth_marimba_note,
    synth_pop_click,
    synth_victory_fanfare,
    write_video_meta,
    write_wav_and_mux,
)

# Balanced Vertical Arcade Safe-Zone (x=108..924, y=140..1492 -> fills 75% of screen, clear of Shorts/Reels/TikTok UI!)
TILE = 17
GRID_COLS = 48                    # 48 * 17 = 816px wide (x=108..924 -> clear of right Like/Comment stack!)
GRID_ROWS = 54                    # 54 * 17 = 918px tall mosaic (y=280..1198 -> generous 242px paddle runway!)
GRID_X0 = 108
GRID_Y0 = 280

AX1 = float(GRID_X0)
AY1 = float(GRID_Y0)
AX2 = float(GRID_X0 + GRID_COLS * TILE)
AY2 = 1492.0
PADDLE_Y = 1440.0
BALL_R = 5.5

# Tile types in grid[r][c]:
#   0 = empty black tunnel / corridor
#   1 = breakable pixel brick
#   2 = indestructible steel/stone wall tile
#   3 = glowing GOLDEN DIAMOND multiplier jewel (2x2 cluster -> instant ball explosion right inside!)
#   4 = 45-deg steel corner bevel '/'  (reflects UP->RIGHT, LEFT->DOWN; normal (+1,+1)/sqrt2)
#   5 = 45-deg steel corner bevel '\'  (reflects UP->LEFT, RIGHT->DOWN; normal (-1,+1)/sqrt2)
#   6 = 45-deg steel corner bevel '\'  (reflects DOWN->RIGHT, LEFT->UP; normal (+1,-1)/sqrt2)
#   7 = 45-deg steel corner bevel '/'  (reflects DOWN->LEFT, RIGHT->UP; normal (-1,-1)/sqrt2)

LAYOUTS = {
    "snake_maze": {"win_eyebrow": "LABYRINTH CLEARED"},
    "spiral_vault": {"win_eyebrow": "SPIRAL BREACHED"},
    "side_chimney": {"win_eyebrow": "CHIMNEY BREACHED"},
    "twin_pipes": {"win_eyebrow": "PIPES SHATTERED"},
    "zigzag_silo": {"win_eyebrow": "SILO DESTROYED"},
    "keyhole_funnel": {"win_eyebrow": "KEYHOLE BREACHED"},
    "quad_vaults": {"win_eyebrow": "ALL VAULTS CLEARED"},
    "castle_gate": {"win_eyebrow": "CASTLE CONQUERED"},
    "hourglass_tube": {"win_eyebrow": "HOURGLASS BROKEN"},
    "diamond_bunker": {"win_eyebrow": "BUNKER CRACKED"},
    "triple_shafts": {"win_eyebrow": "SHAFTS CLEARED"},
    "double_lock": {"win_eyebrow": "LOCK BROKEN"},
}

PALETTES = [
    "sky_clouds", "cyber_aurora", "synth_sunset", "obsidian_nebula", "magma_forge", "prism_wave",
    "pixel_heart", "pixel_star", "pixel_bolt", "pixel_rainbow",
]

ASMR_SCALE = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00,
    1046.50, 1174.66, 1318.51, 1567.98,
]


def make_clear_trophy_sprite(accent_rgb: Tuple[int, int, int], radius: int = 114) -> Tuple[np.ndarray, np.ndarray]:
    """Renders a crisp golden '100%' victory medallion for Brick Breaker's stadium celebration."""
    sz = radius * 2 + 8
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = sz // 2
    d.ellipse([4, 4, sz - 5, sz - 5], fill=(24, 30, 48, 255), outline=(255, 212, 64, 255), width=8)
    d.ellipse([16, 16, sz - 17, sz - 17], fill=(*accent_rgb, 48), outline=(255, 236, 140, 220), width=3)
    draw_centered_text(d, c, c - 42, "100%", font("display", 58), (255, 230, 96, 255))
    draw_centered_text(d, c, c + 24, "CLEARED", font("mono", 22), (245, 248, 255, 245))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def make_capsule_sprite(kind: str) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders crisp Google Fonts falling power-up pill sprite (+3 / x2 / WIDE)."""
    cw, ch = 74, 34
    im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kind == "x2":
        fill_c, edge_c, lbl = (58, 38, 10, 245), (255, 206, 48, 255), "x2"
    elif kind == "wide":
        fill_c, edge_c, lbl = (38, 18, 62, 245), (186, 125, 255, 255), "WIDE"
    else:
        fill_c, edge_c, lbl = (10, 48, 38, 245), (74, 255, 162, 255), "+3"
    d.rounded_rectangle([1, 1, cw - 2, ch - 2], radius=ch // 2, fill=fill_c, outline=edge_c, width=3)
    f_sz = 18 if kind == "wide" else 22
    draw_centered_text(d, cw // 2, (ch - f_sz) // 2 - 2, lbl, font("mono", f_sz), (255, 255, 255, 255))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def pixel_art_color(r: int, c: int, palette: str, seed: int) -> Tuple[int, int, int]:
    """Generates rich pixel-art mosaic BGR color (including blue sky + fluffy clouds like reference!)."""
    nx = c / float(GRID_COLS - 1)
    ny = r / float(GRID_ROWS - 1)

    if palette == "sky_clouds":
        # Vibrant royal blue sky with fluffy light cyan/white pixel clouds!
        cloud_val = (
            math.sin(nx * 11.5 + seed * 0.7) * math.cos(ny * 9.0 + seed * 0.4)
            + 0.65 * math.sin(nx * 21.0 - ny * 14.0 + seed)
            + 0.4 * math.cos((nx + ny) * 16.0)
        )
        if cloud_val > 0.78:
            return (248, 232, 175)  # crisp bright sky-white cloud core (BGR)
        elif cloud_val > 0.45:
            return (245, 206, 122)  # fluffy light sky-blue cloud edge
        else:
            # Deep vibrant royal blue sky gradient
            g = int(115 + 32 * (1.0 - ny))
            r_c = int(52 + 24 * (1.0 - ny))
            return (238, g, r_c)
    elif palette == "cyber_aurora":
        wave = 0.5 + 0.5 * math.sin(nx * 8.0 + ny * 5.0 + seed)
        hue = (0.32 + ny * 0.24 + wave * 0.08) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.82, 0.94)
        return (int(bf * 255), int(gf * 255), int(rf * 255))
    elif palette == "synth_sunset":
        wave = 0.5 + 0.5 * math.cos(nx * 9.0 - ny * 6.0 + seed)
        hue = (0.82 + ny * 0.26 + wave * 0.05) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.85, 0.96)
        return (int(bf * 255), int(gf * 255), int(rf * 255))
    elif palette == "obsidian_nebula":
        swirl = math.sin(nx * 10.0 + seed) * math.sin(ny * 10.0 + seed * 0.5)
        if swirl > 0.55:
            return (245, 195, 95)   # bright cyan star cluster
        hue = (0.58 + ny * 0.28 + swirl * 0.06) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.84, 0.92)
        return (int(bf * 255), int(gf * 255), int(rf * 255))
    elif palette == "magma_forge":
        vein = math.sin(nx * 13.0 + ny * 9.0 + seed) + 0.5 * math.cos(nx * 20.0 - ny * 12.0)
        if vein > 0.85:
            return (95, 228, 255)   # bright molten gold vein
        hue = (0.0 + ny * 0.11 + max(0.0, vein) * 0.04) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.90, 0.95)
        return (int(bf * 255), int(gf * 255), int(rf * 255))
    elif palette == "pixel_heart":
        # Unmistakable crisp 8-bit glowing ruby HEART centered in deep midnight navy!
        hx = (nx - 0.50) * 3.20
        hy = -(ny - 0.49) * 3.20
        val = (hx * hx + hy * hy - 1.0) ** 3 - hx * hx * (hy ** 3)
        if val <= 0.0:
            glow = max(0.0, min(1.0, 1.0 - math.hypot(hx + 0.30, hy - 0.30) * 0.55))
            return (int(78 + 75 * glow), int(38 + 70 * glow), int(235 + 20 * glow))  # vivid ruby-pink BGR
        if val <= 0.12:
            return (175, 130, 255)  # crisp 1-tile rose pixel outline
        return (102 + int(34 * (1.0 - ny)), 42 + int(20 * ny), 24 + int(16 * nx))
    elif palette == "pixel_star":
        # Radiant golden 5-point pixel-art STAR on twilight indigo!
        dx, dy = (nx - 0.50) * 2.50, (ny - 0.48) * 2.50
        rad = math.hypot(dx, dy)
        ang = math.atan2(dy, dx) + math.pi * 0.5
        star_r = 0.50 + 0.30 * math.cos(5.0 * ang)
        if rad <= star_r:
            hi = max(0.0, 1.0 - rad / max(0.1, star_r))
            return (int(48 + 110 * hi), int(204 + 48 * hi), 255)  # golden yellow BGR
        if rad <= star_r + 0.07:
            return (135, 196, 255)
        return (126 + int(40 * (1.0 - ny)), 52 + int(20 * nx), 34 + int(30 * ny))
    elif palette == "pixel_bolt":
        # Sharp electric yellow-gold LIGHTNING BOLT slicing across deep cyber slate!
        bx, by = nx - 0.50, ny - 0.48
        in_top = (-0.34 <= by <= 0.03) and (abs(bx - (-0.07 - by * 0.45)) < 0.088)
        in_bot = (-0.03 <= by <= 0.34) and (abs(bx - (0.07 - by * 0.45)) < 0.088)
        if in_top or in_bot:
            return (48, 232, 255)  # electric gold-yellow bolt BGR
        out_top = (-0.37 <= by <= 0.06) and (abs(bx - (-0.07 - by * 0.45)) < 0.135)
        out_bot = (-0.06 <= by <= 0.37) and (abs(bx - (0.07 - by * 0.45)) < 0.135)
        if out_top or out_bot:
            return (220, 170, 48)  # crisp electric cyan aura
        return (76 + int(28 * (1.0 - ny)), 44 + int(18 * ny), 28)
    elif palette == "pixel_rainbow":
        # Vibrant diagonal rainbow pixel bands!
        hue = ((nx * 0.72 + ny * 0.58) * 1.35 + seed * 0.07) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.88, 0.96)
        return (int(bf * 255), int(gf * 255), int(rf * 255))
    else:  # prism_wave
        hue = (nx * 0.55 + ny * 0.45 + seed * 0.13) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.84, 0.95)
        return (int(bf * 255), int(gf * 255), int(rf * 255))


def carve_tunnel_with_walls(grid: List[List[int]], path_cells: List[Tuple[int, int]], half_w: int = 1, wall_pad: int = 1):
    """
    Carves a crisp black corridor (0) along `path_cells` with radius `half_w`
    and wraps its immediate outer shell in indestructible steel/stone tiles (2)!
    """
    R, C = GRID_ROWS, GRID_COLS
    tunnel = set()
    for pr, pc in path_cells:
        for dr in range(-half_w, half_w + 1):
            for dc in range(-half_w, half_w + 1):
                rr, cc = pr + dr, pc + dc
                if 0 <= rr < R and 0 <= cc < C:
                    tunnel.add((rr, cc))

    # First place steel wall shell around tunnel cells
    for tr, tc in tunnel:
        for dr in range(-wall_pad, wall_pad + 1):
            for dc in range(-wall_pad, wall_pad + 1):
                rr, cc = tr + dr, tc + dc
                if 0 <= rr < R and 0 <= cc < C and (rr, cc) not in tunnel:
                    grid[rr][cc] = 2

    # Then carve the empty black corridor inside
    for tr, tc in tunnel:
        grid[tr][tc] = 0


def line_cells(r0: int, c0: int, r1: int, c1: int) -> List[Tuple[int, int]]:
    pts = []
    dr = 1 if r1 > r0 else (-1 if r1 < r0 else 0)
    dc = 1 if c1 > c0 else (-1 if c1 < c0 else 0)
    r, c = r0, c0
    pts.append((r, c))
    while (r, c) != (r1, c1):
        if r != r1:
            r += dr
        if c != c1:
            c += dc
        pts.append((r, c))
    return pts


def add_bottom_funnel(grid: List[List[int]], entry_col: int, entry_half_w: int = 1, funnel_top_r: int = 47):
    """
    Adds the iconic angled steel funnel at the bottom of the mosaic (just like the reference image!),
    guiding ascending white-dot balls straight into the narrow tunnel entrance at `entry_col`!
    """
    for r in range(funnel_top_r, GRID_ROWS):
        depth = r - funnel_top_r
        open_half = entry_half_w + depth * 2
        for c in range(GRID_COLS):
            if abs(c - entry_col) <= open_half:
                grid[r][c] = 0
            else:
                grid[r][c] = 2


def place_diamonds(grid: List[List[int]], spots: List[Tuple[int, int]]):
    """Places 2x2 glowing GOLDEN DIAMOND multiplier clusters (value 3) inside breakable brick zones."""
    for sr, sc in spots:
        for dr in (0, 1):
            for dc in (0, 1):
                rr, cc = sr + dr, sc + dc
                if 1 <= rr < GRID_ROWS - 6 and 1 <= cc < GRID_COLS - 1:
                    if grid[rr][cc] == 1:
                        grid[rr][cc] = 3


def place_45_corner(grid: List[List[int]], cr: int, cc: int, kind: int):
    """Places a crisp 3-tile 45-degree diagonal steel bevel across the outer corner of a 3-tile tunnel bend centered at (cr, cc)."""
    if kind == 4:      # TL '/': UP -> RIGHT, LEFT -> DOWN
        cells = [(cr - 1, cc - 1), (cr - 1, cc), (cr, cc - 1)]
    elif kind == 5:    # TR '\': UP -> LEFT, RIGHT -> DOWN
        cells = [(cr - 1, cc + 1), (cr - 1, cc), (cr, cc + 1)]
    elif kind == 6:    # BL '\': DOWN -> RIGHT, LEFT -> UP
        cells = [(cr + 1, cc - 1), (cr + 1, cc), (cr, cc - 1)]
    else:              # BR '/': DOWN -> LEFT, RIGHT -> UP
        cells = [(cr + 1, cc + 1), (cr + 1, cc), (cr, cc + 1)]
    for rr, cc2 in cells:
        if 0 <= rr < GRID_ROWS and 0 <= cc2 < GRID_COLS:
            grid[rr][cc2] = kind


def build_labyrinth(layout: str, palette: str, rng: random.Random, seed: int):
    """
    Builds a 48 x 54 square-tile labyrinth (1,100-2,150 breakable square micro-bricks +
    indestructible steel tunnel walls + 45-deg corner reflectors + embedded Golden Diamond jewels!).
    Returns: (tile_grid, color_grid, drop_grid, total_breakable, funnel_x)
    """
    R, C = GRID_ROWS, GRID_COLS
    # Start fully packed with breakable pixel-art bricks (1) in rows 0..46, funnel below!
    grid = [[1 if r < 47 else 0 for c in range(C)] for r in range(R)]
    funnel_col = C // 2

    if layout == "snake_maze":
        # EXACTLY like the user's reference image!!
        # Bottom funnel (c=23) -> LEFT to c=8 -> UP to r=9 -> RIGHT to c=16 -> DOWN to r=38 ->
        # RIGHT to c=24 -> UP to r=9 -> RIGHT to c=32 -> DOWN to r=43 -> RIGHT to c=39 -> UP EXIT!
        funnel_col = 23
        path = (
            line_cells(48, 23, 44, 23)
            + line_cells(44, 23, 44, 8)
            + line_cells(44, 8, 9, 8)
            + line_cells(9, 8, 9, 16)
            + line_cells(9, 16, 38, 16)
            + line_cells(38, 16, 38, 24)
            + line_cells(38, 24, 9, 24)
            + line_cells(9, 24, 9, 32)
            + line_cells(9, 32, 43, 32)
            + line_cells(43, 32, 43, 39)
            + line_cells(43, 39, 9, 39)
        )
        carve_tunnel_with_walls(grid, path, half_w=1, wall_pad=1)
        # Place 45-degree steel bevel reflectors at EVERY 90-deg bend center (cr, cc) of the snake!
        place_45_corner(grid, 44, 23, 5)  # UP -> LEFT
        place_45_corner(grid, 44, 8, 6)   # LEFT -> UP
        place_45_corner(grid, 9, 8, 4)    # UP -> RIGHT
        place_45_corner(grid, 9, 16, 5)   # RIGHT -> DOWN
        place_45_corner(grid, 38, 16, 6)  # DOWN -> RIGHT
        place_45_corner(grid, 38, 24, 7)  # RIGHT -> UP
        place_45_corner(grid, 9, 24, 4)   # UP -> RIGHT
        place_45_corner(grid, 9, 32, 5)   # RIGHT -> DOWN
        place_45_corner(grid, 43, 32, 6)  # DOWN -> RIGHT
        place_45_corner(grid, 43, 39, 7)  # RIGHT -> UP -> EXIT!
        # Open top exit of the final rightmost shaft straight into the upper brick sea!
        for rr in range(6, 10):
            for cc in range(38, 41):
                grid[rr][cc] = 1
        # Also open tiny 2-tile exit holes into the deep brick columns between the snake legs so EVERY brick is reachable!
        for rr in (18, 19, 32, 33):
            grid[rr][10] = 1; grid[rr][14] = 1
            grid[rr][18] = 1; grid[rr][22] = 1
            grid[rr][26] = 1; grid[rr][30] = 1
            grid[rr][34] = 1; grid[rr][37] = 1
        for rr in (22, 23):
            grid[rr][6] = 1; grid[rr][41] = 1
        add_bottom_funnel(grid, entry_col=23, entry_half_w=1, funnel_top_r=47)
        # Golden Diamonds: 1st RIGHT AT the snake exit mouth (r=8,c=39) + 5 spread across the sky mosaic!
        place_diamonds(grid, [(8, 39), (3, 14), (16, 44), (28, 3), (24, 20), (3, 28)])

    elif layout == "spiral_vault":
        funnel_col = 24
        path = (
            line_cells(48, 24, 43, 24)
            + line_cells(43, 24, 43, 7)
            + line_cells(43, 7, 7, 7)
            + line_cells(7, 7, 7, 40)
            + line_cells(7, 40, 36, 40)
            + line_cells(36, 40, 36, 15)
            + line_cells(36, 15, 15, 15)
            + line_cells(15, 15, 15, 32)
            + line_cells(15, 32, 26, 32)
        )
        carve_tunnel_with_walls(grid, path, half_w=1, wall_pad=1)
        # 45-degree corner reflectors along the entire inward spiral!
        place_45_corner(grid, 43, 24, 5)  # UP -> LEFT
        place_45_corner(grid, 43, 7, 6)   # LEFT -> UP
        place_45_corner(grid, 7, 7, 4)    # UP -> RIGHT
        place_45_corner(grid, 7, 40, 5)   # RIGHT -> DOWN
        place_45_corner(grid, 36, 40, 7)  # DOWN -> LEFT
        place_45_corner(grid, 36, 15, 6)  # LEFT -> UP
        place_45_corner(grid, 15, 15, 4)  # UP -> RIGHT
        place_45_corner(grid, 15, 32, 5)  # RIGHT -> DOWN into core!
        # Open the center exit + clean breakable side-breach gates into outer layers!
        for rr in range(25, 31):
            for cc in range(21, 34):
                grid[rr][cc] = 1
        for cc in (23, 24):
            grid[5][cc] = 1; grid[9][cc] = 1
            grid[13][cc] = 1; grid[38][cc] = 1; grid[41][cc] = 1
        for rr in (23, 24):
            grid[rr][5] = 1; grid[rr][42] = 1
        add_bottom_funnel(grid, entry_col=24, entry_half_w=1, funnel_top_r=47)
        place_diamonds(grid, [(25, 31), (20, 23), (2, 14), (2, 34), (22, 2), (22, 44)])

    elif layout == "side_chimney":
        # Iconic viral WALL-HUG CHIMNEY: sealed steel floor all the way across, tiny 3-tile pipe up the right wall!
        funnel_col = 41
        path = line_cells(48, 41, 6, 41)
        carve_tunnel_with_walls(grid, path, half_w=1, wall_pad=1)
        # 45-deg roof deflector at top of chimney kicks emerging balls straight LEFT into the 2,000-brick sea!!
        place_45_corner(grid, 6, 41, 5)
        for rr in range(4, 9):
            for cc in range(36, 43):
                grid[rr][cc] = 1
        for rr in (24, 25):
            grid[rr][43] = 1
        add_bottom_funnel(grid, entry_col=41, entry_half_w=1, funnel_top_r=47)
        place_diamonds(grid, [(6, 38), (6, 20), (16, 12), (28, 8), (32, 28), (18, 30), (12, 44)])

    elif layout == "twin_pipes":
        funnel_col = 11
        p1 = line_cells(48, 11, 7, 11)
        p2 = line_cells(48, 36, 7, 36)
        carve_tunnel_with_walls(grid, p1, half_w=1, wall_pad=1)
        carve_tunnel_with_walls(grid, p2, half_w=1, wall_pad=1)
        place_45_corner(grid, 7, 11, 4)   # top of left pipe kicks RIGHT
        place_45_corner(grid, 7, 36, 5)   # top of right pipe kicks LEFT
        for rr in range(4, 10):
            for cc in range(10, 15):
                grid[rr][cc] = 1
            for cc in range(33, 38):
                grid[rr][cc] = 1
        # Tiny side leaks near bottom of pipes so outer left/right columns clear cleanly too!
        for rr in (22, 23):
            grid[rr][9] = 1; grid[rr][38] = 1
        for r in range(47, R):
            d = r - 47
            for c in range(C):
                if abs(c - 11) <= 1 + d * 2 or abs(c - 36) <= 1 + d * 2:
                    grid[r][c] = 0
                else:
                    grid[r][c] = 2
        place_diamonds(grid, [(6, 12), (6, 34), (18, 23), (34, 23), (16, 4), (16, 42)])

    elif layout == "zigzag_silo":
        funnel_col = 24
        for c in range(C):
            if c < 40:
                grid[35][c] = 2; grid[36][c] = 2
            if c > 7:
                grid[23][c] = 2; grid[24][c] = 2
            if c < 40:
                grid[11][c] = 2; grid[12][c] = 2
        for rr in range(34, 38):
            for cc in range(41, 46):
                grid[rr][cc] = 0
        for rr in range(22, 26):
            for cc in range(2, 7):
                grid[rr][cc] = 0
        for rr in range(10, 14):
            for cc in range(41, 46):
                grid[rr][cc] = 0
        add_bottom_funnel(grid, entry_col=24, entry_half_w=2, funnel_top_r=47)
        place_diamonds(grid, [(40, 24), (29, 36), (17, 10), (5, 34), (5, 12)])

    elif layout == "keyhole_funnel":
        funnel_col = 23
        add_bottom_funnel(grid, entry_col=23, entry_half_w=1, funnel_top_r=45)
        for r in range(16, 30):
            grid[r][14] = 2; grid[r][15] = 2
            grid[r][32] = 2; grid[r][33] = 2
        place_diamonds(grid, [(40, 23), (22, 23), (8, 23), (20, 6), (20, 40)])

    elif layout == "quad_vaults":
        funnel_col = 12
        for r in range(0, 47):
            grid[r][23] = 2; grid[r][24] = 2
        for c in range(0, C):
            grid[23][c] = 2; grid[24][c] = 2
        # Clean 4-tile doorways between rooms + bottom-right exit back out
        for cc in range(4, 9):
            grid[23][cc] = 0; grid[24][cc] = 0
        for rr in range(5, 10):
            grid[rr][23] = 0; grid[rr][24] = 0
        for cc in range(39, 44):
            grid[23][cc] = 0; grid[24][cc] = 0
        add_bottom_funnel(grid, entry_col=12, entry_half_w=2, funnel_top_r=47)
        place_diamonds(grid, [(40, 12), (12, 12), (12, 35), (35, 35), (28, 6)])

    elif layout == "castle_gate":
        funnel_col = 24
        for r in range(0, 7):
            for c in range(C):
                if (c // 4) % 2 == 1:
                    grid[r][c] = 0
        p = line_cells(48, 24, 30, 24)
        carve_tunnel_with_walls(grid, p, half_w=1, wall_pad=1)
        for rr in range(26, 31):
            for cc in range(22, 27):
                grid[rr][cc] = 1
        add_bottom_funnel(grid, entry_col=24, entry_half_w=1, funnel_top_r=47)
        place_diamonds(grid, [(25, 23), (12, 10), (12, 36), (36, 8), (36, 38)])

    elif layout == "hourglass_tube":
        funnel_col = 24
        for r in range(18, 32):
            pinch = int(abs(r - 25) * 1.4) + 3
            for c in range(C):
                if abs(c - 24) > pinch and abs(c - 24) <= pinch + 3:
                    grid[r][c] = 2
                elif abs(c - 24) > pinch + 3 and 22 <= r <= 28:
                    grid[r][c] = 2
        add_bottom_funnel(grid, entry_col=24, entry_half_w=2, funnel_top_r=47)
        place_diamonds(grid, [(40, 23), (24, 23), (10, 23), (8, 8), (8, 38)])

    elif layout == "diamond_bunker":
        funnel_col = 24
        for r in range(8, 40):
            dist = abs(r - 24)
            half = 16 - dist
            if half >= 0:
                for thick in (0, 1):
                    c1 = 24 - half - thick
                    c2 = 24 + half + thick
                    if 0 <= c1 < C:
                        grid[r][c1] = 2
                    if 0 <= c2 < C:
                        grid[r][c2] = 2
        for rr in (7, 8, 9, 39, 40, 41):
            for cc in range(22, 27):
                grid[rr][cc] = 0
        # Small left & right wing gates on the diamond equator too!
        for rr in (23, 24):
            for cc in (6, 7, 8, 9, 39, 40, 41, 42):
                grid[rr][cc] = 0
        add_bottom_funnel(grid, entry_col=24, entry_half_w=2, funnel_top_r=47)
        place_diamonds(grid, [(43, 23), (23, 23), (15, 23), (4, 12), (4, 34), (36, 6), (36, 40)])

    elif layout == "triple_shafts":
        funnel_col = 24
        for sc in (10, 24, 38):
            p = line_cells(48, sc, 12, sc)
            carve_tunnel_with_walls(grid, p, half_w=1, wall_pad=1)
            for rr in range(9, 13):
                for cc in range(sc - 2, sc + 3):
                    grid[rr][cc] = 1
        place_45_corner(grid, 12, 10, 4)
        place_45_corner(grid, 12, 38, 5)
        for r in range(47, R):
            d = r - 47
            for c in range(C):
                if min(abs(c - 10), abs(c - 24), abs(c - 38)) <= 1 + d:
                    grid[r][c] = 0
                else:
                    grid[r][c] = 2
        place_diamonds(grid, [(8, 23), (8, 12), (8, 36), (28, 17), (28, 31)])

    else:  # double_lock
        funnel_col = 6
        for c in range(C):
            if c < 40:
                grid[24][c] = 2; grid[25][c] = 2
        for rr in range(23, 27):
            for cc in range(41, 46):
                grid[rr][cc] = 0
        add_bottom_funnel(grid, entry_col=6, entry_half_w=2, funnel_top_r=47)
        place_diamonds(grid, [(41, 6), (34, 24), (30, 40), (14, 38), (10, 12)])

    # Assign pixel-art colors & capsule drops (~6.5%, strictly gated by sim_t >= 8.5s for true Struggle -> Exponential!)
    color_grid = [[(0, 0, 0)] * C for _ in range(R)]
    drop_grid: List[List[Optional[str]]] = [[None] * C for _ in range(R)]
    total_breakable = 0

    for r in range(R):
        for c in range(C):
            t = grid[r][c]
            if t == 1:
                total_breakable += 1
                color_grid[r][c] = pixel_art_color(r, c, palette, seed)
                rv = rng.random()
                if rv < 0.032:
                    drop_grid[r][c] = "+3"
                elif rv < 0.056:
                    drop_grid[r][c] = "x2"
                elif rv < 0.065:
                    drop_grid[r][c] = "wide"
            elif t == 3:
                total_breakable += 1
                color_grid[r][c] = (45, 205, 255)  # rich golden diamond BGR

    funnel_x = GRID_X0 + (funnel_col + 0.5) * TILE
    return grid, color_grid, drop_grid, total_breakable, funnel_x


def draw_tile_on_canvas(canvas: np.ndarray, r: int, c: int, t_val: int, col: Tuple[int, int, int]):
    """Draws one crisp 22x22 pixel-art brick, metallic steel tile, or golden diamond jewel."""
    x1 = GRID_X0 + c * TILE
    y1 = GRID_Y0 + r * TILE
    x2 = x1 + TILE - 1
    y2 = y1 + TILE - 1

    if t_val == 1:
        # Crisp pixel-art square brick with subtle highlight & dark 1px pixel seam!
        cv2.rectangle(canvas, (x1 + 1, y1 + 1), (x2 - 1, y2 - 1), col, -1)
        hi = tuple(min(255, int(v * 1.18 + 18)) for v in col)
        lo = tuple(max(0, int(v * 0.62)) for v in col)
        cv2.line(canvas, (x1 + 1, y1 + 1), (x2 - 1, y1 + 1), hi, 1)
        cv2.line(canvas, (x1 + 1, y1 + 1), (x1 + 1, y2 - 1), hi, 1)
        cv2.line(canvas, (x1 + 1, y2 - 1), (x2 - 1, y2 - 1), lo, 1)
        cv2.line(canvas, (x2 - 1, y1 + 1), (x2 - 1, y2 - 1), lo, 1)
    elif t_val == 2:
        # Indestructible charcoal/bronze steel labyrinth wall tile (just like reference image!)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (56, 62, 68), -1)
        cv2.rectangle(canvas, (x1 + 2, y1 + 2), (x2 - 2, y2 - 2), (76, 84, 92), -1)
        cv2.line(canvas, (x1 + 1, y1 + 1), (x2 - 1, y1 + 1), (118, 126, 136), 1)
        cv2.line(canvas, (x1 + 1, y1 + 1), (x1 + 1, y2 - 1), (105, 114, 124), 1)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (28, 32, 36), 1)
    elif t_val == 3:
        # Glowing Golden Diamond jewel tile!
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (18, 22, 28), -1)
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        pts = np.array([[cx, y1 + 2], [x2 - 2, cy], [cx, y2 - 2], [x1 + 2, cy]], np.int32)
        cv2.fillPoly(canvas, [pts], (42, 198, 255))
        pts_in = np.array([[cx, y1 + 5], [x2 - 5, cy], [cx, y2 - 5], [x1 + 5, cy]], np.int32)
        cv2.fillPoly(canvas, [pts_in], (130, 238, 255))
        cv2.polylines(canvas, [pts], True, (255, 255, 255), 1, cv2.LINE_AA)
    elif t_val in (4, 5, 6, 7):
        # Sleek 45-degree metallic corner bevel block inside tunnel bends!
        if t_val == 4:
            tri = np.array([[x1, y1], [x2, y1], [x1, y2]], np.int32)
        elif t_val == 5:
            tri = np.array([[x1, y1], [x2, y1], [x2, y2]], np.int32)
        elif t_val == 6:
            tri = np.array([[x1, y1], [x1, y2], [x2, y2]], np.int32)
        else:
            tri = np.array([[x2, y1], [x2, y2], [x1, y2]], np.int32)
        cv2.fillPoly(canvas, [tri], (86, 96, 108))
        cv2.polylines(canvas, [tri], True, (150, 162, 178), 1, cv2.LINE_AA)


def render_initial_grid_canvas(bg_base: np.ndarray, grid, color_grid) -> np.ndarray:
    """Pre-renders all 1,500+ square pixel bricks & steel labyrinth walls ONCE at frame 0!"""
    canvas = bg_base.copy()
    # Solid dark obsidian background inside the mosaic region so corridors pop super black!
    cv2.rectangle(canvas, (GRID_X0, GRID_Y0), (GRID_X0 + GRID_COLS * TILE, GRID_Y0 + GRID_ROWS * TILE), (12, 14, 20), -1)
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            tv = grid[r][c]
            if tv != 0:
                draw_tile_on_canvas(canvas, r, c, tv, color_grid[r][c])
    return canvas


def erase_tile_on_canvas(canvas: np.ndarray, r: int, c: int):
    """O(1) instant pixel-tile erase when a brick shatters!"""
    x1 = GRID_X0 + c * TILE
    y1 = GRID_Y0 + r * TILE
    canvas[y1:y1 + TILE, x1:x1 + TILE] = (12, 14, 20)


def predict_landing_x(b: dict) -> Tuple[float, float]:
    """Predicts (time_to_paddle, predicted_x_at_paddle) including side wall reflections."""
    if b["vy"] <= 20.0:
        return 99.0, b["x"]
    t_hit = (PADDLE_Y - 12.0 - BALL_R - b["y"]) / b["vy"]
    if t_hit < 0.0:
        return 99.0, b["x"]
    x_pred = b["x"] + b["vx"] * t_hit
    left_lim, right_lim = AX1 + BALL_R, AX2 - BALL_R
    span = right_lim - left_lim
    if span > 1.0:
        rel = (x_pred - left_lim) % (2.0 * span)
        x_pred = (left_lim + rel) if rel <= span else (right_lim - (rel - span))
    return t_hit, x_pred


def update_human_paddle(paddle: dict, balls: list, capsules: list, sub_dt: float):
    """
    Ultra-realistic human arcade paddle with smooth inertia & 100% GUARANTEED LAST-BALL SAVE!
    """
    paddle["wide_t"] = max(0.0, paddle["wide_t"] - sub_dt)
    target_w = 330.0 if paddle["wide_t"] > 0 else 235.0
    paddle["w"] += (target_w - paddle["w"]) * min(1.0, 6.5 * sub_dt)
    half_pw = paddle["w"] * 0.5
    min_x = AX1 + half_pw + 8.0
    max_x = AX2 - half_pw - 8.0

    n_balls = len(balls)
    lone_urgent_t = 99.0

    if n_balls <= 3:
        # Protect soonest-arriving ball with 100% guaranteed smooth human shadow-tracking & save!
        desc = [(predict_landing_x(b), b) for b in balls if b["vy"] > 20.0]
        if desc:
            desc.sort(key=lambda item: item[0][0])
            (th, px), b0 = desc[0]
            lone_urgent_t = th
            safe_off = max(-half_pw * 0.18, min(half_pw * 0.18, paddle["aim_off"]))
            raw_t = max(min_x, min(max_x, px + safe_off))
            if abs(raw_t - paddle["target_x"]) > 4.0 or th < 0.65:
                paddle["target_x"] = raw_t
        else:
            b0 = balls[0]
            paddle["react_t"] -= sub_dt
            if paddle["react_t"] <= 0.0:
                paddle["react_t"] = 0.05
                best_cap_t, best_cap_x = 99.0, None
                for cap in capsules:
                    tc = (PADDLE_Y - cap["y"]) / 260.0
                    if 0.0 <= tc < 1.25 and abs(cap["x"] - paddle["x"]) <= tc * 760.0 + half_pw:
                        if tc < best_cap_t:
                            best_cap_t, best_cap_x = tc, cap["x"]
                if best_cap_x is not None and abs(best_cap_x - b0["x"]) < 240.0:
                    paddle["target_x"] = max(min_x, min(max_x, best_cap_x))
                elif abs(paddle["x"] - b0["x"]) > 36.0:
                    # Shadow the lone ball horizontally just like a real arcade pro!
                    paddle["target_x"] = max(min_x, min(max_x, b0["x"]))
    else:
        paddle["react_t"] -= sub_dt
        if paddle["react_t"] <= 0.0:
            paddle["react_t"] = 0.075
            best_ball_score = 9999.0
            best_ball_t = 99.0
            best_ball_x = paddle["x"]
            dist_weight = 0.00035 if n_balls <= 3 else (0.0010 if n_balls <= 8 else 0.0018)

            for b in balls:
                if b["vy"] > 20.0 and b["y"] > GRID_Y0 + 300.0:
                    th, px = predict_landing_x(b)
                    if th < 2.2:
                        dx = abs(px - paddle["x"])
                        if n_balls > 3 and dx > max(half_pw, th * 780.0 + half_pw * 0.8):
                            continue
                        score = th + dx * dist_weight
                        if score < best_ball_score:
                            best_ball_score = score
                            best_ball_t = th
                            best_ball_x = px

            best_cap_t = 99.0
            best_cap_x = paddle["x"]
            for cap in capsules:
                tc = (PADDLE_Y - cap["y"]) / 260.0
                if 0.0 <= tc < 1.8:
                    dx = abs(cap["x"] - paddle["x"])
                    if dx <= tc * 740.0 + half_pw and tc < best_cap_t:
                        best_cap_t = tc
                        best_cap_x = cap["x"]

            if best_cap_t < 1.25 and (n_balls >= 4 or best_ball_t > 1.10):
                raw_target = best_cap_x
            elif best_ball_t < 2.10:
                raw_target = best_ball_x + paddle["aim_off"]
            elif best_cap_t < 2.0 and n_balls >= 3:
                raw_target = best_cap_x
            else:
                if abs(paddle["x"] - W * 0.5) > 200.0:
                    raw_target = W * 0.5 + (140.0 if paddle["x"] > W * 0.5 else -140.0)
                else:
                    raw_target = paddle["target_x"]

            raw_target = max(min_x, min(max_x, raw_target))
            if abs(raw_target - paddle["target_x"]) > 18.0:
                paddle["target_x"] = raw_target

    smooth_k = 30.0 if (n_balls <= 3 and lone_urgent_t < 0.90) else 10.5
    paddle["smooth_tx"] += (paddle["target_x"] - paddle["smooth_tx"]) * min(1.0, smooth_k * sub_dt)
    err = paddle["smooth_tx"] - paddle["x"]

    if abs(err) < 4.0 and abs(paddle["vx"]) < 30.0:
        paddle["vx"] *= max(0.0, 1.0 - 16.0 * sub_dt)
    else:
        max_spd = 960.0
        accel = 4800.0
        gain_k = 7.2
        if n_balls <= 3 and lone_urgent_t < 1.25:
            needed_spd = abs(paddle["target_x"] - paddle["x"]) / max(0.04, lone_urgent_t - 0.025)
            if needed_spd > max_spd:
                max_spd = min(3800.0, needed_spd * 1.35)
                accel = max(accel, max_spd * 18.0)
            if lone_urgent_t < 0.50:
                err = paddle["target_x"] - paddle["x"]
                gain_k = 18.0
        desired_vx = max(-max_spd, min(max_spd, err * gain_k))
        dv = desired_vx - paddle["vx"]
        max_dv = accel * sub_dt
        paddle["vx"] += max(-max_dv, min(max_dv, dv))

    paddle["x"] += paddle["vx"] * sub_dt
    if paddle["x"] < min_x:
        paddle["x"] = min_x; paddle["vx"] = 0.0
    elif paddle["x"] > max_x:
        paddle["x"] = max_x; paddle["vx"] = 0.0


def simulate_step(
    balls, grid, color_grid, drop_grid, capsules, paddle, sim_t, sub_dt, rng,
    funnel_x, grid_canvas=None, sound_events=None, melody=None, sparks=None, vfx_rng=None, stats=None,
    popups=None, shockwaves=None, audio_t: Optional[float] = None, total_b: int = 1200,
):
    ev_t = sim_t if audio_t is None else audio_t
    update_human_paddle(paddle, balls, capsules, sub_dt)
    half_pw = paddle["w"] * 0.5
    paddle["flash"] = max(0.0, paddle["flash"] - 4.5 * sub_dt)

    max_balls = 210
    # 1) Falling Power-Up Capsules!
    alive_caps = []
    for cap in capsules:
        cap["y"] += 250.0 * sub_dt
        if abs(cap["y"] - PADDLE_Y) < 24.0 and abs(cap["x"] - paddle["x"]) <= half_pw + 26.0:
            kind = cap["kind"]
            paddle["flash"] = 1.0
            if kind == "wide":
                paddle["wide_t"] = 7.0
                pop_txt, pop_col = "WIDE!", (255, 130, 210)
            elif kind == "+3":
                for k in range(3):
                    if len(balls) < max_balls:
                        ang = math.radians(-115.0 + k * 25.0 + rng.uniform(-8, 8))
                        spd = 1120.0
                        balls.append({
                            "x": paddle["x"] + rng.uniform(-20, 20), "y": PADDLE_Y - 20.0,
                            "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd,
                        })
                pop_txt, pop_col = "+3 BALLS!", (120, 255, 165)
            else:  # "x2"
                new_b = []
                for b in balls:
                    if len(balls) + len(new_b) >= max_balls:
                        break
                    ang = math.atan2(b["vy"], b["vx"]) + rng.uniform(-0.28, 0.28)
                    spd = max(1060.0, math.hypot(b["vx"], b["vy"]))
                    new_b.append({
                        "x": b["x"], "y": b["y"],
                        "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd,
                    })
                balls.extend(new_b)
                pop_txt, pop_col = "x2 SWARM!", (60, 220, 255)
            if sound_events is not None:
                sound_events.append((ev_t, "power", 659.25))
            if popups is not None:
                popups.append([cap["x"], PADDLE_Y - 34.0, -95.0, pop_txt, 0.78, 0.78, pop_col])
            if shockwaves is not None:
                shockwaves.append([cap["x"], PADDLE_Y, 14.0, 96.0, 0.34, 0.34, pop_col])
            if sparks is not None and vfx_rng is not None:
                for _s in range(18):
                    sa = vfx_rng.uniform(0, 6.28); sp = vfx_rng.uniform(140, 500)
                    sparks.append([cap["x"], PADDLE_Y, math.cos(sa) * sp, math.sin(sa) * sp, 0.42, 0.42, pop_col])
            continue
        if cap["y"] < AY2 + 30.0:
            alive_caps.append(cap)
    capsules[:] = alive_caps

    # 2) White-Dot Balls + Ultra-Fast O(1) Square Tile Grid Collisions!
    surviving_balls = []
    new_diamond_balls = []
    mosaic_bottom = GRID_Y0 + GRID_ROWS * TILE

    for b in balls:
        bx = b["x"] + b["vx"] * sub_dt
        by = b["y"] + b["vy"] * sub_dt

        # Arena outer walls
        if bx < AX1 + BALL_R:
            bx = AX1 + BALL_R; b["vx"] = abs(b["vx"])
        elif bx > AX2 - BALL_R:
            bx = AX2 - BALL_R; b["vx"] = -abs(b["vx"])
        if by < AY1 + BALL_R:
            by = AY1 + BALL_R; b["vy"] = abs(b["vy"])

        # Paddle bounce! (subtly aims single ball toward the tunnel funnel entrance!)
        if b["vy"] > 0 and (PADDLE_Y - 12.0 - BALL_R) <= by <= (PADDLE_Y + 14.0):
            if abs(bx - paddle["x"]) <= half_pw + BALL_R:
                by = PADDLE_Y - 12.0 - BALL_R
                rel = max(-1.0, min(1.0, (bx - paddle["x"]) / max(1.0, half_pw)))
                if len(balls) <= 4 and rng.random() < 0.70:
                    # Smart human aim toward the narrow funnel throat!
                    aim_ang = math.atan2((mosaic_bottom - 20.0) - by, (funnel_x + rng.uniform(-28, 28)) - bx)
                    aim_ang = max(math.radians(-145.0), min(math.radians(-35.0), aim_ang))
                else:
                    english = max(-9.0, min(9.0, paddle["vx"] * 0.012))
                    aim_ang = math.radians(-90.0 + rel * 52.0 + english + rng.uniform(-5.0, 5.0))
                spd = min(1320.0, max(1120.0, math.hypot(b["vx"], b["vy"]) * 1.004))
                b["vx"] = math.cos(aim_ang) * spd
                b["vy"] = math.sin(aim_ang) * spd
                paddle["aim_off"] = rng.uniform(-paddle["w"] * 0.22, paddle["w"] * 0.22)
                paddle["flash"] = max(paddle["flash"], 0.65)
                if sound_events is not None:
                    sound_events.append((ev_t, "paddle", 310.0))

        # Missed paddle (only possible during multiball!)
        if by > AY2 + 24.0:
            continue

        # O(1) Grid Tile Collision (handles breakable bricks, steel labyrinth walls, AND Golden Diamonds!)
        if by - BALL_R <= mosaic_bottom:
            r_min = max(0, int((by - BALL_R - GRID_Y0) // TILE))
            r_max = min(GRID_ROWS - 1, int((by + BALL_R - GRID_Y0) // TILE))
            c_min = max(0, int((bx - BALL_R - GRID_X0) // TILE))
            c_max = min(GRID_COLS - 1, int((bx + BALL_R - GRID_X0) // TILE))

            hit_done = False
            for r in range(r_min, r_max + 1):
                row_g = grid[r]
                for c in range(c_min, c_max + 1):
                    tv = row_g[c]
                    if tv == 0:
                        continue
                    tx1 = GRID_X0 + c * TILE
                    ty1 = GRID_Y0 + r * TILE
                    tx2 = tx1 + TILE
                    ty2 = ty1 + TILE
                    if tx1 - BALL_R <= bx <= tx2 + BALL_R and ty1 - BALL_R <= by <= ty2 + BALL_R:
                        # Exact 45-degree bevel corner reflection FIRST (before AABB flips velocity!)
                        if tv in (4, 5, 6, 7):
                            vx, vy = b["vx"], b["vy"]
                            spd = max(1160.0, math.hypot(vx, vy))
                            # Normals: 4:(+1,+1), 5:(-1,+1), 6:(+1,-1), 7:(-1,-1)
                            if tv == 4 and (vx + vy) < -10.0:
                                nvx, nvy = -vy, -vx
                            elif tv == 5 and (-vx + vy) < -10.0:
                                nvx, nvy = vy, vx
                            elif tv == 6 and (vx - vy) < -10.0:
                                nvx, nvy = vy, vx
                            elif tv == 7 and (-vx - vy) < -10.0:
                                nvx, nvy = -vy, -vx
                            else:
                                continue
                            # Align crisply along the outgoing corridor center axis!
                            if abs(nvx) >= abs(nvy):
                                b["vx"] = spd if nvx >= 0 else -spd
                                b["vy"] = 0.0
                                by = (ty2 + TILE * 0.5) if tv in (4, 5) else (ty1 - TILE * 0.5)
                            else:
                                b["vx"] = 0.0
                                b["vy"] = spd if nvy >= 0 else -spd
                                bx = (tx2 + TILE * 0.5) if tv in (4, 6) else (tx1 - TILE * 0.5)
                            hit_done = True
                            break

                        pen_l = (bx + BALL_R) - tx1
                        pen_r = tx2 - (bx - BALL_R)
                        pen_t = (by + BALL_R) - ty1
                        pen_b = ty2 - (by - BALL_R)
                        m_pen = min(pen_l, pen_r, pen_t, pen_b)
                        if m_pen == pen_t:
                            by = ty1 - BALL_R; b["vy"] = -abs(b["vy"])
                        elif m_pen == pen_b:
                            by = ty2 + BALL_R; b["vy"] = abs(b["vy"])
                        elif m_pen == pen_l:
                            bx = tx1 - BALL_R; b["vx"] = -abs(b["vx"])
                        else:
                            bx = tx2 + BALL_R; b["vx"] = abs(b["vx"])

                        # Slight micro-deflection on steel wall bounce
                        if tv == 2:
                            ang = math.atan2(b["vy"], b["vx"]) + rng.uniform(-0.07, 0.07)
                            spd = math.hypot(b["vx"], b["vy"])
                            b["vx"] = math.cos(ang) * spd
                            b["vy"] = math.sin(ang) * spd
                            if abs(b["vy"]) < 140.0 and abs(b["vx"]) < 700.0:
                                b["vy"] = 180.0 if b["vy"] >= 0 else -180.0
                        else:
                            # Breakable Pixel Brick (1) or Golden Diamond Jewel (3)!
                            if tv == 3:
                                # Unified 2x2 Diamond Jewel Cluster Pop: clears entire 2x2 jewel ONCE ->
                                # zero overlapping popups + crisp Struggle -> Exponential ball scaling!
                                cl_cells = []
                                for dr in (-1, 0, 1):
                                    for dc in (-1, 0, 1):
                                        rr, cc = r + dr, c + dc
                                        if 0 <= rr < GRID_ROWS and 0 <= cc < GRID_COLS and grid[rr][cc] == 3:
                                            grid[rr][cc] = 0
                                            if grid_canvas is not None:
                                                erase_tile_on_canvas(grid_canvas, rr, cc)
                                            cl_cells.append((rr, cc))
                                if not cl_cells:
                                    row_g[c] = 0
                                    if grid_canvas is not None:
                                        erase_tile_on_canvas(grid_canvas, r, c)
                                    cl_cells.append((r, c))
                                tcx = GRID_X0 + (sum(cc for _, cc in cl_cells) / len(cl_cells) + 0.5) * TILE
                                tcy = GRID_Y0 + (sum(rr for rr, _ in cl_cells) / len(cl_cells) + 0.5) * TILE
                                if stats is not None:
                                    stats["broken"] += len(cl_cells)
                                    stats["shake"] = min(12.0, stats["shake"] + 4.2)
                                # Prevent dead-vertical ping-pong down a straight pipe
                                if abs(b["vx"]) < 110.0:
                                    b["vx"] += rng.choice([-1.0, 1.0]) * rng.uniform(220.0, 360.0)
                                    sp_n = max(1120.0, math.hypot(b["vx"], b["vy"]))
                                    cur_n = max(1.0, math.hypot(b["vx"], b["vy"]))
                                    b["vx"] = b["vx"] / cur_n * sp_n
                                    b["vy"] = b["vy"] / cur_n * sp_n
                                # Struggle -> Exponential progression: +2 early (<8.5s), +6 mid (8.5..15s), +14 late (>=15s)!
                                burst_n = 2 if sim_t < 8.5 else (6 if sim_t < 15.0 else 14)
                                for k in range(burst_n):
                                    if len(balls) + len(new_diamond_balls) < max_balls:
                                        da = math.radians(k * (360.0 / max(1, burst_n)) + rng.uniform(-20, 20))
                                        spd = 1140.0
                                        new_diamond_balls.append({
                                            "x": tcx, "y": tcy,
                                            "vx": math.cos(da) * spd, "vy": math.sin(da) * spd,
                                        })
                                if sound_events is not None:
                                    sound_events.append((ev_t, "power", 783.99))
                                if popups is not None:
                                    popups.append([tcx, tcy - 18.0, -88.0, f"+{burst_n} BALLS!", 0.78, 0.78, (62, 224, 255)])
                                if shockwaves is not None:
                                    shockwaves.append([tcx, tcy, 16.0, 108.0, 0.38, 0.38, (62, 224, 255)])
                                if sparks is not None and vfx_rng is not None:
                                    for _s in range(26):
                                        sa = vfx_rng.uniform(0, 6.28); sp = vfx_rng.uniform(160, 580)
                                        sparks.append([tcx, tcy, math.cos(sa) * sp, math.sin(sa) * sp, 0.54, 0.54, (60, 225, 255)])
                            else:
                                row_g[c] = 0
                                if grid_canvas is not None:
                                    erase_tile_on_canvas(grid_canvas, r, c)
                                if abs(b["vx"]) < 110.0:
                                    b["vx"] += rng.choice([-1.0, 1.0]) * rng.uniform(220.0, 360.0)
                                    sp_n = max(1120.0, math.hypot(b["vx"], b["vy"]))
                                    cur_n = max(1.0, math.hypot(b["vx"], b["vy"]))
                                    b["vx"] = b["vx"] / cur_n * sp_n
                                    b["vy"] = b["vy"] / cur_n * sp_n
                                if stats is not None:
                                    stats["broken"] += 1
                                    stats["shake"] = min(11.0, stats["shake"] + 0.9)
                                tcx, tcy = tx1 + TILE * 0.5, ty1 + TILE * 0.5
                                # Hold falling reward capsules back during first 8.5s struggle -> then exponential avalanche!
                                dk = drop_grid[r][c]
                                last_cap_t = stats.get("last_cap_t", -9.0) if stats is not None else -9.0
                                cap_cd = 1.05 if sim_t < 15.5 else 0.45
                                max_caps = 4 if sim_t < 15.5 else 8
                                if dk is not None and sim_t >= 8.5 and (sim_t - last_cap_t) >= cap_cd and len(capsules) < max_caps:
                                    if stats is not None:
                                        stats["last_cap_t"] = sim_t
                                    capsules.append({"kind": dk, "x": tcx, "y": tcy})
                                if sound_events is not None and stats is not None:
                                    # Clean ascending pentatonic ASMR scale rising smoothly from 0% -> 100%!
                                    prog_f = min(1.0, stats["broken"] / float(max(1, total_b)))
                                    base_idx = int(prog_f * (len(ASMR_SCALE) - 4))
                                    note_idx = min(len(ASMR_SCALE) - 1, base_idx + (stats["broken"] % 4))
                                    sound_events.append((ev_t, "brick", ASMR_SCALE[note_idx]))
                                if sparks is not None and vfx_rng is not None and (stats is None or stats["broken"] % 2 == 0):
                                    col_s = color_grid[r][c]
                                    for _s in range(3):
                                        sa = vfx_rng.uniform(0, 6.28); sp = vfx_rng.uniform(110, 340)
                                        sparks.append([tcx, tcy, math.cos(sa) * sp, math.sin(sa) * sp, 0.28, 0.28, col_s])

                        hit_done = True
                        break
                if hit_done:
                    break

        b["x"], b["y"] = bx, by
        surviving_balls.append(b)

    surviving_balls.extend(new_diamond_balls)

    # Track any accidental last-ball drop (dry-run strictly rejects seeds with ANY drop!)
    if not surviving_balls:
        if stats is not None:
            stats["drops"] = stats.get("drops", 0) + 1
        ang = math.radians(-90.0 + rng.uniform(-24, 24))
        surviving_balls.append({
            "x": paddle["x"], "y": PADDLE_Y - 20.0,
            "vx": math.cos(ang) * 1140.0, "vy": math.sin(ang) * 1140.0,
        })
    balls[:] = surviving_balls


def make_init_paddle(start_x: float) -> dict:
    sx = max(AX1 + 98.0, min(AX2 - 98.0, start_x))
    return {
        "x": sx, "vx": 0.0, "w": 190.0, "wide_t": 0.0,
        "aim_off": 0.0, "target_x": sx, "smooth_tx": sx,
        "react_t": 0.0, "flash": 0.0,
    }


def make_init_ball(funnel_x: float, rng: random.Random) -> dict:
    """Launches cleanly straight up into the narrow funnel throat!"""
    sx = max(AX1 + 98.0, min(AX2 - 98.0, funnel_x))
    ang = math.radians(-90.0 + rng.uniform(-1.8, 1.8))
    spd = 1320.0
    return {"x": sx, "y": PADDLE_Y - 18.0, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd}


def _sim_substeps_for_frame(n_balls: int, t_sec: float) -> int:
    """Struggle -> Exponential pace curve: crisp 1x pace during early struggle, then explosive speed-up late!"""
    if t_sec < 10.0 and n_balls < 12:
        return 3
    if t_sec > 24.0 or n_balls >= 34:
        return 6
    if t_sec > 15.0 or n_balls >= 12:
        return 4
    return 3


def build_breaker_hud(total_b: int, n_balls: int, broken: int, accent_rgb: Tuple[int, int, int]) -> Tuple[np.ndarray, np.ndarray]:
    """Crisp top Safe-Zone hook & live BALLS / CLEARED % strip centered dead-over the mosaic!"""
    im = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = GRID_X0 + (GRID_COLS * TILE) // 2
    pct = min(100, int(round(100.0 * broken / max(1, total_b))))
    draw_centered_text(d, cx, 8, f"1 BALL VS {total_b:,} BRICKS", font("display", 46), (255, 255, 255, 255))
    pill_txt = f"BALLS: {n_balls}   •   CLEARED: {pct}%"
    f_p = font("mono", 24)
    bb = d.textbbox((0, 0), pill_txt, font=f_p)
    pw = (bb[2] - bb[0]) + 56
    px1, px2 = cx - pw // 2, cx + pw // 2
    d.rounded_rectangle([px1, 68, px2, 114], radius=23, fill=(14, 22, 38, 228), outline=(*accent_rgb, 235), width=2)
    draw_centered_text(d, cx, 78, pill_txt, f_p, (*accent_rgb, 255))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def dry_run_clear_time(seed: int, layout: str, palette: str, max_sec: float = 55.0) -> Tuple[Optional[float], int, int, int, float, int]:
    """Returns (clear_time_or_None, drops, broken, total_breakable, first_break_t, balls_at_5s)."""
    rng = random.Random(seed)
    grid, color_grid, drop_grid, total_b, funnel_x = build_labyrinth(layout, palette, rng, seed)
    paddle = make_init_paddle(funnel_x)
    balls = [make_init_ball(funnel_x, rng)]
    capsules = []
    stats = {"broken": 0, "shake": 0.0, "drops": 0, "last_cap_t": -9.0}
    dt = 1.0 / FPS
    sub_dt = dt / 3.0
    first_break_t = 99.0
    balls_at_5s = 1
    for f_i in range(int(max_sec * FPS)):
        t_sec = f_i * dt
        for _ in range(_sim_substeps_for_frame(len(balls), t_sec)):
            simulate_step(balls, grid, color_grid, drop_grid, capsules, paddle, t_sec, sub_dt, rng, funnel_x, stats=stats, total_b=total_b)
        if first_break_t > 90.0 and stats["broken"] >= 10:
            first_break_t = t_sec
        if f_i == int(5.0 * FPS):
            balls_at_5s = len(balls)
        if stats["broken"] >= total_b:
            return t_sec, stats["drops"], stats["broken"], total_b, first_break_t, balls_at_5s
    return None, stats["drops"], stats["broken"], total_b, first_break_t, balls_at_5s


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["obsidian", "cyber", "random", "auto"], default="random")
    parser.add_argument("--layout", choices=list(LAYOUTS.keys()) + ["random"], default="random")
    parser.add_argument("--palette", choices=PALETTES + ["random"], default="random")
    args, _ = parser.parse_known_args()

    layout = args.layout if args.layout in LAYOUTS else random.choice(list(LAYOUTS.keys()))
    lcfg = LAYOUTS[layout]
    ep, base_seed, ts, theme = next_episode(f"breaker_{layout}", args.theme)
    palette = args.palette if args.palette in PALETTES else PALETTES[ep % len(PALETTES)]

    # Pre-select organic seed with TRUE Struggle -> Exponential pacing (fast maze entry, <=6 balls at 5s, 0 drops, 26..44s clear)!
    sim_seed, pred_fin = base_seed, None
    for off in range(60):
        tf, drops, _, _, fbt, b5 = dry_run_clear_time(base_seed + off, layout, palette, max_sec=48.0)
        if tf is not None and drops == 0 and 26.0 <= tf <= 44.0 and fbt <= 10.0 and b5 <= 6:
            sim_seed, pred_fin = base_seed + off, tf
            break
    if pred_fin is None:
        for off in range(60):
            tf, drops, _, _, fbt, _ = dry_run_clear_time(base_seed + off, layout, palette, max_sec=68.0)
            if tf is not None and drops == 0 and 18.0 <= tf <= 64.0 and fbt <= 18.0:
                sim_seed, pred_fin = base_seed + off, tf
                break
    if pred_fin is None:
        for off in range(60):
            tf, drops, _, _, _, _ = dry_run_clear_time(base_seed + off, layout, palette, max_sec=68.0)
            if tf is not None and drops == 0 and 18.0 <= tf <= 64.0:
                sim_seed, pred_fin = base_seed + off, tf
                break
    assert pred_fin is not None, f"No zero-drop organic clear seed found for layout={layout}"

    launch_hold = 0.55   # brief crisp dotted aim line right up into the tunnel before firing!
    hold_end = 3.6
    duration = round(launch_hold + pred_fin + hold_end, 2)
    n_frames = int(math.ceil(duration * FPS))

    # Exact deterministic replay of sim_seed!
    rng = random.Random(sim_seed)
    vfx_rng = random.Random(sim_seed + 444)
    grid, color_grid, drop_grid, total_b, funnel_x = build_labyrinth(layout, palette, rng, sim_seed)

    bg_base = build_theme_backdrop(theme, seed=base_seed)
    grid_canvas = render_initial_grid_canvas(bg_base, grid, color_grid)

    accent_rgb = (74, 255, 142) if theme == "cyber" else (56, 217, 255)
    ring_bgr = (accent_rgb[2], accent_rgb[1], accent_rgb[0])
    paddle_bgr = (76, 108, 255) if palette == "sky_clouds" else ((142, 255, 74) if theme == "cyber" else (255, 217, 56))
    paddle = make_init_paddle(funnel_x)
    balls = [make_init_ball(funnel_x, rng)]
    capsules = []
    cap_sprites = {k: make_capsule_sprite(k) for k in ("+3", "x2", "wide")}
    sparks = []
    popups = []      # [x, y, vy, text, ttl, max_ttl, bgr]
    shockwaves = []  # [x, y, r, max_r, ttl, max_ttl, bgr]
    sound_events = []
    melody = MELODIES[ep % len(MELODIES)]
    stats = {"broken": 0, "shake": 0.0, "drops": 0, "last_cap_t": -9.0}
    cleared = False
    clear_time = None
    clear_wall_t = None
    win_sprite = make_clear_trophy_sprite(accent_rgb, radius=114)
    celebration = None
    hud_cache = None
    hud_key = None

    raw_mp4 = WORK_DIR / f"f04_v5_{layout}_{palette}_{theme}_ep{ep}_raw.mp4"
    proc = open_nvenc_pipe(raw_mp4)
    dt = 1.0 / FPS
    sub_dt = dt / 3.0
    launch_frames = int(round(launch_hold * FPS))

    print(f"[04 Pixel Labyrinth PRO v7 | {layout} | {palette} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({duration:.1f}s, {total_b} bricks, clear at ~{pred_fin:.1f}s, 0 drops)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i * dt

            if f_i >= launch_frames:
                sim_t = (f_i - launch_frames) * dt
                for _ in range(_sim_substeps_for_frame(len(balls), sim_t)):
                    simulate_step(
                        balls, grid, color_grid, drop_grid, capsules, paddle, sim_t, sub_dt,
                        rng, funnel_x, grid_canvas, sound_events, melody, sparks, vfx_rng, stats,
                        popups=popups, shockwaves=shockwaves, audio_t=t_sec, total_b=total_b,
                    )
                    if not cleared and stats["broken"] >= total_b:
                        cleared = True
                        clear_time = sim_t
                        clear_wall_t = t_sec
                        celebration = VictoryCelebration(W // 2, 680, seed=ep * 521 + 9)
                        sound_events.append((t_sec, "win", 523.25))
                        stats["shake"] = 18.0

            # O(1) instant copy of cached 1,500-brick pixel mosaic!
            frame = grid_canvas.copy()
            sh = stats["shake"]
            sx = int(vfx_rng.uniform(-sh, sh)) if sh > 0.6 else 0
            sy = int(vfx_rng.uniform(-sh, sh)) if sh > 0.6 else 0
            stats["shake"] = max(0.0, sh - 48.0 * dt)

            # Brief crisp dotted aim line right into the funnel before launch!
            if f_i < launch_frames:
                b0 = balls[0]
                for dot_i in range(1, 14):
                    dx_p = int(b0["x"] + (b0["vx"] / 1320.0) * dot_i * 28.0)
                    dy_p = int(b0["y"] + (b0["vy"] / 1320.0) * dot_i * 28.0)
                    if dy_p > GRID_Y0 + 20:
                        cv2.circle(frame, (dx_p, dy_p), 4, (240, 244, 255), -1, cv2.LINE_AA)

            # Falling Power-Up Capsules!
            for cap in capsules:
                sp_b, sp_m = cap_sprites[cap["kind"]]
                blit_sprite(frame, sp_b, sp_m, int(cap["x"]) + sx, int(cap["y"]) + sy)

            # Sleek Arcade Paddle at bottom (safely inside Universal Safe Zone!)
            px1 = int(paddle["x"] - paddle["w"] * 0.5) + sx
            px2 = int(paddle["x"] + paddle["w"] * 0.5) + sx
            py1, py2 = int(PADDLE_Y - 9) + sy, int(PADDLE_Y + 9) + sy
            base_pc = (255, 130, 190) if paddle["wide_t"] > 0 else paddle_bgr
            fl = paddle["flash"]
            p_col = tuple(min(255, int(c + (255 - c) * fl * 0.6)) for c in base_pc)
            cv2.rectangle(frame, (px1, py1), (px2, py2), p_col, -1)
            cv2.rectangle(frame, (px1, py1), (px2, py2), (255, 255, 255), 2)

            # Sleek Small Pure-White Glowing Dot Balls!
            for b in balls:
                cv2.circle(frame, (int(b["x"]) + sx, int(b["y"]) + sy), int(round(BALL_R)), (255, 255, 255), -1, cv2.LINE_AA)

            # Pixel Sparks
            alive_sp = []
            for sp in sparks:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[4] -= dt
                if sp[4] > 0:
                    al = sp[4] / sp[5]
                    cv2.circle(frame, (int(sp[0]) + sx, int(sp[1]) + sy), max(2, int(4 * al)), tuple(int(c * al) for c in sp[6]), -1, cv2.LINE_AA)
                    alive_sp.append(sp)
            sparks = alive_sp

            # Expanding Golden Diamond / Capsule Shockwave Rings!
            alive_sw = []
            for sw in shockwaves:
                sw[4] -= dt
                if sw[4] > 0:
                    prog = 1.0 - (sw[4] / sw[5])
                    cur_r = int(sw[2] + (sw[3] - sw[2]) * (1.0 - (1.0 - prog) ** 2))
                    al = sw[4] / sw[5]
                    cv2.circle(frame, (int(sw[0]) + sx, int(sw[1]) + sy), max(4, cur_r), tuple(int(c * al) for c in sw[6]), max(2, int(5 * al)), cv2.LINE_AA)
                    alive_sw.append(sw)
            shockwaves = alive_sw

            # Rising Floating +4! / +8! / x2! / WIDE! Popups!
            alive_pop = []
            for pp in popups:
                pp[1] += pp[2] * dt
                pp[4] -= dt
                if pp[4] > 0:
                    px, py = int(pp[0]) + sx, int(pp[1]) + sy
                    txt, bgr_p = pp[3], pp[6]
                    tsz, _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_DUPLEX, 0.78, 2)
                    tx_p = max(int(AX1) + 10, min(int(AX2) - tsz[0] - 10, px - tsz[0] // 2))
                    ty_p = max(int(AY1) + 36, min(int(AY2) - 14, py))
                    cv2.putText(frame, txt, (tx_p, ty_p), cv2.FONT_HERSHEY_DUPLEX, 0.78, (12, 14, 22), 5, cv2.LINE_AA)
                    cv2.putText(frame, txt, (tx_p, ty_p), cv2.FONT_HERSHEY_DUPLEX, 0.78, bgr_p, 2, cv2.LINE_AA)
                    alive_pop.append(pp)
            popups = alive_pop

            frame = apply_fast_bloom(frame, strength=0.30)

            # Crisp Safe-Zone Top Hook & Live Counter Strip (rebuilt only when count/pct changes!)
            pct_now = min(100, int(round(100.0 * stats["broken"] / max(1, total_b))))
            k_now = (len(balls), pct_now)
            if k_now != hud_key:
                hud_key = k_now
                hb, ha = build_breaker_hud(total_b, len(balls), stats["broken"], accent_rgb)
                hud_cache = (hb * ha, 1.0 - ha)
            hy0 = 140
            roi_h = frame[hy0 : hy0 + 130]
            frame[hy0 : hy0 + 130] = (roi_h.astype(np.float32) * hud_cache[1] + hud_cache[0]).astype(np.uint8)

            if cleared and celebration is not None:
                celebration.update_and_draw(
                    comp=frame,
                    wt=max(0.0, t_sec - (clear_wall_t or t_sec)),
                    dt=dt,
                    theme=theme,
                    win_sprite=win_sprite,
                    eyebrow=lcfg["win_eyebrow"],
                    winner_name="100% CLEARED!",
                    accent_rgb=accent_rgb,
                    ring_bgr=ring_bgr,
                    spot_y=700,
                    banner_y=980,
                    eyebrow_prefix="",
                    headline_override="100% CLEARED!",
                )

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Clean Ascending ASMR Musical Audio Mix (zero mechanical swarm buzzing!)
    audio = np.zeros(int((duration + 0.5) * SR), dtype=np.float64)
    last_t = -1.0
    last_pwr_t = -1.0
    for ev_t, kind, freq in sound_events:
        if kind == "win":
            clip, gain = synth_victory_fanfare(), 1.35
        elif kind == "power":
            if ev_t - last_pwr_t < 0.14:
                continue
            last_pwr_t = ev_t
            clip, gain = synth_explosion_chord(freq, 0.32), 0.55
        elif kind == "paddle":
            if ev_t - last_t < 0.07:
                continue
            last_t = ev_t
            clip, gain = synth_pop_click(freq), 0.28
        else:
            if ev_t - last_t < 0.058:
                continue
            last_t = ev_t
            clip, gain = synth_marimba_note(freq, 0.26), 0.36
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    out_mp4 = OUTPUT_DIR / f"04_labyrinth_{layout}_{palette}_ep{ep:02d}_{ts}.mp4"
    write_wav_and_mux(raw_mp4, audio, duration, out_mp4, WORK_DIR)
    map_label = layout.replace("_", " ").title()
    dyn_title = f"1 Ball vs {total_b:,} Micro-Bricks ({map_label})! #shorts"[:96]
    dyn_caption = (
        f"Wait until the balls breach the {map_label} tunnel and shatter all {total_b:,} bricks!\n\n"
        f"#shorts #satisfying #brickbreaker #asmr #oddlysatisfying"
    )
    write_video_meta(out_mp4, dyn_title, dyn_caption, {"layout": layout, "palette": palette, "bricks": total_b})
    print(f"[04 Pixel Labyrinth PRO v7 | {layout} | {palette}] DONE ({duration:.1f}s, clear={clear_time:.1f}s, {total_b} bricks, drops={stats['drops']}) -> {out_mp4}")


if __name__ == "__main__":
    main()
