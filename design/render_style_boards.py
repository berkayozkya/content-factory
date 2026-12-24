"""
Generates 4 genuinely distinct PRO design directions for EACH of the 3 channels (12 full 1080x1920 PNGs)
plus 3 labeled 4-up side-by-side comparison sheets for effortless visual selection!
"""
import colorsys
import math
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from pro_ui import (
    PALETTE,
    draw_centered_text,
    draw_eyebrow_pill,
    draw_glass_card,
    draw_gradient_bar,
    font,
    make_studio_canvas,
    paste_circular_flag,
)

OUT_DIR = Path(__file__).resolve().parent / "style_boards"
OUT_DIR.mkdir(parents=True, exist_ok=True)
W, H = 1080, 1920


def make_paper_canvas(base_rgb=(245, 242, 235), grain=1.8, seed=11) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.full((H, W, 3), base_rgb, dtype=np.float32)
    arr += rng.normal(0.0, grain, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def draw_soft_card_light(canvas: Image.Image, box, radius=28, fill=(255, 255, 255), border=(220, 214, 204), shadow_a=28):
    x1, y1, x2, y2 = box
    pad = 40
    sh = Image.new("RGBA", ((x2 - x1) + pad * 2, (y2 - y1) + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 12, pad + (x2 - x1), pad + (y2 - y1) + 12], radius=radius, fill=(20, 18, 15, shadow_a))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(sh, dest=(x1 - pad, y1 - pad))
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=radius, fill=(*fill, 255), outline=(*border, 255), width=2)
    canvas.alpha_composite(ov)


def draw_rings_art(canvas: Image.Image, cx: int, cy: int, colors: List[Tuple[int, int, int]], ball_col, dark_mode: bool = True, width: int = 11):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(layer)
    for i, col in enumerate(colors):
        r = 148 + i * 50
        sa = 35 + i * 56
        rd.arc([cx - r, cy - r, cx + r, cy + r], start=sa, end=sa + 306, fill=(*col, 245), width=width)
    bx, by = cx + 66, cy - 62
    for ti in range(14):
        tx, ty = bx - ti * 13, by + ti * 11
        frac = 1.0 - ti / 14.0
        tr = int(20 * frac)
        rd.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(*ball_col, int(135 * frac)))
    rim = (255, 255, 255, 255) if dark_mode else (18, 20, 26, 255)
    rd.ellipse([bx - 22, by - 22, bx + 22, by + 22], fill=(*ball_col, 255), outline=rim, width=5)

    if dark_mode:
        canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(24)))
    else:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for i in range(len(colors)):
            r = 148 + i * 50
            sa = 35 + i * 56
            sd.arc([cx - r, cy - r + 10, cx + r, cy + r + 10], start=sa, end=sa + 306, fill=(20, 24, 34, 34), width=width)
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    canvas.alpha_composite(layer)


# ===========================================================================
# CHANNEL 1: PHYSICS — 4 PRO ART DIRECTIONS
# ===========================================================================

