"""
PRO Daily English Interactive Quiz Engine v3 (content-factory/channels/english/daily_english_pro.py)
Supports locked-in PRO Brand Themes for Turkish Audience (30 Saniye İngilizce):
  - 'magazine' (Theme B: Warm Magazine Light — Cream paper, Playfair Serif, terracotta & sage cards, live voice waveform)
  - 'cinema'   (Theme D: Cinema Minimal — Deep obsidian-gold movie typography, glowing glass cards, live voice waveform)
  - 'random'   (Randomly chooses between Theme B & Theme D for automated daily variety!)

v3 Upgrades:
  1. TRUE 3.0-second interactive countdown (animated 3... 2... 1... badge + 3 rising ticks + depleting bar AFTER EN voice!)
  2. True Turkish uppercase (`tr_upper` -> KAÇ TANESİNİ BİLDİN?, İ/I fixed!) + crisp vector red cross badge (zero raw 'X'!)
  3. Dual-Native Bilingual Voices (Male Duo: Brian EN + Ahmet TR | Female Duo: Ava EN + Emel TR — ZERO foreign accent!)
  4. Target idiom highlighted cleanly right inside the English example sentence + balanced Safe Zone (y=138..1410)!
  5. ~5x faster 60 FPS rendering via pre-baked NumPy backdrop, pre-multiplied sprites & OpenCV waveforms (~15s/video)!
"""
import argparse
import asyncio
import datetime
import hashlib
import json
import math
import random
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))
if str(CHANNEL_DIR) not in sys.path:
    sys.path.insert(0, str(CHANNEL_DIR))

from idioms_bank import CATEGORIES, IDIOMS_BANK
from pro_ui import draw_centered_text, font, make_studio_canvas

OUTPUT_DIR = FACTORY_DIR / "output" / "english_pro"
WORK_DIR = FACTORY_DIR / "work" / "english_pro"
TTS_CACHE = WORK_DIR / "tts_cache"
STATE_FILE = WORK_DIR / "english_pro_history.json"
for _d in (OUTPUT_DIR, WORK_DIR, TTS_CACHE):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

# Universal Shorts/Reels Safe-Zone (x=64..924, y=138..1400 -> clear of right UI buttons & bottom captions!)
CARD_X, CARD_W = 64, 860
CARD_CX = CARD_X + CARD_W // 2
CARD1_Y, CARD2_Y, CARD3_Y = 232, 586, 940
CARD_H = 330
CTA_Y1, CTA_Y2 = 1312, 1394


def tr_upper(s: str) -> str:
    """True Turkish uppercase preserving dotted İ and dotless I."""
    return str(s).replace("i", "İ").replace("ı", "I").upper()


# ---------------------------------------------------------------------------
# Helpers: Smooth Easing, Paper Canvas, Soft Cards, Fast NumPy Blitting, TTS & SFX
# ---------------------------------------------------------------------------

def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _pil_to_premul(im_rgba: Image.Image) -> Tuple[np.ndarray, np.ndarray]:
    arr = np.asarray(im_rgba, dtype=np.float32)
    a = arr[:, :, 3:4] / 255.0
    return arr[:, :, [2, 1, 0]] * a, a


def _blit_premul(frame: np.ndarray, spr: Tuple[np.ndarray, np.ndarray], x0: int, y0: int, mult: float = 1.0) -> None:
    if mult <= 0.01:
        return
    fg_pre, a = spr
    sh, sw = fg_pre.shape[:2]
    fh, fw = frame.shape[:2]
    dx1, dy1 = max(0, x0), max(0, y0)
    dx2, dy2 = min(fw, x0 + sw), min(fh, y0 + sh)
    if dx2 <= dx1 or dy2 <= dy1:
        return
    sx1, sy1 = dx1 - x0, dy1 - y0
    sx2, sy2 = sx1 + (dx2 - dx1), sy1 + (dy2 - dy1)
    roi = frame[dy1:dy2, dx1:dx2].astype(np.float32)
    a_sub = a[sy1:sy2, sx1:sx2] * mult
    fg_sub = fg_pre[sy1:sy2, sx1:sx2] * mult
    frame[dy1:dy2, dx1:dx2] = np.clip(roi * (1.0 - a_sub) + fg_sub, 0, 255).astype(np.uint8)


def _draw_centered_box_text(d: ImageDraw.ImageDraw, cx: int, cy: int, txt: str, fnt, fill) -> None:
    bb = d.textbbox((0, 0), txt, font=fnt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((int(round(cx - tw / 2.0 - bb[0])), int(round(cy - th / 2.0 - bb[1]))), txt, font=fnt, fill=fill)


def make_paper_canvas(base_rgb=(248, 245, 238), grain=1.9, seed=32) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.full((H, W, 3), base_rgb, dtype=np.float32)
    arr += rng.normal(0.0, grain, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def make_soft_card_sprite(w: int, h: int, radius=30, fill=(255, 254, 250), border=(226, 219, 208), shadow_a=26) -> Image.Image:
    pad = 32
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 10, pad + w, pad + h + 10], radius=radius, fill=(20, 18, 15, shadow_a))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    im.alpha_composite(sh)
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([pad, pad, pad + w, pad + h], radius=radius, fill=(*fill, 255), outline=(*border, 255), width=2)
    im.alpha_composite(ov)
    return im


