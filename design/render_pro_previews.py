"""
Renders 3 static 1080x1920 PRO Design Mockups (Physics, Bar Chart Race, English Flashcards)
using our new Google Fonts + Frosted Glass + Real Flags + Studio Lighting system
so the user can inspect and approve the PRO visual language before full video rollout.
"""
import colorsys
import math
from pathlib import Path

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

OUT_DIR = Path(__file__).resolve().parent / "previews"
OUT_DIR.mkdir(parents=True, exist_ok=True)
W, H = 1080, 1920


def build_pro_physics_preview():
    """Channel 1: APEX PHYSICS (Obsidian Glass + Luminous Neon Rings + Telemetry HUD)"""
    canvas = make_studio_canvas(W, H, orb1_rgb=(56, 217, 255), orb2_rgb=(255, 92, 118), seed=101)

    # Top eyebrow + modern editorial headline
    y_after = draw_eyebrow_pill(canvas, W // 2, 108, "PHYSICS SIM", PALETTE["cyan"])
    d = ImageDraw.Draw(canvas)
    draw_centered_text(d, W // 2, y_after + 26, "Can It Escape", font("display", 74), PALETTE["text_primary"])
    draw_centered_text(d, W // 2, y_after + 106, "All 8 Rotating Rings?", font("display", 66), PALETTE["cyan"])

    # Radiant HDR-bloomed concentric rings in center
    cx, cy = W // 2, 985
    rings_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rings_layer)
    for i in range(6):
        r = 150 + i * 50
        hue = (0.52 + i * 0.085) % 1.0
        rf, gf, bf = colorsys.hsv_to_rgb(hue, 0.85, 1.0)
        col = (int(rf * 255), int(gf * 255), int(bf * 255))
        start_a = 35 + i * 55
        rd.arc([cx - r, cy - r, cx + r, cy + r], start=start_a, end=start_a + 306, fill=(*col, 245), width=11)

    # Glowing ball + comet arc inside
    bx, by = cx + 68, cy - 64
    for ti in range(14):
        tx = bx - ti * 13
        ty = by + ti * 11
        frac = 1.0 - ti / 14.0
        tr = int(20 * frac)
        rd.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(56, 217, 255, int(130 * frac)))
    rd.ellipse([bx - 22, by - 22, bx + 22, by + 22], fill=(255, 255, 255, 255), outline=(56, 217, 255, 255), width=5)

    # Real Gaussian Bloom glow behind rings
    bloom = rings_layer.filter(ImageFilter.GaussianBlur(24))
    canvas.alpha_composite(bloom)
    canvas.alpha_composite(rings_layer)

    # Sleek Frosted Glass Telemetry Card at bottom (replaces ugly cv2.putText box!)
    draw_glass_card(canvas, (76, 1485, W - 76, 1695), radius=30, accent_rgb=PALETTE["cyan"])
    d = ImageDraw.Draw(canvas)
    # 3 clean tabular telemetry columns
    cols = [
        (240, "RINGS LEFT", "06 / 08", PALETTE["cyan"]),
        (540, "BOUNCES",    "34",      PALETTE["text_primary"]),
        (840, "SPEED",      "1.42x",   PALETTE["amber"]),
    ]
    for x_c, lbl, val, vcol in cols:
        draw_centered_text(d, x_c, 1522, lbl, font("mono", 22), PALETTE["text_muted"])
        draw_centered_text(d, x_c, 1568, val, font("mono", 52), vcol)
    # Vertical glass dividers
    d.line([(390, 1525), (390, 1655)], fill=(255, 255, 255, 28), width=2)
    d.line([(690, 1525), (690, 1655)], fill=(255, 255, 255, 28), width=2)

    draw_centered_text(d, W // 2, 1750, "Each collision plays the next piano note", font("ui_semi", 28), PALETTE["text_muted"])
    canvas.convert("RGB").save(OUT_DIR / "pro_01_physics.png")


def build_pro_barrace_preview():
    """Channel 2: DATA PULSE (Bloomberg/Vox Editorial Dark + Real Circular Flags + Gradient Bars)"""
    canvas = make_studio_canvas(W, H, orb1_rgb=(46, 229, 157), orb2_rgb=(56, 217, 255), seed=202)

    y_after = draw_eyebrow_pill(canvas, W // 2, 102, "WORLD BANK DATA", PALETTE["emerald"])
    d = ImageDraw.Draw(canvas)
    draw_centered_text(d, W // 2, y_after + 24, "Largest Economies", font("display", 72), PALETTE["text_primary"])
    draw_centered_text(d, W // 2, y_after + 104, "Nominal GDP in Trillions (USD)", font("ui_semi", 32), PALETTE["text_muted"])

    # Main frosted editorial chart container
    draw_glass_card(canvas, (56, 365, W - 56, 1465), radius=34, fill_rgb=(13, 18, 30), fill_alpha=205)
    d = ImageDraw.Draw(canvas)

    left_x = 248
    max_bar_w = 575

    # Clean translucent axis gridlines + giant subtle watermark Year via alpha overlay
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    ticks = [(0.0, "$0T"), (0.33, "$10T"), (0.66, "$20T"), (1.0, "$30T")]
    for frac, tlbl in ticks:
        gx = int(left_x + max_bar_w * frac)
        od.line([(gx, 435), (gx, 1415)], fill=(255, 255, 255, 24), width=2)
        draw_centered_text(od, gx, 392, tlbl, font("mono", 22), (*PALETTE["text_muted"], 220))
    # Subtle frosted watermark Year inside chart bottom-right
    od.text((575, 1210), "2024", font=font("mono", 172), fill=(255, 255, 255, 26))
    canvas.alpha_composite(ov)
    d = ImageDraw.Draw(canvas)

    rows = [
        ("us", "USA",     29.2, (56, 152, 255)),
        ("es", "SPAIN",   18.8, (255, 92, 118)),
        ("jp", "JAPAN",   12.4, (255, 196, 54)),
        ("in", "INDIA",   9.8,  (255, 148, 56)),
        ("gb", "UK",      7.6,  (168, 125, 255)),
        ("br", "BRAZIL",  6.1,  (46, 229, 157)),
        ("tr", "TURKEY",  4.8,  (245, 72, 92)),
        ("kr", "KOREA",   4.2,  (56, 217, 255)),
    ]

    top_y = 468
    bar_h = 88
    gap = 28
    max_v = 30.0
    for idx, (code, name, val, col) in enumerate(rows):
        y1 = top_y + idx * (bar_h + gap)
        y2 = y1 + bar_h
        bw = max(84, int(max_bar_w * (val / max_v)))

        lbl_f = font("ui_bold", 28)
        bb = d.textbbox((0, 0), name, font=lbl_f)
        d.text((left_x - 24 - (bb[2] - bb[0]), y1 + 26), name, font=lbl_f, fill=PALETTE["text_primary"])

        draw_gradient_bar(canvas, (left_x, y1, left_x + bw, y2), col, radius=18, glow=(idx == 0))
        paste_circular_flag(canvas, code, left_x + bw - 38, y1 + bar_h // 2, diameter=60)

        d = ImageDraw.Draw(canvas)
        d.text((left_x + bw + 18, y1 + 26), f"${val:.1f}T", font=font("mono", 30), fill=PALETTE["text_primary"] if idx == 0 else (*col, 255))

    # Bottom Leader Spotlight Glass Bar
    draw_glass_card(canvas, (56, 1515, W - 56, 1710), radius=30, accent_rgb=PALETTE["emerald"])
    d = ImageDraw.Draw(canvas)
    d.text((104, 1548), "CURRENT #1 LEADER", font=font("mono", 22), fill=PALETTE["emerald"])
    d.text((104, 1588), "UNITED STATES", font=font("display", 54), fill=PALETTE["text_primary"])
    d.text((690, 1568), "$29.2T", font=font("mono", 74), fill=PALETTE["amber"])

    draw_centered_text(d, W // 2, 1760, "Who will be #1 by 2035? Comment below", font("ui_semi", 28), PALETTE["text_muted"])
    canvas.convert("RGB").save(OUT_DIR / "pro_02_barrace.png")


def build_pro_english_preview():
    """Channel 3: GÜNLÜK İNGİLİZCE (Apple Keynote Dark Pro + Live Waveform + Inline Highlighted Idiom)"""
    canvas = make_studio_canvas(W, H, orb1_rgb=(168, 125, 255), orb2_rgb=(46, 229, 157), seed=303)

    # Thin modern story progress bar at top (alpha-blended overlay!)
    ov_top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    otd = ImageDraw.Draw(ov_top)
    seg_w = (W - 140 - 20) / 3
    for i in range(3):
        x1 = int(70 + i * (seg_w + 10))
        x2 = int(x1 + seg_w)
        col = (*PALETTE["cyan"], 235) if i == 0 else (255, 255, 255, 42)
        otd.rounded_rectangle([x1, 76, x2, 84], radius=4, fill=col)
    canvas.alpha_composite(ov_top)

    draw_eyebrow_pill(canvas, W // 2, 118, "GÜNLÜK İNGİLİZCE  •  01/03", PALETTE["violet"])

    # Card 1: Hero English Phrase Glass Card with Live Waveform
    draw_glass_card(canvas, (72, 235, W - 72, 735), radius=38, fill_rgb=(18, 22, 42), accent_rgb=PALETTE["violet"])
    ov1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(ov1)
    draw_centered_text(d1, W // 2, 282, "DİNLE VE TAHMİN ET", font("mono", 24), (*PALETTE["amber"], 255))
    draw_centered_text(d1, W // 2, 352, "Piece of cake", font("display", 94), (*PALETTE["text_primary"], 255))

    # Sleek translucent glass phonetic pill (Turkish-friendly pronunciation!)
    pf = font("mono", 28)
    ptxt = "/ pis of keyk /"
    pbb = d1.textbbox((0, 0), ptxt, font=pf)
    pw = (pbb[2] - pbb[0]) + 56
    d1.rounded_rectangle([W // 2 - pw // 2, 488, W // 2 + pw // 2, 546], radius=29, fill=(255, 255, 255, 20), outline=(255, 255, 255, 48), width=2)
    draw_centered_text(d1, W // 2, 498, ptxt, pf, (205, 218, 245, 240))

    # Minimal glowing audio waveform inside hero card
    n_bars = 28
    bw, bgap = 8, 10
    tot_w = n_bars * bw + (n_bars - 1) * bgap
    sx = (W - tot_w) // 2
    wy = 640
    for i in range(n_bars):
        cd = abs(i - (n_bars - 1) / 2.0) / (n_bars / 2.0)
        amp = (1.0 - 0.6 * cd) * (0.35 + 0.65 * abs(math.sin(i * 0.72)))
        bh = int(10 + amp * 58)
        d1.rounded_rectangle([sx + i * (bw + bgap), wy - bh // 2, sx + i * (bw + bgap) + bw, wy + bh // 2], radius=4, fill=(*PALETTE["violet"], int(115 + 135 * amp)))
    canvas.alpha_composite(ov1)

    # Card 2: Emerald Reveal Card (Sleek, breathable, translucent coral myth pill)
    draw_glass_card(canvas, (72, 795, W - 72, 1175), radius=38, fill_rgb=(12, 38, 36), fill_alpha=225, accent_rgb=PALETTE["emerald"])
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    mf = font("ui_bold", 25)
    mtxt = "BİR DİLİM KEK DEĞİL!"
    mbb = d2.textbbox((0, 0), mtxt, font=mf)
    mw = (mbb[2] - mbb[0]) + 52
    d2.rounded_rectangle([W // 2 - mw // 2, 845, W // 2 + mw // 2, 898], radius=26, fill=(255, 92, 118, 38), outline=(255, 92, 118, 130), width=2)
    draw_centered_text(d2, W // 2, 855, mtxt, mf, (*PALETTE["coral"], 255))

    draw_centered_text(d2, W // 2, 948, "Çocuk oyuncağı", font("display", 68), (*PALETTE["emerald"], 255))
    draw_centered_text(d2, W // 2, 1045, "Çok kolay, zahmetsiz iş", font("ui_semi", 34), (*PALETTE["text_primary"], 245))
    canvas.alpha_composite(ov2)

    # Card 3: Example Sentence Card with Inline Highlighted Idiom
    draw_glass_card(canvas, (72, 1235, W - 72, 1595), radius=36, fill_rgb=(16, 20, 36), fill_alpha=215)
    ov3 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(ov3)
    draw_centered_text(d3, W // 2, 1280, "GERÇEK KULLANIM", font("mono", 23), (*PALETTE["cyan"], 255))
    draw_centered_text(d3, W // 2, 1345, '"The driving test was a', font("ui_bold", 40), (*PALETTE["text_primary"], 255))
    draw_centered_text(d3, W // 2, 1405, 'piece of cake!"', font("display", 46), (*PALETTE["amber"], 255))
    d3.line([(240, 1485), (W - 240, 1485)], fill=(255, 255, 255, 30), width=2)
    draw_centered_text(d3, W // 2, 1510, "Ehliyet sınavı çocuk oyuncağıydı!", font("ui", 32), (*PALETTE["text_muted"], 240))
    canvas.alpha_composite(ov3)

    draw_eyebrow_pill(canvas, W // 2, 1690, "UNUTMAMAK İÇİN KAYDET", PALETTE["amber"], dot=False)
    canvas.convert("RGB").save(OUT_DIR / "pro_03_english.png")


if __name__ == "__main__":
    build_pro_physics_preview()
    build_pro_barrace_preview()
    build_pro_english_preview()
    print("ALL 3 PRO PREVIEWS READY ->", OUT_DIR)