def physics_A_obsidian_glass() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(56, 217, 255), orb2_rgb=(255, 92, 118), seed=11)
    y = draw_eyebrow_pill(c, W // 2, 108, "PHYSICS SIM", PALETTE["cyan"])
    d = ImageDraw.Draw(c)
    draw_centered_text(d, W // 2, y + 26, "Can It Escape", font("display", 74), PALETTE["text_primary"])
    draw_centered_text(d, W // 2, y + 106, "All 8 Rotating Rings?", font("display", 66), PALETTE["cyan"])

    cols = [(56, 217, 255), (72, 145, 255), (145, 100, 255), (218, 78, 255), (255, 72, 175), (255, 86, 110)]
    draw_rings_art(c, W // 2, 985, cols, PALETTE["cyan"], dark_mode=True)

    draw_glass_card(c, (76, 1485, W - 76, 1695), radius=30, accent_rgb=PALETTE["cyan"])
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for xc, lbl, val, vcol in [(240, "RINGS LEFT", "06 / 08", PALETTE["cyan"]), (540, "BOUNCES", "34", PALETTE["text_primary"]), (840, "SPEED", "1.42x", PALETTE["amber"])]:
        draw_centered_text(od, xc, 1522, lbl, font("mono", 22), (*PALETTE["text_muted"], 235))
        draw_centered_text(od, xc, 1568, val, font("mono", 52), (*vcol, 255))
    od.line([(390, 1525), (390, 1655)], fill=(255, 255, 255, 34), width=2)
    od.line([(690, 1525), (690, 1655)], fill=(255, 255, 255, 34), width=2)
    draw_centered_text(od, W // 2, 1750, "Each collision plays the next piano note", font("ui_semi", 28), (*PALETTE["text_muted"], 230))
    c.alpha_composite(ov)
    p = OUT_DIR / "phy_A_obsidian_glass.png"
    c.convert("RGB").save(p)
    return p


def physics_B_swiss_light() -> Path:
    c = make_paper_canvas((244, 241, 235), grain=2.0, seed=12)
    ink = (18, 20, 28)
    muted = (110, 114, 126)
    cobalt = (28, 88, 232)
    vermilion = (232, 62, 46)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Architectural Swiss hairline grid header
    d.line([(72, 118), (W - 72, 118)], fill=(*ink, 210), width=3)
    d.text((72, 136), "LAB // EXP-08", font=font("mono", 24), fill=(*vermilion, 255))
    r_txt = "60 FPS SIMULATION"
    rbb = d.textbbox((0, 0), r_txt, font=font("mono", 24))
    d.text((W - 72 - (rbb[2] - rbb[0]), 136), r_txt, font=font("mono", 24), fill=(*muted, 255))
    d.line([(72, 180), (W - 72, 180)], fill=(*ink, 45), width=2)

    d.text((72, 216), "Can It Escape", font=font("display", 78), fill=(*ink, 255))
    d.text((72, 304), "8 Rotating Rings?", font=font("display", 78), fill=(*cobalt, 255))
    c.alpha_composite(ov)

    cols = [cobalt, (14, 148, 136), (234, 142, 18), vermilion, (124, 58, 237), ink]
    draw_rings_art(c, W // 2, 1005, cols, vermilion, dark_mode=False, width=12)

    # Clean white architectural bottom sheet
    draw_soft_card_light(c, (72, 1490, W - 72, 1695), radius=24, fill=(255, 255, 255), border=(212, 206, 196))
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    for xc, lbl, val, vcol in [(240, "RINGS LEFT", "06 / 08", cobalt), (540, "BOUNCES", "34", ink), (840, "VELOCITY", "1.42x", vermilion)]:
        draw_centered_text(d2, xc, 1525, lbl, font("mono", 21), (*muted, 255))
        draw_centered_text(d2, xc, 1572, val, font("mono", 52), (*vcol, 255))
    d2.line([(390, 1525), (390, 1660)], fill=(*ink, 30), width=2)
    d2.line([(690, 1525), (690, 1660)], fill=(*ink, 30), width=2)
    draw_centered_text(d2, W // 2, 1752, "Turn sound ON — harmonic piano physics", font("ui_semi", 28), (*muted, 255))
    c.alpha_composite(ov2)
    p = OUT_DIR / "phy_B_swiss_light.png"
    c.convert("RGB").save(p)
    return p


def physics_C_cyber_hud() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(36, 255, 145), orb2_rgb=(0, 200, 255), dot_grid=False, seed=13)
    lime = (74, 255, 142)
    cyan = (0, 224, 255)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Subtle horizontal scanlines + tactical HUD frame corners
    for sy in range(0, H, 8):
        d.line([(0, sy), (W, sy)], fill=(0, 0, 0, 38), width=2)
    m, L = 46, 54
    for (x, y, sx, sy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        d.line([(x, y), (x + sx * L, y)], fill=(*lime, 220), width=4)
        d.line([(x, y), (x, y + sy * L)], fill=(*lime, 220), width=4)

    draw_centered_text(d, W // 2, 106, "[ LEVEL 08  //  HARDCORE PHYSICS ]", font("mono", 24), (*lime, 235))
    draw_centered_text(d, W // 2, 162, "ESCAPE ALL 8 RINGS", font("condensed", 118), (255, 255, 255, 255))
    draw_centered_text(d, W // 2, 286, "SPEED INCREASES EVERY SINGLE BOUNCE", font("mono", 24), (*cyan, 235))
    c.alpha_composite(ov)

    cols = [lime, (0, 235, 185), cyan, (70, 170, 255), (170, 255, 65), lime]
    draw_rings_art(c, W // 2, 990, cols, lime, dark_mode=True, width=10)

    # Tactical sharp-cornered telemetry bar
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    d2.rectangle([76, 1500, W - 76, 1670], fill=(8, 18, 16, 215), outline=(*lime, 190), width=2)
    d2.rectangle([76, 1500, 90, 1670], fill=(*lime, 255))
    for xc, lbl, val, vcol in [(260, "REMAINING", "06/08", lime), (555, "COMBO", "x34", (255, 255, 255)), (845, "TEMPO", "148 BPM", cyan)]:
        draw_centered_text(d2, xc, 1528, lbl, font("mono", 20), (145, 195, 175, 230))
        draw_centered_text(d2, xc, 1572, val, font("condensed", 68), (*vcol, 255))
    draw_centered_text(d2, W // 2, 1742, "WAIT FOR RING #8 SHATTER >>", font("mono", 26), (*lime, 225))
    c.alpha_composite(ov2)
    p = OUT_DIR / "phy_C_cyber_hud.png"
    c.convert("RGB").save(p)
    return p


def physics_D_luxury_noir() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(245, 199, 107), orb2_rgb=(140, 110, 65), dot_grid=False, seed=14)
    gold = (245, 199, 107)
    champ = (232, 224, 210)
    muted = (158, 150, 138)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_centered_text(d, W // 2, 128, "E P I S O D E   X I I", font("mono", 22), (*gold, 220))
    d.line([(360, 176), (W - 360, 176)], fill=(*gold, 110), width=2)
    draw_centered_text(d, W // 2, 206, "Eight Rings of", font("serif", 74), (*champ, 255))
    draw_centered_text(d, W // 2, 294, "Harmonic Motion", font("serif", 74), (*gold, 255))
    c.alpha_composite(ov)

    cols = [(245, 199, 107), (225, 180, 105), (200, 165, 115), (185, 175, 165), (220, 205, 175), (245, 199, 107)]
    draw_rings_art(c, W // 2, 1015, cols, gold, dark_mode=True, width=8)

    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    d2.line([(130, 1535), (W - 130, 1535)], fill=(*gold, 75), width=2)
    for xc, lbl, val in [(270, "RINGS", "06 / 08"), (540, "NOTES", "34"), (810, "KEY", "A MINOR")]:
        draw_centered_text(d2, xc, 1564, lbl, font("mono", 20), (*muted, 230))
        draw_centered_text(d2, xc, 1606, val, font("serif", 46), (*champ, 255))
    d2.line([(130, 1690), (W - 130, 1690)], fill=(*gold, 75), width=2)
    draw_centered_text(d2, W // 2, 1746, "Listen closely as the melody unfolds", font("ui", 28), (*muted, 230))
    c.alpha_composite(ov2)
    p = OUT_DIR / "phy_D_luxury_noir.png"
    c.convert("RGB").save(p)
    return p


# ===========================================================================
# CHANNEL 2: BAR CHART RACE — 4 PRO ART DIRECTIONS
# ===========================================================================

RACE_ROWS = [
    ("us", "USA",    29.2, (56, 152, 255)),
    ("es", "SPAIN",  18.8, (255, 92, 118)),
    ("jp", "JAPAN",  12.4, (255, 196, 54)),
    ("in", "INDIA",  9.8,  (255, 148, 56)),
    ("gb", "UK",     7.6,  (168, 125, 255)),
    ("br", "BRAZIL", 6.1,  (46, 229, 157)),
    ("tr", "TURKEY", 4.8,  (245, 72, 92)),
    ("kr", "KOREA",  4.2,  (56, 217, 255)),
]


def race_A_bloomberg_dark() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(46, 229, 157), orb2_rgb=(56, 217, 255), seed=21)
    y = draw_eyebrow_pill(c, W // 2, 102, "WORLD BANK DATA", PALETTE["emerald"])
    d = ImageDraw.Draw(c)
    draw_centered_text(d, W // 2, y + 24, "Largest Economies", font("display", 72), PALETTE["text_primary"])
    draw_centered_text(d, W // 2, y + 104, "Nominal GDP in Trillions (USD)", font("ui_semi", 32), PALETTE["text_muted"])

    draw_glass_card(c, (56, 365, W - 56, 1465), radius=34, fill_rgb=(13, 18, 30), fill_alpha=205)
    left_x, max_w = 248, 575
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for frac, tlbl in [(0.0, "$0T"), (0.33, "$10T"), (0.66, "$20T"), (1.0, "$30T")]:
        gx = int(left_x + max_w * frac)
        od.line([(gx, 435), (gx, 1415)], fill=(255, 255, 255, 24), width=2)
        draw_centered_text(od, gx, 392, tlbl, font("mono", 22), (*PALETTE["text_muted"], 220))
    od.text((575, 1210), "2024", font=font("mono", 172), fill=(255, 255, 255, 26))
    c.alpha_composite(ov)

    for idx, (code, name, val, col) in enumerate(RACE_ROWS):
        y1 = 468 + idx * 116
        bw = max(84, int(max_w * (val / 30.0)))
        d = ImageDraw.Draw(c)
        bb = d.textbbox((0, 0), name, font=font("ui_bold", 28))
        d.text((left_x - 24 - (bb[2] - bb[0]), y1 + 26), name, font=font("ui_bold", 28), fill=PALETTE["text_primary"])
        draw_gradient_bar(c, (left_x, y1, left_x + bw, y1 + 88), col, radius=18, glow=(idx == 0))
        paste_circular_flag(c, code, left_x + bw - 38, y1 + 44, diameter=60)
        d = ImageDraw.Draw(c)
        d.text((left_x + bw + 18, y1 + 26), f"${val:.1f}T", font=font("mono", 30), fill=PALETTE["text_primary"] if idx == 0 else (*col, 255))

    draw_glass_card(c, (56, 1515, W - 56, 1710), radius=30, accent_rgb=PALETTE["emerald"])
    d = ImageDraw.Draw(c)
    d.text((104, 1548), "CURRENT #1 LEADER", font=font("mono", 22), fill=PALETTE["emerald"])
    d.text((104, 1588), "UNITED STATES", font=font("display", 54), fill=PALETTE["text_primary"])
    d.text((690, 1568), "$29.2T", font=font("mono", 74), fill=PALETTE["amber"])
    draw_centered_text(d, W // 2, 1760, "Who will be #1 by 2035? Comment below", font("ui_semi", 28), PALETTE["text_muted"])
    p = OUT_DIR / "race_A_bloomberg_dark.png"
    c.convert("RGB").save(p)
    return p


def race_B_vox_editorial() -> Path:
    c = make_paper_canvas((247, 243, 235), grain=1.8, seed=22)
    ink = (20, 22, 28)
    muted = (108, 104, 98)
    crimson = (212, 46, 46)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Economist / Vox masthead bar
    d.rectangle([64, 96, 146, 114], fill=(*crimson, 255))
    d.line([(64, 128), (W - 64, 128)], fill=(*ink, 235), width=4)
    d.text((64, 142), "DATA JOURNAL  //  WORLD BANK ARCHIVE", font=font("mono", 22), fill=(*crimson, 255))
    d.text((64, 186), "Largest Economies", font=font("serif", 76), fill=(*ink, 255))
    d.text((64, 280), "Nominal GDP ranked in Trillions (USD), 1960–2024", font=font("ui_semi", 29), fill=(*muted, 255))
    d.line([(64, 340), (W - 64, 340)], fill=(*ink, 45), width=2)

    left_x, max_w = 248, 595
    for frac, tlbl in [(0.0, "$0T"), (0.33, "$10T"), (0.66, "$20T"), (1.0, "$30T")]:
        gx = int(left_x + max_w * frac)
        d.line([(gx, 415), (gx, 1405)], fill=(*ink, 28), width=2)
        draw_centered_text(d, gx, 372, tlbl, font("mono", 22), (*muted, 255))
    # Huge warm-ink watermark year
    d.text((575, 1190), "2024", font=font("serif", 184), fill=(*ink, 32))
    c.alpha_composite(ov)

    vox_cols = [(28, 86, 178), (212, 54, 48), (218, 152, 22), (222, 108, 34), (104, 62, 182), (22, 148, 96), (192, 42, 62), (24, 134, 174)]
    for idx, ((code, name, val, _), col) in enumerate(zip(RACE_ROWS, vox_cols)):
        y1 = 445 + idx * 118
        bw = max(86, int(max_w * (val / 30.0)))
        ov_r = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov_r)
        bb = dr.textbbox((0, 0), name, font=font("ui_bold", 28))
        dr.text((left_x - 24 - (bb[2] - bb[0]), y1 + 26), name, font=font("ui_bold", 28), fill=(*ink, 255))
        dr.rounded_rectangle([left_x, y1, left_x + bw, y1 + 86], radius=12, fill=(*col, 255))
        dr.text((left_x + bw + 18, y1 + 25), f"${val:.1f}T", font=font("mono", 30), fill=(*ink, 255))
        c.alpha_composite(ov_r)
        paste_circular_flag(c, code, left_x + bw - 38, y1 + 43, diameter=58)

    draw_soft_card_light(c, (64, 1485, W - 64, 1690), radius=18, fill=(255, 255, 255), border=(210, 204, 194))
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    d2.rectangle([64, 1485, 80, 1690], fill=(*crimson, 255))
    d2.text((112, 1518), "RANK #1 ECONOMY", font=font("mono", 22), fill=(*crimson, 255))
    d2.text((112, 1560), "United States", font=font("serif", 58), fill=(*ink, 255))
    d2.text((700, 1554), "$29.2T", font=font("mono", 72), fill=(*ink, 255))
    draw_centered_text(d2, W // 2, 1752, "Source: World Bank Open Data  •  Follow for daily charts", font("ui_semi", 26), (*muted, 255))
    c.alpha_composite(ov2)
    p = OUT_DIR / "race_B_vox_editorial.png"
    c.convert("RGB").save(p)
    return p


def race_C_oled_minimal() -> Path:
    c = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Pure OLED — zero containers, giant floating year top-right, razor Swiss typography
    d.text((76, 128), "GDP", font=font("display", 92), fill=(255, 255, 255, 255))
    d.text((76, 224), "TRILLIONS USD", font=font("mono", 26), fill=(130, 136, 152, 255))
    yr_s = "2024"
    ybb = d.textbbox((0, 0), yr_s, font=font("mono", 112))
    d.text((W - 76 - (ybb[2] - ybb[0]), 120), yr_s, font=font("mono", 112), fill=(255, 214, 10, 255))
    d.line([(76, 290), (W - 76, 290)], fill=(255, 255, 255, 36), width=2)
    c.alpha_composite(ov)

    left_x, max_w = 248, 600
    for idx, (code, name, val, col) in enumerate(RACE_ROWS):
        y1 = 365 + idx * 145
        bw = max(84, int(max_w * (val / 30.0)))
        ov_r = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov_r)
        dr.text((76, y1 + 14), f"0{idx+1}", font=font("mono", 24), fill=(95, 100, 115, 255))
        dr.text((126, y1 + 10), name, font=font("ui_bold", 30), fill=(242, 245, 252, 255))
        # Ultra-sleek thin glowing track + pill bar
        dr.rounded_rectangle([left_x, y1 + 6, left_x + max_w, y1 + 62], radius=28, fill=(255, 255, 255, 14))
        c.alpha_composite(ov_r)

        draw_gradient_bar(c, (left_x, y1 + 6, left_x + bw, y1 + 62), col, radius=28, glow=(idx < 3))
        paste_circular_flag(c, code, left_x + bw - 28, y1 + 34, diameter=48)
        ov_v = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov_v).text((left_x + bw + 20, y1 + 14), f"${val:.1f}T", font=font("mono", 30), fill=(255, 255, 255, 255))
        c.alpha_composite(ov_v)

    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    d2.line([(76, 1590), (W - 76, 1590)], fill=(255, 255, 255, 36), width=2)
    d2.text((76, 1630), "LEADER", font=font("mono", 22), fill=(130, 136, 152, 255))
    d2.text((76, 1666), "UNITED STATES  •  $29.2T", font=font("display", 46), fill=(255, 255, 255, 255))
    c.alpha_composite(ov2)
    p = OUT_DIR / "race_C_oled_minimal.png"
    c.convert("RGB").save(p)
    return p


def race_D_terminal_blueprint() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(0, 180, 255), orb2_rgb=(255, 168, 36), dot_grid=False, seed=24)
    cyan = (56, 217, 255)
    amber = (255, 196, 54)
    green = (46, 229, 157)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Blueprint precision grid
    for gx in range(0, W, 60):
        d.line([(gx, 0), (gx, H)], fill=(56, 217, 255, 14), width=1)
    for gy in range(0, H, 60):
        d.line([(0, gy), (W, gy)], fill=(56, 217, 255, 14), width=1)

    # Top terminal header bar
    d.rectangle([54, 92, W - 54, 154], fill=(10, 28, 52, 225), outline=(*cyan, 160), width=2)
    d.text((80, 108), "TERMINAL // LIVE GDP FEED", font=font("mono", 24), fill=(*cyan, 255))
    d.text((W - 210, 108), "YR: 2024", font=font("mono", 24), fill=(*amber, 255))

    d.text((54, 194), "GLOBAL GDP RACE", font=font("condensed", 112), fill=(255, 255, 255, 255))
    d.text((54, 314), "NOMINAL OUTPUT IN TRILLIONS USD  |  TOP 8 NATIONS", font=font("mono", 23), fill=(*amber, 235))
    c.alpha_composite(ov)

    deltas = ["+3.1%", "+1.8%", "+0.9%", "+6.8%", "+1.4%", "+2.9%", "+4.2%", "+2.2%"]
    left_x, max_w = 246, 540
    for idx, ((code, name, val, col), dlt) in enumerate(zip(RACE_ROWS, deltas)):
        y1 = 415 + idx * 124
        bw = max(84, int(max_w * (val / 30.0)))
        ov_r = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov_r)
        dr.rectangle([54, y1, W - 54, y1 + 98], fill=(9, 22, 42, 185), outline=(56, 217, 255, 48), width=1)
        dr.text((76, y1 + 32), name, font=font("mono", 26), fill=(240, 248, 255, 255))
        dr.rectangle([left_x, y1 + 18, left_x + bw, y1 + 80], fill=(*col, 230), outline=(255, 255, 255, 110), width=2)
        dr.text((left_x + bw + 16, y1 + 20), f"${val:.1f}T", font=font("mono", 28), fill=(255, 255, 255, 255))
        dr.text((left_x + bw + 16, y1 + 54), dlt, font=font("mono", 20), fill=(*green, 240))
        c.alpha_composite(ov_r)
        paste_circular_flag(c, code, left_x + bw - 32, y1 + 49, diameter=48)

    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    d2.rectangle([54, 1460, W - 54, 1685], fill=(8, 24, 46, 225), outline=(*amber, 190), width=2)
    d2.text((88, 1492), "INDEX LEADER  //  DOMINANCE 31.4%", font=font("mono", 22), fill=(*amber, 245))
    d2.text((88, 1536), "UNITED STATES", font=font("condensed", 96), fill=(255, 255, 255, 255))
    d2.text((710, 1546), "$29.2T", font=font("mono", 72), fill=(*cyan, 255))
    draw_centered_text(d2, W // 2, 1748, "SOURCE: WORLD BANK API  •  COMMENT YOUR 2035 PICK", font("mono", 22), (*cyan, 215))
    c.alpha_composite(ov2)
    p = OUT_DIR / "race_D_terminal_blueprint.png"
    c.convert("RGB").save(p)
    return p


# ===========================================================================
# CHANNEL 3: ENGLISH FLASHCARDS — 4 PRO ART DIRECTIONS
# ===========================================================================

def english_A_keynote_dark() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(168, 125, 255), orb2_rgb=(46, 229, 157), seed=31)
    ov_top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    otd = ImageDraw.Draw(ov_top)
    seg_w = (W - 140 - 20) / 3
    for i in range(3):
        x1 = int(70 + i * (seg_w + 10))
        otd.rounded_rectangle([x1, 76, int(x1 + seg_w), 84], radius=4, fill=(*PALETTE["cyan"], 235) if i == 0 else (255, 255, 255, 42))
    c.alpha_composite(ov_top)

    draw_eyebrow_pill(c, W // 2, 118, "GÜNLÜK İNGİLİZCE  •  01/03", PALETTE["violet"])
    draw_glass_card(c, (72, 235, W - 72, 735), radius=38, fill_rgb=(18, 22, 42), accent_rgb=PALETTE["violet"])
    ov1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(ov1)
    draw_centered_text(d1, W // 2, 282, "DİNLE VE TAHMİN ET", font("mono", 24), (*PALETTE["amber"], 255))
    draw_centered_text(d1, W // 2, 352, "Piece of cake", font("display", 94), (*PALETTE["text_primary"], 255))
    ptxt = "/ pis of keyk /"
    pbb = d1.textbbox((0, 0), ptxt, font=font("mono", 28))
    pw = (pbb[2] - pbb[0]) + 56
    d1.rounded_rectangle([W // 2 - pw // 2, 488, W // 2 + pw // 2, 546], radius=29, fill=(255, 255, 255, 20), outline=(255, 255, 255, 48), width=2)
    draw_centered_text(d1, W // 2, 498, ptxt, font("mono", 28), (205, 218, 245, 240))
    sx = (W - (28 * 8 + 27 * 10)) // 2
    for i in range(28):
        cd = abs(i - 13.5) / 14.0
        amp = (1.0 - 0.6 * cd) * (0.35 + 0.65 * abs(math.sin(i * 0.72)))
        bh = int(10 + amp * 58)
        d1.rounded_rectangle([sx + i * 18, 640 - bh // 2, sx + i * 18 + 8, 640 + bh // 2], radius=4, fill=(*PALETTE["violet"], int(115 + 135 * amp)))
    c.alpha_composite(ov1)

    draw_glass_card(c, (72, 795, W - 72, 1175), radius=38, fill_rgb=(12, 38, 36), fill_alpha=225, accent_rgb=PALETTE["emerald"])
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    mtxt = "BİR DİLİM KEK DEĞİL!"
    mbb = d2.textbbox((0, 0), mtxt, font=font("ui_bold", 25))
    mw = (mbb[2] - mbb[0]) + 52
    d2.rounded_rectangle([W // 2 - mw // 2, 845, W // 2 + mw // 2, 898], radius=26, fill=(255, 92, 118, 38), outline=(255, 92, 118, 130), width=2)
    draw_centered_text(d2, W // 2, 855, mtxt, font("ui_bold", 25), (*PALETTE["coral"], 255))
    draw_centered_text(d2, W // 2, 948, "Çocuk oyuncağı", font("display", 68), (*PALETTE["emerald"], 255))
    draw_centered_text(d2, W // 2, 1045, "Çok kolay, zahmetsiz iş", font("ui_semi", 34), (*PALETTE["text_primary"], 245))
    c.alpha_composite(ov2)

    draw_glass_card(c, (72, 1235, W - 72, 1595), radius=36, fill_rgb=(16, 20, 36), fill_alpha=215)
    ov3 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(ov3)
    draw_centered_text(d3, W // 2, 1280, "GERÇEK KULLANIM", font("mono", 23), (*PALETTE["cyan"], 255))
    draw_centered_text(d3, W // 2, 1345, '"The driving test was a', font("ui_bold", 40), (*PALETTE["text_primary"], 255))
    draw_centered_text(d3, W // 2, 1405, 'piece of cake!"', font("display", 46), (*PALETTE["amber"], 255))
    d3.line([(240, 1485), (W - 240, 1485)], fill=(255, 255, 255, 30), width=2)
    draw_centered_text(d3, W // 2, 1510, "Ehliyet sınavı çocuk oyuncağıydı!", font("ui", 32), (*PALETTE["text_muted"], 240))
    c.alpha_composite(ov3)
    draw_eyebrow_pill(c, W // 2, 1690, "UNUTMAMAK İÇİN KAYDET", PALETTE["amber"], dot=False)
    p = OUT_DIR / "eng_A_keynote_dark.png"
    c.convert("RGB").save(p)
    return p


def english_B_warm_magazine() -> Path:
    c = make_paper_canvas((248, 245, 238), grain=1.9, seed=32)
    ink = (28, 25, 23)
    muted = (120, 113, 106)
    terra = (196, 82, 54)
    sage = (34, 122, 92)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.text((76, 98), "GÜNLÜK İNGİLİZCE", font=font("mono", 24), fill=(*terra, 255))
    d.text((W - 180, 98), "01 / 03", font=font("mono", 24), fill=(*muted, 255))
    d.line([(76, 144), (W - 76, 144)], fill=(*ink, 35), width=2)
    c.alpha_composite(ov)

    # Editorial warm card 1
    draw_soft_card_light(c, (72, 210, W - 72, 710), radius=34, fill=(255, 254, 250), border=(226, 219, 208))
    ov1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(ov1)
    draw_centered_text(d1, W // 2, 266, "GÜNÜN DEYİMİ", font("mono", 23), (*terra, 255))
    draw_centered_text(d1, W // 2, 340, "Piece of cake", font("serif", 104), (*ink, 255))
    d1.rounded_rectangle([W // 2 - 170, 495, W // 2 + 170, 555], radius=30, fill=(242, 237, 228, 255))
    draw_centered_text(d1, W // 2, 506, "/ pis of keyk /", font("mono", 28), (*muted, 255))
    sx = (W - (24 * 8 + 23 * 10)) // 2
    for i in range(24):
        cd = abs(i - 11.5) / 12.0
        amp = (1.0 - 0.55 * cd) * (0.3 + 0.7 * abs(math.sin(i * 0.75)))
        bh = int(10 + amp * 48)
        d1.rounded_rectangle([sx + i * 18, 632 - bh // 2, sx + i * 18 + 8, 632 + bh // 2], radius=4, fill=(*terra, int(110 + 140 * amp)))
    c.alpha_composite(ov1)

    # Sage meaning card
    draw_soft_card_light(c, (72, 765, W - 72, 1145), radius=34, fill=(234, 245, 240), border=(184, 218, 204))
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    draw_centered_text(d2, W // 2, 822, "BİR DİLİM KEK DEĞİL!", font("ui_bold", 26), (*terra, 255))
    draw_centered_text(d2, W // 2, 905, "Çocuk oyuncağı", font("serif", 78), (*sage, 255))
    draw_centered_text(d2, W // 2, 1020, "Çok kolay, zahmetsiz iş", font("ui_semi", 34), (*ink, 230))
    c.alpha_composite(ov2)

    # Warm example card
    draw_soft_card_light(c, (72, 1200, W - 72, 1580), radius=34, fill=(255, 254, 250), border=(226, 219, 208))
    ov3 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(ov3)
    draw_centered_text(d3, W // 2, 1252, "ÖRNEK CÜMLE", font("mono", 22), (*muted, 255))
    draw_centered_text(d3, W // 2, 1320, '"The driving test was a', font("ui_bold", 40), (*ink, 255))
    draw_centered_text(d3, W // 2, 1384, 'piece of cake!"', font("serif", 52), (*terra, 255))
    d3.line([(240, 1468), (W - 240, 1468)], fill=(*ink, 28), width=2)
    draw_centered_text(d3, W // 2, 1495, "Ehliyet sınavı çocuk oyuncağıydı!", font("ui", 32), (*muted, 255))
    draw_centered_text(d3, W // 2, 1690, "KAYDET  •  HER GÜN 1 YENİ KALIP", font("mono", 24), (*ink, 200))
    c.alpha_composite(ov3)
    p = OUT_DIR / "eng_B_warm_magazine.png"
    c.convert("RGB").save(p)
    return p


def english_C_bold_pop() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(128, 70, 255), orb2_rgb=(46, 229, 157), dot_grid=False, seed=33)
    # Rich royal purple base tint
    base = Image.new("RGBA", (W, H), (24, 14, 54, 175))
    c = Image.alpha_composite(c, base)
    mint = (52, 245, 168)
    yellow = (255, 214, 36)
    coral = (255, 96, 124)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Chunky playful Duolingo-style top bar
    d.rounded_rectangle([72, 86, W - 72, 114], radius=14, fill=(255, 255, 255, 34))
    d.rounded_rectangle([72, 86, 420, 114], radius=14, fill=(*mint, 255))

    # Tactile 3D-lipped White Hero Card!
    d.rounded_rectangle([72, 212, W - 72, 706], radius=40, fill=(195, 202, 224, 255))
    d.rounded_rectangle([72, 200, W - 72, 690], radius=40, fill=(255, 255, 255, 255))
    d.rounded_rectangle([W // 2 - 190, 242, W // 2 + 190, 302], radius=30, fill=(*yellow, 255))
    draw_centered_text(d, W // 2, 254, "DİNLE & TAHMİN ET", font("ui_bold", 26), (22, 14, 48, 255))
    draw_centered_text(d, W // 2, 355, "Piece of cake", font("display", 98), (22, 14, 48, 255))
    d.rounded_rectangle([W // 2 - 175, 505, W // 2 + 175, 568], radius=32, fill=(238, 234, 252, 255))
    draw_centered_text(d, W // 2, 517, "/ pis of keyk /", font("mono", 28), (94, 62, 200, 255))

    # Tactile 3D-lipped Mint Reveal Card!
    d.rounded_rectangle([72, 774, W - 72, 1170], radius=40, fill=(22, 165, 112, 255))
    d.rounded_rectangle([72, 760, W - 72, 1152], radius=40, fill=(*mint, 255))
    d.rounded_rectangle([W // 2 - 195, 804, W // 2 + 195, 862], radius=29, fill=(*coral, 255))
    draw_centered_text(d, W // 2, 816, "BİR DİLİM KEK DEĞİL!", font("ui_bold", 26), (255, 255, 255, 255))
    draw_centered_text(d, W // 2, 910, "Çocuk oyuncağı!", font("display", 74), (16, 28, 32, 255))
    draw_centered_text(d, W // 2, 1020, "Çok kolay, zahmetsiz iş", font("ui_bold", 34), (20, 56, 46, 255))

    # Tactile dark-purple example card
    d.rounded_rectangle([72, 1236, W - 72, 1598], radius=38, fill=(14, 8, 36, 255))
    d.rounded_rectangle([72, 1224, W - 72, 1584], radius=38, fill=(44, 28, 92, 255), outline=(145, 112, 255, 130), width=3)
    draw_centered_text(d, W // 2, 1268, "ÖRNEK CÜMLE", font("ui_bold", 26), (*yellow, 255))
    draw_centered_text(d, W // 2, 1332, '"The driving test was a', font("ui_bold", 40), (255, 255, 255, 255))
    draw_centered_text(d, W // 2, 1392, 'piece of cake!"', font("display", 48), (*yellow, 255))
    draw_centered_text(d, W // 2, 1490, "Ehliyet sınavı çocuk oyuncağıydı!", font("ui_semi", 32), (205, 198, 240, 245))

    # Big chunky yellow CTA button
    d.rounded_rectangle([180, 1676, W - 180, 1770], radius=45, fill=(195, 152, 10, 255))
    d.rounded_rectangle([180, 1666, W - 180, 1756], radius=45, fill=(*yellow, 255))
    draw_centered_text(d, W // 2, 1692, "KAYDET & TEKRAR ET", font("display", 34), (22, 14, 48, 255))
    c.alpha_composite(ov)
    p = OUT_DIR / "eng_C_bold_pop.png"
    c.convert("RGB").save(p)
    return p


def english_D_cinema_minimal() -> Path:
    c = make_studio_canvas(W, H, orb1_rgb=(255, 185, 72), orb2_rgb=(60, 75, 120), dot_grid=False, seed=34)
    gold = (255, 202, 88)
    cream = (248, 245, 238)
    muted = (150, 154, 168)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Ultra-clean movie poster typography — ZERO boxes, pure breathing room!
    draw_centered_text(d, W // 2, 170, "01  /  GÜNLÜK İNGİLİZCE", font("mono", 24), (*gold, 220))
    d.line([(460, 224), (W - 460, 224)], fill=(*gold, 130), width=2)

    draw_centered_text(d, W // 2, 470, "Piece of cake.", font("serif", 112), (*cream, 255))
    draw_centered_text(d, W // 2, 625, "/ pis of keyk /", font("mono", 30), (*muted, 230))

    # Delicate centered golden rule
    d.line([(200, 790), (W - 200, 790)], fill=(255, 255, 255, 36), width=2)
    d.line([(450, 790), (W - 450, 790)], fill=(*gold, 220), width=4)

    draw_centered_text(d, W // 2, 868, "BİR DİLİM KEK DEĞİL", font("mono", 24), (255, 108, 122, 230))
    draw_centered_text(d, W // 2, 938, "Çocuk oyuncağı.", font("display", 82), (*gold, 255))
    draw_centered_text(d, W // 2, 1054, "Çok kolay ve zahmetsiz işler için kullanılır.", font("ui", 34), (*cream, 215))

    # Subtle cinematic subtitle block at bottom
    d.line([(360, 1250), (W - 360, 1250)], fill=(255, 255, 255, 30), width=2)
    draw_centered_text(d, W // 2, 1315, '"The driving test was a piece of cake."', font("ui_semi", 36), (*cream, 245))
    draw_centered_text(d, W // 2, 1390, "Ehliyet sınavı çocuk oyuncağıydı.", font("ui", 32), (*muted, 235))

    draw_centered_text(d, W // 2, 1720, "K A Y D E T", font("mono", 24), (*gold, 200))
    c.alpha_composite(ov)
    p = OUT_DIR / "eng_D_cinema_minimal.png"
    c.convert("RGB").save(p)
    return p


# ===========================================================================
# 4-UP COMPARISON SHEET COMPOSITOR
# ===========================================================================

def make_comparison_sheet(title: str, items: List[Tuple[str, Path]], out_path: Path):
    tw, th = 540, 960
    pad = 44
    top_h = 130
    lbl_h = 68
    sheet_w = pad + 4 * tw + 3 * pad + pad
    sheet_h = top_h + th + lbl_h + pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 16, 22))
    d = ImageDraw.Draw(sheet)
    draw_centered_text(d, sheet_w // 2, 42, title, font("display", 52), (246, 248, 252))

    for i, (label, p) in enumerate(items):
        x = pad + i * (tw + pad)
        y = top_h
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + tw - 1, y + th - 1], outline=(70, 78, 98), width=3)
        draw_centered_text(d, x + tw // 2, y + th + 18, label, font("ui_bold", 30), (255, 214, 10))

    sheet.save(out_path, optimize=True)


if __name__ == "__main__":
    p_list = [
        ("A — Obsidian Glass", physics_A_obsidian_glass()),
        ("B — Swiss Light Lab", physics_B_swiss_light()),
        ("C — Cyber Arcade HUD", physics_C_cyber_hud()),
        ("D — Luxury Gold Noir", physics_D_luxury_noir()),
    ]
    make_comparison_sheet("KANAL 1: FİZİK & SİMÜLASYON — 4 PRO TARZ", p_list, OUT_DIR / "compare_01_physics.png")

    r_list = [
        ("A — Bloomberg Dark", race_A_bloomberg_dark()),
        ("B — Vox Editorial Light", race_B_vox_editorial()),
        ("C — Pure OLED Minimal", race_C_oled_minimal()),
        ("D — Terminal Blueprint", race_D_terminal_blueprint()),
    ]
    make_comparison_sheet("KANAL 2: VERİ YARIŞI — 4 PRO TARZ", r_list, OUT_DIR / "compare_02_barrace.png")

    e_list = [
        ("A — Apple Keynote Dark", english_A_keynote_dark()),
        ("B — Warm Magazine Light", english_B_warm_magazine()),
        ("C — Bold Pop (Duolingo)", english_C_bold_pop()),
        ("D — Cinema Minimal", english_D_cinema_minimal()),
    ]
    make_comparison_sheet("KANAL 3: GÜNLÜK İNGİLİZCE — 4 PRO TARZ", e_list, OUT_DIR / "compare_03_english.png")

    print("ALL 12 PRO STYLES + 3 COMPARISON BOARDS READY ->", OUT_DIR)