# Dual-Native Bilingual Host Pairs (Pure Native US English + Pure Native Istanbul Turkish — ZERO language-switch glitches!)
HOST_VOICE_PAIRS: Dict[str, Tuple[str, str]] = {
    "brian":  ("en-US-BrianNeural",  "tr-TR-AhmetNeural"),
    "ava":    ("en-US-AvaNeural",    "tr-TR-EmelNeural"),
    "andrew": ("en-US-AndrewNeural", "tr-TR-AhmetNeural"),
    "emma":   ("en-US-EmmaNeural",   "tr-TR-EmelNeural"),
}


async def _gen_edge_tts(text: str, voice: str, mp3_out: Path, rate: str, pitch: str) -> None:
    import edge_tts
    kwargs = {"text": text, "voice": voice, "rate": rate}
    if pitch:
        kwargs["pitch"] = pitch
    await edge_tts.Communicate(**kwargs).save(str(mp3_out))


def ensure_tts_wav(text: str, voice: str, is_tr: bool = False) -> Path:
    rate = "+0%"
    pitch = ("-1Hz" if "Emel" in voice else "-2Hz") if is_tr else ""
    h = hashlib.md5(f"v5_natural_0pct|{voice}|{rate}|{pitch}|{text}".encode("utf-8")).hexdigest()[:12]
    wav_p = TTS_CACHE / f"v4_{voice}_{h}.wav"
    if wav_p.exists() and wav_p.stat().st_size > 2000:
        return wav_p
    mp3_p = wav_p.with_suffix(".mp3")

    if is_tr:
        candidates = [voice, "tr-TR-EmelNeural", "tr-TR-AhmetNeural"]
    else:
        candidates = [voice, "en-US-BrianNeural", "en-US-AvaNeural", "en-US-GuyNeural"]
    seen = set()
    candidates = [c for c in candidates if not (c in seen or seen.add(c))]

    ok = False
    for v in candidates:
        for attempt in range(3):
            try:
                asyncio.run(_gen_edge_tts(text, v, mp3_p, rate=rate, pitch=pitch))
                if mp3_p.exists() and mp3_p.stat().st_size > 500:
                    ok = True
                    break
            except Exception as exc:
                print(f"  [TTS retry] {v} attempt {attempt+1}: {type(exc).__name__}")
                import time as _t
                _t.sleep(0.5)
        if ok:
            break

    if not ok:
        from gtts import gTTS
        print(f"  [TTS fallback] gTTS ({'tr' if is_tr else 'en'}) for: {text[:36]}")
        gTTS(text=text, lang="tr" if is_tr else "en", slow=False).save(str(mp3_p))

    af = (
        "highpass=f=85,equalizer=f=200:width_type=o:width=1.4:g=2.4,"
        "equalizer=f=3200:width_type=o:width=1.5:g=-1.2,treble=f=7400:g=-1.4,"
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB,"
        "areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-42dB,areverse"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(mp3_p), "-af", af,
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            str(wav_p),
        ],
        check=True,
    )
    if mp3_p.exists():
        mp3_p.unlink()
    return wav_p


def read_wav_float(wav_p: Path) -> np.ndarray:
    with wave.open(str(wav_p), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def synth_tick_sfx(freq: float = 820.0) -> np.ndarray:
    dur = 0.085
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 440.0)) * np.exp(-t * 46.0)
    return (0.76 * np.sin(2 * np.pi * freq * t) + 0.24 * np.sin(2 * np.pi * freq * 1.5 * t)) * env * 0.36


def synth_reveal_chime() -> np.ndarray:
    dur = 0.54
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 280.0)) * np.exp(-t * 6.8)
    return (
        0.52 * np.sin(2 * np.pi * 523.25 * t)
        + 0.32 * np.sin(2 * np.pi * 659.25 * t)
        + 0.24 * np.sin(2 * np.pi * 783.99 * t)
        + 0.16 * np.sin(2 * np.pi * 1046.50 * t)
    ) * env * 0.44


def synth_warm_bed(duration: float, seed: int) -> np.ndarray:
    """Crisp airy upper-register Rhodes chime bed (>= 220 Hz, ZERO continuous bass hum!)"""
    n = int((duration + 0.5) * SR)
    chords = [
        (261.63, 329.63, 392.00, 493.88),  # Cmaj7
        (220.00, 261.63, 329.63, 392.00),  # Am7
        (261.63, 349.23, 440.00, 523.25),  # Fmaj7
        (246.94, 293.66, 392.00, 493.88),  # G6
    ]
    out = np.zeros(n, dtype=np.float64)
    bar_len = 2.4
    for ci in range(int(math.ceil(duration / bar_len))):
        t0 = ci * bar_len
        s0 = int(t0 * SR)
        cn = min(n - s0, int(2.2 * SR))
        if cn <= 0:
            break
        ts = np.linspace(0, cn / SR, cn, endpoint=False)
        ch = chords[(ci + seed) % len(chords)]
        seg = np.zeros(cn, dtype=np.float64)
        for ni, nf in enumerate(ch):
            d_off = ni * 0.030
            td = np.maximum(0.0, ts - d_off)
            m = ts >= d_off
            tine = 0.22 * np.sin(2 * np.pi * (nf * 2.0) * td) * np.exp(-td * 9.0)
            body = 0.78 * np.sin(2 * np.pi * nf * td)
            env = (1.0 - np.exp(-td * 120.0)) * np.exp(-td * 1.85)
            seg += np.where(m, (body + tine) * env * 0.022, 0.0)
        out[s0 : s0 + cn] += seg
    return out


