"""
PRO Design System (content-factory/design/pro_ui.py)
Provides studio-grade typography (Outfit, Plus Jakarta Sans, JetBrains Mono),
atmospheric obsidian mesh backgrounds with film grain & dot matrix,
multi-layer frosted glass cards with soft drop shadows, glowing badges, and gradient bars.
"""
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DESIGN_DIR = Path(__file__).resolve().parent
FACTORY_DIR = DESIGN_DIR.parent
FONTS_DIR = FACTORY_DIR / "assets" / "fonts"
FLAGS_DIR = FACTORY_DIR / "assets" / "flags"

_FONT_CACHE = {}

# Refined Studio Color Tokens (RGB)
PALETTE = {
    "obsidian":     (7, 9, 15),
    "obsidian_2":   (12, 16, 28),
    "glass_bg":     (16, 21, 36),
    "glass_border": (255, 255, 255),
    "text_primary": (246, 248, 252),
    "text_muted":   (156, 168, 194),
    "cyan":         (56, 217, 255),
    "amber":        (255, 196, 54),
    "emerald":      (46, 229, 157),
    "coral":        (255, 92, 118),
    "violet":       (168, 125, 255),
}


def font(family: str, size: int) -> ImageFont.FreeTypeFont:
    """
    Loads cached studio Google Fonts:
      'display'     -> Outfit-ExtraBold
      'display_b'   -> Outfit-Bold
      'ui_bold'     -> PlusJakartaSans-Bold
      'ui_semi'     -> PlusJakartaSans-SemiBold
      'ui'          -> PlusJakartaSans-Regular
      'mono'        -> JetBrainsMono-Bold
    """
    key = (family, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    mapping = {
        "display":   "Outfit-ExtraBold.ttf",
        "display_b": "Outfit-Bold.ttf",
        "ui_bold":   "PlusJakartaSans-Bold.ttf",
        "ui_semi":   "PlusJakartaSans-SemiBold.ttf",
        "ui":        "PlusJakartaSans-Regular.ttf",
        "sans":      "PlusJakartaSans-Regular.ttf",
        "sans_bold": "PlusJakartaSans-Bold.ttf",
        "mono":      "JetBrainsMono-Bold.ttf",
        "serif":     "PlayfairDisplay-Bold.ttf",
        "condensed": "BebasNeue-Regular.ttf",
    }
    p = FONTS_DIR / mapping.get(family, "PlusJakartaSans-Bold.ttf")
    f = ImageFont.truetype(str(p), size=size) if p.exists() else ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def make_studio_canvas(
    w: int,
    h: int,
    orb1_rgb: Tuple[int, int, int] = (56, 217, 255),
    orb2_rgb: Tuple[int, int, int] = (168, 125, 255),
    dot_grid: bool = True,
    grain: bool = True,
    seed: int = 42,
) -> Image.Image:
    """Generates a lush dark obsidian mesh canvas with ambient color light orbs, subtle dot grid, and fine film grain."""
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    c0 = np.array(PALETTE["obsidian"], dtype=np.float32)
    c1 = np.array(PALETTE["obsidian_2"], dtype=np.float32)
    arr = np.broadcast_to(c0[None, None, :] + (c1 - c0)[None, None, :] * (y[:, :, None] ** 1.1), (h, w, 3)).copy()

    # Ambient Orb 1 (upper right)
    d1 = ((x - 0.82) * 1.1) ** 2 + ((y - 0.14) * 1.55) ** 2
    g1 = np.exp(-d1 * 4.2) * 0.19
    # Ambient Orb 2 (lower left)
    d2 = ((x - 0.16) * 1.1) ** 2 + ((y - 0.84) * 1.55) ** 2
    g2 = np.exp(-d2 * 4.2) * 0.15

    for ch in range(3):
        arr[:, :, ch] += orb1_rgb[ch] * g1 + orb2_rgb[ch] * g2

    if grain:
        rng = np.random.default_rng(seed)
        noise = rng.normal(0.0, 2.2, (h, w, 1)).astype(np.float32)
        arr += noise

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

    if dot_grid:
        dots = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dots)
        for gy in range(28, h, 36):
            for gx in range(28, w, 36):
                dd.rectangle([gx, gy, gx + 1, gy + 1], fill=(255, 255, 255, 16))
        img = Image.alpha_composite(img, dots)

    return img