# ---------------------------------------------------------------------------
# Pre-render Crisp Editorial / Cinema Card Sprites (True Turkish + Highlighted Idioms!)
# ---------------------------------------------------------------------------

def fit_font(draw: ImageDraw.ImageDraw, text: str, family: str, max_size: int, max_w: int, min_size: int = 22) -> object:
    sz = max_size
    while sz >= min_size:
        f = font(family, sz)
        bb = draw.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 2
    return font(family, min_size)


def _make_blank_hint(meaning: str) -> str:
    """Turns a Turkish meaning into a clean A _ _ _ _ letter-blank clue preserving dotted İ, Ş, Ç, Ö, Ü, Ğ!"""
    out_words = []
    for w in meaning.strip().split():
        clean = w.strip(".,!?:;()\"'")
        if not clean:
            continue
        first = tr_upper(clean[0])
        if len(clean) <= 1:
            out_words.append(first)
        else:
            blanks = " ".join("_" for _ in range(min(5, len(clean) - 1)))
            out_words.append(f"{first} {blanks}")
    return "   ".join(out_words[:3])


def _draw_trap_badge(d: ImageDraw.ImageDraw, cx: int, cy: int, trap_txt: str, badge_rgb: Tuple[int, int, int], text_rgba: Tuple[int, int, int, int], max_w: int) -> None:
    """Draws a crisp circular vector red-cross icon + trap label cleanly centered (ZERO raw 'X' text!)."""
    clean_t = tr_upper(trap_txt.strip().rstrip("!")) + "!"
    f_t = fit_font(d, clean_t, "ui_bold", 23, max_w - 50, min_size=16)
    bb = d.textbbox((0, 0), clean_t, font=f_t)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    r_c = 15
    gap = 12
    tot_w = r_c * 2 + gap + tw
    x0 = int(cx - tot_w // 2)
    # Vector red circle with crisp white X cross
    d.ellipse([x0, cy - r_c, x0 + r_c * 2, cy + r_c], fill=(*badge_rgb, 245))
    d.line([(x0 + 9, cy - 6), (x0 + r_c * 2 - 9, cy + 6)], fill=(255, 255, 255, 255), width=4)
    d.line([(x0 + r_c * 2 - 9, cy - 6), (x0 + 9, cy + 6)], fill=(255, 255, 255, 255), width=4)
    d.text((x0 + r_c * 2 + gap - bb[0], int(cy - th / 2.0 - bb[1])), clean_t, font=f_t, fill=text_rgba)


def _find_highlight_span(sentence: str, phrase: str) -> Optional[Tuple[int, int]]:
    """Finds the target English phrase inside the example sentence (handles exact, punctuation, and simple verb stems!)."""
    s_low = sentence.lower()
    p_clean = re.sub(r"[.!?\"']", "", phrase.strip()).lower()
    if not p_clean:
        return None
    idx = s_low.find(p_clean)
    if idx >= 0:
        return idx, idx + len(p_clean)
    # Try matching phrase words allowing mild inflection on first verb (e.g. 'break' -> 'broke', 'give up' -> 'gave up')
    p_words = p_clean.split()
    if len(p_words) >= 2:
        tail = " ".join(p_words[1:])
        m = re.search(rf"\b[a-z']+\s+{re.escape(tail)}\b", s_low)
        if m:
            return m.start(), m.end()
    elif len(p_words) == 1 and len(p_words[0]) >= 4:
        m = re.search(rf"\b{re.escape(p_words[0][:4])}[a-z]*\b", s_low)
        if m:
            return m.start(), m.end()
    return None


def _draw_highlighted_sentence(
    d: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    sentence: str,
    phrase: str,
    family: str,
    max_sz: int,
    max_w: int,
    base_rgba: Tuple[int, int, int, int],
    hi_rgba: Tuple[int, int, int, int],
    hi_pill_rgba: Tuple[int, int, int, int],
) -> None:
    """Draws the quoted English example sentence with the target idiom highlighted in an accent pill!"""
    full = f'"{sentence.strip()}"'
    f_use = fit_font(d, full, family, max_sz, max_w - 24, min_size=22)
    span = _find_highlight_span(full, phrase)
    if not span:
        _draw_centered_box_text(d, cx, cy, full, f_use, base_rgba)
        return

    s0, s1 = span
    parts = [
        (full[:s0], False),
        (full[s0:s1], True),
        (full[s1:], False),
    ]
    bb_full = d.textbbox((0, 0), full, font=f_use)
    tot_w = bb_full[2] - bb_full[0]
    th = bb_full[3] - bb_full[1]
    cur_x = int(round(cx - tot_w / 2.0))
    base_y = int(round(cy - th / 2.0 - bb_full[1]))

    for seg_txt, is_hi in parts:
        if not seg_txt:
            continue
        # Advance using exact PIL textlength so kerning stays 100% seamless!
        seg_w = int(round(d.textlength(seg_txt, font=f_use)))
        if is_hi:
            d.rounded_rectangle(
                [cur_x - 8, cy - th // 2 - 9, cur_x + seg_w + 8, cy + th // 2 + 10],
                radius=12,
                fill=hi_pill_rgba,
            )
            d.text((cur_x, base_y), seg_txt, font=f_use, fill=hi_rgba)
        else:
            d.text((cur_x, base_y), seg_txt, font=f_use, fill=base_rgba)
        cur_x += seg_w


def build_card_layers_magazine(item: dict) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    """Builds Theme B (Warm Magazine Light) Universal Safe-Zone pre-multiplied sprites."""
    ink = (28, 25, 23)
    muted = (118, 110, 102)
    terra = (196, 82, 54)
    crimson = (206, 48, 52)
    sage = (22, 128, 88)
    cw, ch = CARD_W, CARD_H
    pad = 32
    cx = pad + cw // 2

    # Card 1: Hero English Phrase + Phonetic + space for live waveform
    l1 = make_soft_card_sprite(cw, ch, radius=28, fill=(255, 254, 250), border=(226, 219, 208))
    d1 = ImageDraw.Draw(l1)
    _draw_centered_box_text(d1, cx, pad + 38, f"EN  •  {tr_upper(item.get('badge', 'GÜNÜN DEYİMİ'))}", font("mono", 21), (*terra, 255))
    f_phr = fit_font(d1, item["phrase"], "serif", 84, cw - 60)
    _draw_centered_box_text(d1, cx, pad + 126, item["phrase"], f_phr, (*ink, 255))
    ptxt = item["phonetic"]
    pbb = d1.textbbox((0, 0), ptxt, font=font("mono", 24))
    pw = max(290, (pbb[2] - pbb[0]) + 56)
    d1.rounded_rectangle([cx - pw // 2, pad + 190, cx + pw // 2, pad + 240], radius=25, fill=(242, 237, 228, 255))
    _draw_centered_box_text(d1, cx, pad + 215, ptxt, font("mono", 24), (*muted, 255))

    # Card 1b: Interactive 3-Second Blank-Letter Quiz Hint Card
    lq = make_soft_card_sprite(cw, ch, radius=28, fill=(255, 249, 236), border=(232, 192, 118))
    dq = ImageDraw.Draw(lq)
    _draw_centered_box_text(dq, cx, pad + 44, "SENCE NE ANLAMA GELİYOR?", font("ui_bold", 26), (*terra, 255))
    hint_txt = _make_blank_hint(item["meaning"])
    f_hint = fit_font(dq, hint_txt, "mono", 44, cw - 68, min_size=24)
    _draw_centered_box_text(dq, cx, pad + 136, hint_txt, f_hint, (*ink, 245))
    _draw_centered_box_text(dq, cx, pad + 218, "3 SANİYEDE TAHMİN ET!", font("mono", 21), (*muted, 240))

    # Card 2: Sage Meaning Reveal Card (crisp vector red cross badge — zero raw 'X'!)
    l2 = make_soft_card_sprite(cw, ch, radius=28, fill=(230, 246, 238), border=(152, 208, 184))
    d2 = ImageDraw.Draw(l2)
    _draw_trap_badge(d2, cx, pad + 52, item["trap"], crimson, (*crimson, 255), cw - 64)
    f_m = fit_font(d2, item["meaning"], "serif", 68, cw - 60)
    _draw_centered_box_text(d2, cx, pad + 150, item["meaning"], f_m, (*sage, 255))
    f_s = fit_font(d2, item["sub"], "ui_semi", 30, cw - 70, min_size=20)
    _draw_centered_box_text(d2, cx, pad + 244, item["sub"], f_s, (*ink, 232))

    # Card 3: Bilingual Example Card with Highlighted Target Idiom!
    l3 = make_soft_card_sprite(cw, ch, radius=28, fill=(255, 254, 250), border=(226, 219, 208))
    d3 = ImageDraw.Draw(l3)
    _draw_centered_box_text(d3, cx, pad + 42, "GÜNLÜK KONUŞMA ÖRNEĞİ", font("mono", 21), (*muted, 255))
    _draw_highlighted_sentence(
        d3, cx, pad + 128, item["example_en_full"], item["phrase"],
        family="serif", max_sz=42, max_w=cw - 56,
        base_rgba=(*ink, 245), hi_rgba=(*terra, 255), hi_pill_rgba=(255, 224, 178, 185),
    )
    d3.line([(pad + 130, pad + 194), (pad + cw - 130, pad + 194)], fill=(*ink, 34), width=2)
    f_tr = fit_font(d3, item["example_tr"], "ui_semi", 30, cw - 64, min_size=20)
    _draw_centered_box_text(d3, cx, pad + 248, item["example_tr"], f_tr, (*ink, 228))

    return {k: _pil_to_premul(v) for k, v in (("l1", l1), ("lq", lq), ("l2", l2), ("l3", l3))}


def build_card_layers_cinema(item: dict) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    """Builds Theme D (Cinema Minimal Dark) Universal Safe-Zone pre-multiplied sprites."""
    gold = (255, 202, 88)
    cream = (248, 245, 238)
    muted = (168, 176, 194)
    coral = (255, 96, 112)
    emerald = (72, 242, 168)
    cw, ch = CARD_W, CARD_H
    cx = cw // 2

    # Card 1: Hero Serif Idiom + Phonetic
    l1 = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    d1.rounded_rectangle([2, 2, cw - 3, ch - 3], radius=28, fill=(18, 24, 42, 232), outline=(*gold, 150), width=2)
    _draw_centered_box_text(d1, cx, 38, f"EN  •  {tr_upper(item.get('badge', 'GÜNÜN DEYİMİ'))}", font("mono", 21), (*gold, 240))
    f_phr = fit_font(d1, item["phrase"], "serif", 84, cw - 60)
    _draw_centered_box_text(d1, cx, 126, item["phrase"], f_phr, (*cream, 255))
    _draw_centered_box_text(d1, cx, 212, item["phonetic"], font("mono", 25), (*muted, 248))

    # Card 1b: Interactive 3-Second Blank-Letter Quiz Hint Card
    lq = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dq = ImageDraw.Draw(lq)
    dq.rounded_rectangle([2, 2, cw - 3, ch - 3], radius=28, fill=(24, 28, 50, 236), outline=(*coral, 185), width=2)
    _draw_centered_box_text(dq, cx, 44, "SENCE NE ANLAMA GELİYOR?", font("ui_bold", 26), (*coral, 250))
    hint_txt = _make_blank_hint(item["meaning"])
    f_hint = fit_font(dq, hint_txt, "mono", 44, cw - 68, min_size=24)
    _draw_centered_box_text(dq, cx, 136, hint_txt, f_hint, (*gold, 255))
    _draw_centered_box_text(dq, cx, 218, "3 SANİYEDE TAHMİN ET!", font("mono", 21), (*muted, 240))

    # Card 2: Emerald & Gold Meaning Reveal Card
    l2 = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([2, 2, cw - 3, ch - 3], radius=28, fill=(14, 40, 38, 240), outline=(*emerald, 215), width=3)
    _draw_trap_badge(d2, cx, 52, item["trap"], coral, (*coral, 255), cw - 64)
    f_m = fit_font(d2, item["meaning"], "display", 66, cw - 60)
    _draw_centered_box_text(d2, cx, 150, item["meaning"], f_m, (*gold, 255))
    f_s = fit_font(d2, item["sub"], "ui_semi", 30, cw - 70, min_size=20)
    _draw_centered_box_text(d2, cx, 244, item["sub"], f_s, (*cream, 234))

    # Card 3: Bilingual Example Card with Highlighted Target Idiom!
    l3 = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(l3)
    d3.rounded_rectangle([2, 2, cw - 3, ch - 3], radius=28, fill=(18, 24, 42, 234), outline=(255, 255, 255, 76), width=2)
    _draw_centered_box_text(d3, cx, 42, "GÜNLÜK KONUŞMA ÖRNEĞİ", font("mono", 21), (*gold, 225))
    _draw_highlighted_sentence(
        d3, cx, 128, item["example_en_full"], item["phrase"],
        family="ui_bold", max_sz=38, max_w=cw - 56,
        base_rgba=(*cream, 248), hi_rgba=(*gold, 255), hi_pill_rgba=(255, 202, 88, 48),
    )
    d3.line([(130, 194), (cw - 130, 194)], fill=(255, 255, 255, 48), width=2)
    f_tr = fit_font(d3, item["example_tr"], "ui_semi", 30, cw - 64, min_size=20)
    _draw_centered_box_text(d3, cx, 248, item["example_tr"], f_tr, (*muted, 248))

    return {k: _pil_to_premul(v) for k, v in (("l1", l1), ("lq", lq), ("l2", l2), ("l3", l3))}


def make_cd_digit_sprites(theme: str) -> Dict[int, Tuple[np.ndarray, np.ndarray]]:
    """Pre-renders crisp circular 3 / 2 / 1 countdown badges placed right next to the 3s countdown bar!"""
    is_light = (theme == "magazine")
    accent = (196, 82, 54) if is_light else (255, 202, 88)
    fill_c = (196, 82, 54, 255) if is_light else (255, 202, 88, 255)
    fg_c = (255, 255, 255, 255) if is_light else (16, 20, 32, 255)
    out = {}
    for digit in (1, 2, 3):
        im = Image.new("RGBA", (66, 66), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([4, 4, 61, 61], fill=fill_c, outline=(*accent, 255), width=3)
        _draw_centered_box_text(d, 33, 33, str(digit), font("display", 36), fg_c)
        out[digit] = _pil_to_premul(im)
    return out


def select_episode_items(ep_num: int, category: str = "auto", count: int = 3) -> Tuple[str, List[dict]]:
    cat_keys = list(CATEGORIES.keys())
    if category not in CATEGORIES:
        category = cat_keys[(ep_num - 1) % len(cat_keys)]
    pool = [c for c in IDIOMS_BANK if c.get("category") == category]
    if not pool:
        pool = IDIOMS_BANK
    cat_turn = (ep_num - 1) // len(cat_keys)
    start = (cat_turn * count) % len(pool)
    return category, [pool[(start + i) % len(pool)] for i in range(count)]


def peek_next_episode() -> int:
    if STATE_FILE.exists():
        try:
            return int(json.loads(STATE_FILE.read_text(encoding="utf-8")).get("ep", 0)) + 1
        except Exception:
            pass
    return 1


def commit_episode(ep: int) -> None:
    STATE_FILE.write_text(json.dumps({"ep": ep}, indent=2), encoding="utf-8")


def prepare_tts_for_items(items: List[dict], voice_key: str = "brian") -> List[dict]:
    """Dual-Native TTS: Native EN voice reads English phrase & example; Native TR voice reads Turkish meaning!"""
    en_voice, tr_voice = HOST_VOICE_PAIRS.get(voice_key, HOST_VOICE_PAIRS["brian"])
    prepared = []
    for item in items:
        w_phr = ensure_tts_wav(item["phrase"], en_voice, is_tr=False)
        w_tr = ensure_tts_wav(item["tts_tr"], tr_voice, is_tr=True)
        w_ex = ensure_tts_wav(item["example_en_full"], en_voice, is_tr=False)
        prepared.append({
            "item": item,
            "phr_wav": w_phr,
            "tr_wav": w_tr,
            "ex_wav": w_ex,
        })
    return prepared


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", choices=["magazine", "cinema", "random"], default="random")
    parser.add_argument("--category", choices=list(CATEGORIES.keys()) + ["auto", "random"], default="auto")
    parser.add_argument("--voice", "--voice-tr", dest="voice", choices=list(HOST_VOICE_PAIRS.keys()) + ["random", "auto"], default="auto")
    parser.add_argument("--ep", type=int, default=0, help="Optional explicit episode index (1-based)")
    parser.add_argument("--prepare-audio-only", action="store_true", help="Only download/cache TTS WAVs then exit")
    args = parser.parse_args()

    ep = args.ep if args.ep > 0 else peek_next_episode()
    cat_req = random.choice(list(CATEGORIES.keys())) if args.category == "random" else args.category
    cat_key, items = select_episode_items(ep, category=cat_req, count=3)
    cat_meta = CATEGORIES[cat_key]

    # Alternate cleanly between Male Duo (Brian EN + Ahmet TR) and Female Duo (Ava EN + Emel TR)!
    if args.voice == "auto":
        voice_key = "brian" if ep % 2 == 1 else "ava"
    elif args.voice == "random":
        voice_key = random.choice(["brian", "ava"])
    else:
        voice_key = args.voice

    if args.prepare_audio_only:
        print(f"[Daily English PRO v3] Pre-caching Dual-Native TTS ({voice_key}) for Ep #{ep} ({cat_key})...")
        prepare_tts_for_items(items, voice_key=voice_key)
        print(f"[Daily English PRO v3] Audio cache ready for Ep #{ep} ({[x['id'] for x in items]})")
        return

    theme = args.theme if args.theme in ("magazine", "cinema") else random.choice(["magazine", "cinema"])
    commit_episode(ep)
    seed = ep * 521 + (11 if theme == "magazine" else 29)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Build exact per-card timeline with TRUE 3.00-second quiz countdown!
    card_data = []
    t_cursor = 0.0
    countdown_dur = 3.00
    for idx, entry in enumerate(prepare_tts_for_items(items, voice_key=voice_key)):
        a_phr = read_wav_float(entry["phr_wav"])
        a_tr = read_wav_float(entry["tr_wav"])
        a_ex = read_wav_float(entry["ex_wav"])
        d_phr = len(a_phr) / SR
        d_tr = len(a_tr) / SR
        d_ex = len(a_ex) / SR

        t_phr_start = 0.16
        t_tick0 = t_phr_start + d_phr + 0.16
        t_reveal = t_tick0 + countdown_dur  # True 3.00s thinking time!
        t_tr_start = t_reveal + 0.10
        t_ex_card = t_tr_start + d_tr + 0.20
        t_ex_start = t_ex_card + 0.12
        card_dur = t_ex_start + d_ex + 0.52

        layers = build_card_layers_magazine(entry["item"]) if theme == "magazine" else build_card_layers_cinema(entry["item"])
        card_data.append({
            "idx": idx,
            "item": entry["item"],
            "layers": layers,
            "t_global_start": t_cursor,
            "dur": card_dur,
            "t_phr_start": t_phr_start,
            "t_tick0": t_tick0,
            "t_reveal": t_reveal,
            "t_tr_start": t_tr_start,
            "t_ex_card": t_ex_card,
            "t_ex_start": t_ex_start,
            "a_phr": a_phr,
            "a_tr": a_tr,
            "a_ex": a_ex,
        })
        t_cursor += card_dur

    total_dur = t_cursor
    n_frames = int(math.ceil(total_dur * FPS))

    # Build master audio track (Dual-Native Voices + 3 rising countdown ticks + bright reveal chime + warm bed)
    n_samp = int((total_dur + 0.5) * SR)
    voice_bus = np.zeros(n_samp, dtype=np.float64)
    sfx_bus = np.zeros(n_samp, dtype=np.float64)
    ticks_3 = [synth_tick_sfx(720.0), synth_tick_sfx(840.0), synth_tick_sfx(980.0)]
    chime_clip = synth_reveal_chime()

    def mix(buf, clip, t_sec, gain=1.0):
        s0 = int(t_sec * SR)
        s1 = min(len(buf), s0 + len(clip))
        if s0 < len(buf) and s1 > s0:
            buf[s0:s1] += clip[: s1 - s0] * gain

    for cd in card_data:
        g0 = cd["t_global_start"]
        mix(voice_bus, cd["a_phr"], g0 + cd["t_phr_start"], 0.96)
        for k in range(3):
            mix(sfx_bus, ticks_3[k], g0 + cd["t_tick0"] + k * 1.0, 0.88)
        mix(sfx_bus, chime_clip, g0 + cd["t_reveal"], 0.92)
        mix(voice_bus, cd["a_tr"], g0 + cd["t_tr_start"], 0.96)
        mix(voice_bus, cd["a_ex"], g0 + cd["t_ex_start"], 0.96)

    bed_bus = synth_warm_bed(total_dur, seed=seed)
    master = voice_bus * 0.92 + sfx_bus * 0.85 + bed_bus[:n_samp]
    peak = float(np.max(np.abs(master))) + 1e-9
    master_i16 = np.clip((master / peak) * 0.90 * 32767.0, -32768, 32767).astype(np.int16)

    win = int(SR / FPS)
    env_per_frame = np.zeros(n_frames, dtype=np.float32)
    for fi in range(n_frames):
        s0 = fi * win
        s1 = min(len(voice_bus), s0 + win * 2)
        if s1 > s0:
            env_per_frame[fi] = min(1.0, float(np.sqrt(np.mean(voice_bus[s0:s1] ** 2))) * 5.2)

    # Pre-bake static backdrop ONCE as NumPy BGR (True Turkish uppercase CTA!)
    cta_up = tr_upper(cat_meta["cta"])
    hdr_tag = tr_upper(cat_meta["header_tag"])
    if theme == "magazine":
        bg_pil = make_paper_canvas((248, 245, 238), grain=1.9, seed=seed)
        ink = (28, 25, 23)
        terra = (196, 82, 54)
        ov_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dbg = ImageDraw.Draw(ov_bg)
        dbg.text((CARD_X, 172), f"30 SANİYE İNGİLİZCE  •  {hdr_tag}", font=font("mono", 21), fill=(*terra, 255))
        dbg.line([(CARD_X, 210), (CARD_X + CARD_W, 210)], fill=(*ink, 35), width=2)
        dbg.rounded_rectangle([CARD_X, CTA_Y1, CARD_X + CARD_W, CTA_Y2], radius=41, fill=(*terra, 246))
        f_cta = fit_font(dbg, cta_up, "ui_bold", 24, CARD_W - 48, min_size=17)
        _draw_centered_box_text(dbg, CARD_CX, (CTA_Y1 + CTA_Y2) // 2, cta_up, f_cta, (255, 255, 255, 255))
        bg_pil.alpha_composite(ov_bg)
        accent_bgr = (54, 82, 196)
        track_bgr = (224, 219, 212)
        pad_c = 32
    else:
        bg_pil = make_studio_canvas(W, H, orb1_rgb=(255, 185, 72), orb2_rgb=(60, 75, 120), dot_grid=False, seed=seed)
        gold = (255, 202, 88)
        ov_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dbg = ImageDraw.Draw(ov_bg)
        dbg.line([(CARD_X, 210), (CARD_X + CARD_W, 210)], fill=(*gold, 130), width=2)
        dbg.rounded_rectangle([CARD_X, CTA_Y1, CARD_X + CARD_W, CTA_Y2], radius=41, fill=(22, 30, 52, 244), outline=(*gold, 238), width=3)
        f_cta = fit_font(dbg, cta_up, "ui_bold", 24, CARD_W - 48, min_size=17)
        _draw_centered_box_text(dbg, CARD_CX, (CTA_Y1 + CTA_Y2) // 2, cta_up, f_cta, (*gold, 255))
        bg_pil.alpha_composite(ov_bg)
        accent_bgr = (88, 202, 255)
        track_bgr = (52, 58, 76)
        pad_c = 0

    bg_bgr = np.asarray(bg_pil.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()

    # Pre-cache static header counter sprites (01 / 03 .. 03 / 03) + 3-2-1 countdown digit badges!
    hdr_sprites = []
    f_hdr_m = font("mono", 23)
    for si in range(3):
        im_h = Image.new("RGBA", (CARD_W, 44), (0, 0, 0, 0))
        dh = ImageDraw.Draw(im_h)
        if theme == "magazine":
            c_txt = f"0{si + 1} / 03"
            cbb = dh.textbbox((0, 0), c_txt, font=f_hdr_m)
            dh.text((CARD_W - (cbb[2] - cbb[0]), 6), c_txt, font=f_hdr_m, fill=(118, 110, 102, 255))
        else:
            _draw_centered_box_text(dh, CARD_W // 2, 20, f"0{si + 1} / 03   •   {hdr_tag}", f_hdr_m, (255, 202, 88, 240))
        hdr_sprites.append(_pil_to_premul(im_h))
    cd_sprites = make_cd_digit_sprites(theme)

    from vps_codec import get_vcodec_args
    raw_mp4 = WORK_DIR / f"eng_{theme}_ep{ep}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        *get_vcodec_args(),
        "-pix_fmt", "yuv420p",
        str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    print(f"[Daily English PRO v3 | {theme.upper()} | {voice_key.upper()}] Rendering 60 FPS Ep #{ep} ({total_dur:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i / float(FPS)
            cd = card_data[-1]
            for c_item in card_data:
                if t_sec < c_item["t_global_start"] + c_item["dur"]:
                    cd = c_item
                    break
            lt = t_sec - cd["t_global_start"]
            idx = cd["idx"]

            card_out = 1.0
            if idx < len(card_data) - 1 and lt > cd["dur"] - 0.25:
                card_out = max(0.0, (cd["dur"] - lt) / 0.25)

            p1 = ease_out_cubic(lt / 0.34) * card_out
            p2 = ease_out_cubic((lt - cd["t_reveal"]) / 0.36) * card_out if lt >= cd["t_reveal"] else 0.0
            p3 = ease_out_cubic((lt - cd["t_ex_card"]) / 0.36) * card_out if lt >= cd["t_ex_card"] else 0.0

            frame = bg_bgr.copy()
            amp_env = float(env_per_frame[f_i])

            # 1) Segmented Top Progress Bar (y=142..150) + Header Counter
            seg_w = (CARD_W - 20) / 3.0
            for si in range(3):
                sx1 = int(CARD_X + si * (seg_w + 10))
                sx2 = int(sx1 + seg_w)
                cv2.rectangle(frame, (sx1, 142), (sx2, 150), track_bgr, -1)
                if si < idx:
                    cv2.rectangle(frame, (sx1, 142), (sx2, 150), accent_bgr, -1)
                elif si == idx:
                    frac_s = max(0.03, min(1.0, lt / cd["dur"]))
                    cv2.rectangle(frame, (sx1, 142), (int(sx1 + seg_w * frac_s), 150), accent_bgr, -1)
            _blit_premul(frame, hdr_sprites[idx], CARD_X, 166, 1.0)

            # 2) Card 1 (English Phrase + Live Audio Waveform)
            y1_off = int((1.0 - p1) * 24)
            _blit_premul(frame, cd["layers"]["l1"], CARD_X - pad_c, CARD1_Y - pad_c + y1_off, p1)
            if p1 > 0.25:
                sx_w = CARD_CX - (22 * 7 + 21 * 9) // 2
                wy = CARD1_Y + 286 + y1_off
                for bi in range(22):
                    cd_b = abs(bi - 10.5) / 11.0
                    wave_v = 0.20 + 0.80 * abs(math.sin(t_sec * 12.0 + bi * 0.55)) * (0.25 + 0.88 * amp_env)
                    amp = (1.0 - 0.50 * cd_b) * wave_v
                    bh = int(6 + amp * 34)
                    bx0 = sx_w + bi * 16
                    cv2.rectangle(frame, (bx0, wy - bh // 2), (bx0 + 7, wy + bh // 2), accent_bgr, -1)

            # 3) Card 2: Interactive 3.0s Blank-Letter Quiz Hint -> Smooth Swap to Meaning Reveal Card!
            if p2 < 0.85:
                q_alpha = p1 * max(0.0, 1.0 - p2 * 1.45)
                _blit_premul(frame, cd["layers"]["lq"], CARD_X - pad_c, CARD2_Y - pad_c + y1_off, q_alpha)
                if q_alpha > 0.25:
                    # True 3.0s countdown starts AFTER English phrase finishes speaking!
                    if lt < cd["t_tick0"]:
                        rem = 1.0
                        digit_show = 3
                    else:
                        cd_el = lt - cd["t_tick0"]
                        rem = max(0.0, min(1.0, (countdown_dur - cd_el) / countdown_dur))
                        digit_show = max(1, min(3, int(math.ceil(countdown_dur - cd_el))))
                    bx1, bx2 = CARD_X + 124, CARD_X + CARD_W - 64
                    by_c = CARD2_Y + 266 + y1_off
                    cv2.rectangle(frame, (bx1, by_c - 8), (bx2, by_c + 8), track_bgr, -1)
                    fill_x = int(bx1 + (bx2 - bx1) * rem)
                    if fill_x > bx1:
                        cv2.rectangle(frame, (bx1, by_c - 8), (fill_x, by_c + 8), accent_bgr, -1)
                    # Crisp circular 3 / 2 / 1 badge right to the left of the countdown bar!
                    _blit_premul(frame, cd_sprites[digit_show], CARD_X + 44, by_c - 33, q_alpha)

            if p2 > 0.01:
                y2_off = int((1.0 - p2) * 26)
                _blit_premul(frame, cd["layers"]["l2"], CARD_X - pad_c, CARD2_Y - pad_c + y2_off, p2)

            # 4) Card 3: Bilingual Example Bubble with Highlighted Idiom!
            if p3 > 0.01:
                y3_off = int((1.0 - p3) * 26)
                _blit_premul(frame, cd["layers"]["l3"], CARD_X - pad_c, CARD3_Y - pad_c + y3_off, p3)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    wav_path = WORK_DIR / f"eng_{theme}_ep{ep}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(master_i16.tobytes())

    out_mp4 = OUTPUT_DIR / f"daily_english_{cat_key}_{theme}_{voice_key}_ep{ep:02d}_{ts}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(raw_mp4), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total_dur:.2f}",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    first_phr = items[0]["phrase"]
    phr_list = " · ".join(x["phrase"] for x in items)
    dyn_title = f"İngilizce'de '{first_phr}' Ne Demek? (3/3 Test) #shorts"[:96]
    dyn_caption = (
        f"Bugünün 3 kalıbı: {phr_list}\n"
        f"Kaç tanesini bildin? Lazım olur diye kaydetmeyi unutma!\n\n"
        f"#shorts #ingilizce #ingilizceöğreniyorum #ingilizcekelimeler #ingilizcedersi"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "category": cat_key, "theme": theme, "voice": voice_key}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Daily English PRO v3 | {theme.upper()} | {voice_key.upper()}] DONE ({total_dur:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