def draw_glass_card(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    radius: int = 30,
    fill_rgb: Tuple[int, int, int] = (18, 24, 42),
    fill_alpha: int = 212,
    accent_rgb: Optional[Tuple[int, int, int]] = None,
    border_alpha: int = 44,
    shadow_alpha: int = 125,
) -> Image.Image:
    """Composites a soft-shadowed frosted glass card with subtle top-lit sheen and crisp 1.5px border."""
    x1, y1, x2, y2 = box
    w, h = canvas.size

    # 1) Soft drop shadow + optional colored ambient glow
    pad = 48
    sh_w, sh_h = (x2 - x1) + pad * 2, (y2 - y1) + pad * 2
    sh = Image.new("RGBA", (sh_w, sh_h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([pad, pad + 14, pad + (x2 - x1), pad + (y2 - y1) + 14], radius=radius, fill=(0, 0, 0, shadow_alpha))
    if accent_rgb is not None:
        sd.rounded_rectangle([pad - 2, pad - 2, pad + (x2 - x1) + 2, pad + (y2 - y1) + 2], radius=radius + 2, outline=(*accent_rgb, 75), width=6)
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    canvas.alpha_composite(sh, dest=(x1 - pad, y1 - pad))

    # 2) Card surface with subtle vertical glass sheen
    cw, ch = x2 - x1, y2 - y1
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=radius, fill=(*fill_rgb, fill_alpha))

    # Top subtle glass highlight sheen
    sheen = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    shd = ImageDraw.Draw(sheen)
    for row in range(min(120, ch // 2)):
        a = int(20 * (1.0 - row / max(1, min(120, ch // 2))) ** 1.8)
        shd.line([(radius // 2, row), (cw - radius // 2, row)], fill=(255, 255, 255, a))
    # Mask sheen to card rounded rect
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=radius, fill=255)
    sheen.putalpha(Image.composite(sheen.split()[3], Image.new("L", (cw, ch), 0), mask))
    card = Image.alpha_composite(card, sheen)

    # Crisp specular border
    bd_col = (*accent_rgb, 155) if accent_rgb is not None else (255, 255, 255, border_alpha)
    ImageDraw.Draw(card).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=radius, outline=bd_col, width=2)
    # Brighter top rim catch-light
    ImageDraw.Draw(card).line([(radius, 1), (cw - radius, 1)], fill=(255, 255, 255, 78), width=2)

    canvas.alpha_composite(card, dest=(x1, y1))
    return canvas


def draw_eyebrow_pill(
    canvas: Image.Image,
    cx: int,
    y: int,
    text: str,
    accent_rgb: Tuple[int, int, int],
    dot: bool = True,
) -> int:
    """Draws a refined Linear/Apple-style translucent eyebrow pill with glowing status dot."""
    f = font("mono", 22)
    spaced = " ".join(list(text.upper())) if len(text) <= 14 else text.upper()
    tmp = ImageDraw.Draw(canvas)
    bb = tmp.textbbox((0, 0), spaced, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x = 26
    dot_space = 24 if dot else 0
    pw = tw + pad_x * 2 + dot_space
    ph = th + 22
    x1, y1 = cx - pw // 2, y
    x2, y2 = x1 + pw, y1 + ph

    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([x1, y1, x2, y2], radius=ph // 2, fill=(*accent_rgb, 26), outline=(*accent_rgb, 115), width=2)
    if dot:
        dx = x1 + pad_x + 5
        dy = y1 + ph // 2
        d.ellipse([dx - 6, dy - 6, dx + 6, dy + 6], fill=(*accent_rgb, 255))
    d.text((x1 + pad_x + dot_space, y1 + (ph - th) // 2 - 2), spaced, font=f, fill=(*accent_rgb, 255))
    canvas.alpha_composite(ov)
    return y2


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    f: ImageFont.FreeTypeFont,
    fill: tuple,
) -> int:
    bb = draw.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((cx - tw // 2, y), text, font=f, fill=fill)
    return th


def draw_gradient_bar(
    canvas: Image.Image,
    box: Tuple[int, int, int, int],
    color_rgb: Tuple[int, int, int],
    radius: int = 18,
    glow: bool = True,
) -> None:
    """Draws a sleek horizontal gradient bar (deep rich left -> luminous glowing right tip)."""
    x1, y1, x2, y2 = box
    bw, bh = max(10, x2 - x1), max(10, y2 - y1)

    if glow:
        g_pad = 24
        gl = Image.new("RGBA", (bw + g_pad * 2, bh + g_pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(gl).rounded_rectangle(
            [g_pad, g_pad + 4, g_pad + bw, g_pad + bh + 4],
            radius=radius,
            fill=(*color_rgb, 68),
        )
        gl = gl.filter(ImageFilter.GaussianBlur(14))
        canvas.alpha_composite(gl, dest=(x1 - g_pad, y1 - g_pad))

    xs = np.linspace(0.0, 1.0, bw, dtype=np.float32)[None, :, None]
    c_left = np.array([max(12, int(c * 0.48)) for c in color_rgb], dtype=np.float32)
    c_right = np.array([min(255, int(c * 1.08 + 18)) for c in color_rgb], dtype=np.float32)
    grad = np.broadcast_to(c_left + (c_right - c_left) * xs, (bh, bw, 3)).astype(np.uint8)
    bar_img = Image.fromarray(grad).convert("RGBA")

    # Subtle top glossy highlight
    bar_d = ImageDraw.Draw(bar_img)
    bar_d.line([(radius, 2), (bw - radius, 2)], fill=(255, 255, 255, 95), width=2)

    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=255)
    bar_img.putalpha(mask)
    canvas.alpha_composite(bar_img, dest=(x1, y1))


def paste_circular_flag(canvas: Image.Image, code: str, cx: int, cy: int, diameter: int) -> None:
    """Composites a razor-sharp circular country flag badge with subtle white ring onto canvas."""
    p = FLAGS_DIR / f"{code}.png"
    if not p.exists():
        return
    im = Image.open(p).convert("RGB")
    sw, sh = im.size
    s = min(sw, sh)
    im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2))
    im = im.resize((diameter, diameter), Image.Resampling.LANCZOS).convert("RGBA")

    mask = Image.new("L", (diameter, diameter), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, diameter - 1, diameter - 1], fill=255)
    im.putalpha(mask)

    rim = Image.new("RGBA", (diameter + 6, diameter + 6), (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse([0, 0, diameter + 5, diameter + 5], outline=(255, 255, 255, 210), width=3)
    rim.alpha_composite(im, dest=(3, 3))
    canvas.alpha_composite(rim, dest=(cx - (diameter + 6) // 2, cy - (diameter + 6) // 2))
