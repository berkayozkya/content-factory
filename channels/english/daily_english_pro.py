"""
PRO Daily English Flashcards Engine (content-factory/channels/english/daily_english_pro.py)
Supports locked-in PRO Brand Themes for Turkish Audience:
  - 'magazine' (Theme B: Warm Magazine Light — Cream paper, Playfair Serif, terracotta & sage cards, live voice waveform)
  - 'cinema'   (Theme D: Cinema Minimal — Deep obsidian-gold movie typography, zero boxes, serene pacing)
  - 'random'   (Randomly chooses between Theme B & Theme D for automated daily variety!)
Dual Neural TTS (en-US + tr-TR via edge-tts) | 60 FPS | Live Audio Waveform | Smooth Transitions | Zero cv2.putText
"""
import argparse
import asyncio
import datetime
import hashlib
import json
import math
import random
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Tuple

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


# ---------------------------------------------------------------------------
# Helpers: Smooth Easing, Paper Canvas, Soft Cards, TTS & SFX
# ---------------------------------------------------------------------------

def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def make_paper_canvas(base_rgb=(248, 245, 238), grain=1.9, seed=32) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.full((H, W, 3), base_rgb, dtype=np.float32)
    arr += rng.normal(0.0, grain, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def make_soft_card_sprite(w: int, h: int, radius=34, fill=(255, 254, 250), border=(226, 219, 208), shadow_a=26) -> Image.Image:
    """Pre-renders a soft-shadowed light card with padding so per-frame sliding/fading is super fast."""
    pad = 36
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 10, pad + w, pad + h + 10], radius=radius, fill=(20, 18, 15, shadow_a))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    im.alpha_composite(sh)
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([pad, pad, pad + w, pad + h], radius=radius, fill=(*fill, 255), outline=(*border, 255), width=2)
    im.alpha_composite(ov)
    return im


def blend_layer_alpha(canvas: Image.Image, layer: Image.Image, dest: Tuple[int, int], alpha: float) -> None:
    if alpha <= 0.01:
        return
    if alpha >= 0.99:
        canvas.alpha_composite(layer, dest=dest)
        return
    tmp = layer.copy()
    a = tmp.split()[3].point(lambda px: int(px * alpha))
    tmp.putalpha(a)
    canvas.alpha_composite(tmp, dest=dest)


def tts_cache_path(text: str, voice: str) -> Path:
    h = hashlib.md5(f"{voice}|{text}".encode("utf-8")).hexdigest()[:12]
    return TTS_CACHE / f"{voice}_{h}.wav"


async def _gen_edge_tts(text: str, voice: str, mp3_out: Path, rate: str = "+2%", pitch: str = "+0Hz") -> None:
    import edge_tts
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(mp3_out))


def ensure_tts_wav(text: str, voice: str, is_tr: bool = False) -> Path:
    # Include studio-v3 tag in cache hash so upgraded expressive intonation never collides with old cache!
    h = hashlib.md5(f"v3|{voice}|{text}".encode("utf-8")).hexdigest()[:12]
    wav_p = TTS_CACHE / f"v3_{voice}_{h}.wav"
    if wav_p.exists() and wav_p.stat().st_size > 2000:
        return wav_p
    mp3_p = wav_p.with_suffix(".mp3")

    if is_tr:
        candidates = [voice, "en-US-BrianMultilingualNeural", "en-US-AvaMultilingualNeural", "tr-TR-EmelNeural"]
    else:
        candidates = [voice, "en-US-BrianMultilingualNeural", "en-US-AvaMultilingualNeural", "en-US-GuyNeural"]
    seen = set()
    candidates = [c for c in candidates if not (c in seen or seen.add(c))]

    # Lively natural podcast cadence (+2% speed, gentle natural lift for expressive intonation!)
    rate = "+2%" if is_tr else "+0%"
    pitch = "+1Hz" if is_tr else "+0Hz"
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

    # Warm studio-mic EQ + clean silence trimming (podcast-grade warmth & crisp clarity!)
    af = (
        "highpass=f=85,equalizer=f=210:width_type=o:width=1.4:g=2.2,"
        "equalizer=f=3200:width_type=o:width=1.5:g=-1.0,treble=f=7500:g=-1.2,"
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB,"
        "areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-42dB,areverse"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(mp3_p),
            "-af", af,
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
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return arr


def synth_tick_sfx() -> np.ndarray:
    dur = 0.065
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    return np.sin(2 * np.pi * 880.0 * t) * (1.0 - np.exp(-t * 450.0)) * np.exp(-t * 58.0) * 0.30


def synth_reveal_chime() -> np.ndarray:
    dur = 0.52
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 260.0)) * np.exp(-t * 7.2)
    return (
        0.55 * np.sin(2 * np.pi * 523.25 * t)
        + 0.32 * np.sin(2 * np.pi * 659.25 * t)
        + 0.22 * np.sin(2 * np.pi * 783.99 * t)
    ) * env * 0.42


def synth_warm_bed(duration: float, seed: int) -> np.ndarray:
    n = int((duration + 0.5) * SR)
    t = np.linspace(0, duration + 0.5, n, endpoint=False)
    chords = [
        (130.81, 196.00, 261.63, 329.63),
        (110.00, 164.81, 220.00, 261.63),
        (87.31,  130.81, 174.61, 220.00),
        (98.00,  146.83, 196.00, 246.94),
    ]
    out = np.zeros(n, dtype=np.float64)
    for ci in range(int(math.ceil(duration / 4.5))):
        s0 = int(ci * 4.5 * SR)
        s1 = min(n, int((ci + 1) * 4.5 * SR))
        if s0 >= n:
            break
        ts = t[s0:s1]
        ch = chords[(ci + seed) % len(chords)]
        seg = sum(w * np.sin(2 * np.pi * f * ts) for w, f in zip((0.36, 0.24, 0.20, 0.14), ch))
        fade = np.ones(s1 - s0)
        fl = min(int(0.15 * SR), (s1 - s0) // 4)
        fade[:fl] = np.linspace(0, 1, fl)
        fade[-fl:] = np.linspace(1, 0, fl)
        out[s0:s1] += seg * fade * 0.085
    return out


# ---------------------------------------------------------------------------
# Pre-render Static Card Layers for Ultra-Crisp & Fast 60 FPS Animation
# ---------------------------------------------------------------------------

def fit_font(draw: ImageDraw.ImageDraw, text: str, family: str, max_size: int, max_w: int) -> object:
    sz = max_size
    while sz >= 26:
        f = font(family, sz)
        bb = draw.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 4
    return font(family, 26)


def build_card_layers_magazine(item: dict) -> Dict[str, Image.Image]:
    """Builds Theme B (Warm Magazine Light) 3 crisp pre-rendered card layers."""
    ink = (28, 25, 23)
    muted = (120, 113, 106)
    terra = (196, 82, 54)
    sage = (34, 122, 92)
    cw = W - 144  # 936

    # Layer 1: Hero Idiom Card (without dynamic waveform — waveform drawn live!)
    l1 = make_soft_card_sprite(cw, 500, radius=34, fill=(255, 254, 250), border=(226, 219, 208))
    d1 = ImageDraw.Draw(l1)
    pad = 36
    cx = pad + cw // 2
    draw_centered_text(d1, cx, pad + 54, item.get("badge", "GÜNÜN DEYİMİ"), font("mono", 23), (*terra, 255))
    f_phr = fit_font(d1, item["phrase"], "serif", 102, cw - 70)
    draw_centered_text(d1, cx, pad + 132, item["phrase"], f_phr, (*ink, 255))
    # Phonetic pill
    ptxt = item["phonetic"]
    pbb = d1.textbbox((0, 0), ptxt, font=font("mono", 27))
    pw = max(320, (pbb[2] - pbb[0]) + 64)
    d1.rounded_rectangle([cx - pw // 2, pad + 282, cx + pw // 2, pad + 342], radius=30, fill=(242, 237, 228, 255))
    draw_centered_text(d1, cx, pad + 294, ptxt, font("mono", 27), (*muted, 255))

    # Layer 2: Sage Meaning Reveal Card
    l2 = make_soft_card_sprite(cw, 380, radius=34, fill=(234, 245, 240), border=(184, 218, 204))
    d2 = ImageDraw.Draw(l2)
    draw_centered_text(d2, cx, pad + 56, item["trap"], font("ui_bold", 26), (*terra, 255))
    f_m = fit_font(d2, item["meaning"], "serif", 76, cw - 70)
    draw_centered_text(d2, cx, pad + 134, item["meaning"], f_m, (*sage, 255))
    f_s = fit_font(d2, item["sub"], "ui_semi", 34, cw - 80)
    draw_centered_text(d2, cx, pad + 252, item["sub"], f_s, (*ink, 230))

    # Layer 3: Warm Example Card
    l3 = make_soft_card_sprite(cw, 380, radius=34, fill=(255, 254, 250), border=(226, 219, 208))
    d3 = ImageDraw.Draw(l3)
    draw_centered_text(d3, cx, pad + 50, "ÖRNEK CÜMLE", font("mono", 22), (*muted, 255))
    l1_txt = item["example_en_l1"].strip()
    if l1_txt in ("", '"'):
        full_ex = f'"{item["example_en_full"]}"'
        f_full = fit_font(d3, full_ex, "serif", 50, cw - 80)
        draw_centered_text(d3, cx, pad + 144, full_ex, f_full, (*terra, 255))
    else:
        f_e1 = fit_font(d3, item["example_en_l1"], "ui_bold", 39, cw - 80)
        f_e2 = fit_font(d3, item["example_en_l2"], "serif", 50, cw - 80)
        draw_centered_text(d3, cx, pad + 114, item["example_en_l1"], f_e1, (*ink, 255))
        draw_centered_text(d3, cx, pad + 178, item["example_en_l2"], f_e2, (*terra, 255))
    d3.line([(pad + 170, pad + 266), (pad + cw - 170, pad + 266)], fill=(*ink, 28), width=2)
    f_tr = fit_font(d3, item["example_tr"], "ui", 31, cw - 80)
    draw_centered_text(d3, cx, pad + 292, item["example_tr"], f_tr, (*muted, 255))

    return {"l1": l1, "l2": l2, "l3": l3}


def build_card_layers_cinema(item: dict) -> Dict[str, Image.Image]:
    """Builds Theme D (Cinema Minimal) 3 ultra-clean frameless typography layers."""
    gold = (255, 202, 88)
    cream = (248, 245, 238)
    muted = (150, 154, 168)
    coral = (255, 108, 122)

    # Layer 1: Hero Serif Idiom + Phonetic (y=410..700)
    l1 = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    phr_txt = item["phrase"] + "."
    f_phr = fit_font(d1, phr_txt, "serif", 108, W - 140)
    draw_centered_text(d1, W // 2, 36, phr_txt, f_phr, (*cream, 255))
    draw_centered_text(d1, W // 2, 186, item["phonetic"], font("mono", 30), (*muted, 235))

    # Layer 2: Gold Rule + Trap + Giant Gold Meaning (y=775..1140)
    l2 = Image.new("RGBA", (W, 380), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(l2)
    d2.line([(200, 20), (W - 200, 20)], fill=(255, 255, 255, 36), width=2)
    d2.line([(450, 20), (W - 450, 20)], fill=(*gold, 225), width=4)
    draw_centered_text(d2, W // 2, 92, item["trap"].rstrip("!"), font("mono", 24), (*coral, 235))
    m_raw = item["meaning"]
    m_txt = m_raw if m_raw.endswith(("!", ".", "?")) else m_raw + "."
    f_m = fit_font(d2, m_txt, "display", 80, W - 140)
    draw_centered_text(d2, W // 2, 160, m_txt, f_m, (*gold, 255))
    s_raw = item["sub"]
    s_txt = s_raw if s_raw.endswith(("!", ".", "?")) else s_raw + "."
    f_s = fit_font(d2, s_txt, "ui", 33, W - 160)
    draw_centered_text(d2, W // 2, 276, s_txt, f_s, (*cream, 215))

    # Layer 3: Subtle Cinematic Subtitle Block (y=1240..1520)
    l3 = Image.new("RGBA", (W, 290), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(l3)
    d3.line([(360, 14), (W - 360, 14)], fill=(255, 255, 255, 32), width=2)
    en_q = f'"{item["example_en_full"]}"'
    f_en = fit_font(d3, en_q, "ui_semi", 36, W - 140)
    draw_centered_text(d3, W // 2, 76, en_q, f_en, (*cream, 248))
    f_tr = fit_font(d3, item["example_tr"], "ui", 32, W - 160)
    draw_centered_text(d3, W // 2, 152, item["example_tr"], f_tr, (*muted, 238))

    return {"l1": l1, "l2": l2, "l3": l3}


def select_episode_items(ep_num: int, category: str = "auto", count: int = 3) -> Tuple[str, List[dict]]:
    cat_keys = list(CATEGORIES.keys())
    if category not in CATEGORIES:
        # Rotate cleanly across all 4 categories each episode!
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


# Bilingual HD Multilingual Hosts (same host speaks BOTH native English & warm natural Turkish!)
HOST_VOICE_MAP = {
    "brian": "en-US-BrianMultilingualNeural",      # Warm Male HD Multilingual Host
    "ava": "en-US-AvaMultilingualNeural",          # Warm Female HD Multilingual Host
    "andrew": "en-US-AndrewMultilingualNeural",    # Alternate Male HD Multilingual Host
    "emma": "en-US-EmmaMultilingualNeural",        # Alternate Female HD Multilingual Host
}


def prepare_tts_for_items(items: List[dict], voice_key: str = "brian") -> List[dict]:
    """Ensures all 3 warm studio-EQ TTS WAVs per item (EN phrase, TR meaning, EN example) are cached."""
    host_voice = HOST_VOICE_MAP.get(voice_key, "en-US-BrianMultilingualNeural")
    prepared = []
    for item in items:
        w_phr = ensure_tts_wav(item["phrase"], host_voice, is_tr=False)
        w_tr = ensure_tts_wav(item["tts_tr"], host_voice, is_tr=True)
        w_ex = ensure_tts_wav(item["example_en_full"], host_voice, is_tr=False)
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
    parser.add_argument("--voice", "--voice-tr", dest="voice", choices=list(HOST_VOICE_MAP.keys()) + ["random", "auto"], default="auto")
    parser.add_argument("--ep", type=int, default=0, help="Optional explicit episode index (1-based)")
    parser.add_argument("--prepare-audio-only", action="store_true", help="Only download/cache TTS WAVs then exit")
    args = parser.parse_args()

    ep = args.ep if args.ep > 0 else peek_next_episode()
    cat_req = random.choice(list(CATEGORIES.keys())) if args.category == "random" else args.category
    cat_key, items = select_episode_items(ep, category=cat_req, count=3)
    cat_meta = CATEGORIES[cat_key]

    # Alternate cleanly between Male (brian) and Female (ava) HD Multilingual hosts in auto mode!
    if args.voice == "auto":
        voice_key = "brian" if ep % 2 == 1 else "ava"
    elif args.voice == "random":
        voice_key = random.choice(["brian", "ava"])
    else:
        voice_key = args.voice

    if args.prepare_audio_only:
        print(f"[Daily English PRO] Pre-caching HD Multilingual TTS ({voice_key}) for Ep #{ep} ({cat_key})...")
        prepare_tts_for_items(items, voice_key=voice_key)
        print(f"[Daily English PRO] Audio cache ready for Ep #{ep} ({[x['id'] for x in items]})")
        return

    theme = args.theme if args.theme in ("magazine", "cinema") else random.choice(["magazine", "cinema"])
    commit_episode(ep)
    seed = ep * 521 + (11 if theme == "magazine" else 29)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Load cached WAV audio clips and build exact per-card timeline
    card_data = []
    t_cursor = 0.0
    for idx, entry in enumerate(prepare_tts_for_items(items, voice_key=voice_key)):
        a_phr = read_wav_float(entry["phr_wav"])
        a_tr = read_wav_float(entry["tr_wav"])
        a_ex = read_wav_float(entry["ex_wav"])
        d_phr = len(a_phr) / SR
        d_tr = len(a_tr) / SR
        d_ex = len(a_ex) / SR

        # Card internal timeline:
        # 0.25s: English phrase spoken + waveform alive
        # +1.05s: 3 crisp countdown ticks ("guess it!")
        # reveal_t: Chime + Turkish reveal card slides in + TR voice speaks
        # ex_t: Example sentence slides in + EN voice speaks
        # +0.70s breathing hold before next card
        t_phr_start = 0.25
        t_tick0 = t_phr_start + d_phr + 0.18
        t_reveal = t_tick0 + 1.05
        t_tr_start = t_reveal + 0.12
        t_ex_card = t_tr_start + d_tr + 0.30
        t_ex_start = t_ex_card + 0.15
        card_dur = t_ex_start + d_ex + 0.72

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

    # Build full master audio track first so live waveform reads real exact voice energy!
    n_samp = int((total_dur + 0.5) * SR)
    voice_bus = np.zeros(n_samp, dtype=np.float64)
    sfx_bus = np.zeros(n_samp, dtype=np.float64)
    tick_clip = synth_tick_sfx()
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
            mix(sfx_bus, tick_clip, g0 + cd["t_tick0"] + k * 0.32, 0.85)
        mix(sfx_bus, chime_clip, g0 + cd["t_reveal"], 0.90)
        mix(voice_bus, cd["a_tr"], g0 + cd["t_tr_start"], 0.96)
        mix(voice_bus, cd["a_ex"], g0 + cd["t_ex_start"], 0.96)

    bed_bus = synth_warm_bed(total_dur, seed=seed)
    master = voice_bus * 0.92 + sfx_bus * 0.85 + bed_bus[:n_samp]
    peak = float(np.max(np.abs(master))) + 1e-9
    master_i16 = np.clip((master / peak) * 0.90 * 32767.0, -32768, 32767).astype(np.int16)

    # Pre-compute per-frame voice amplitude envelope (0..1) for live audio waveform!
    win = int(SR / FPS)
    env_per_frame = np.zeros(n_frames, dtype=np.float32)
    for fi in range(n_frames):
        s0 = fi * win
        s1 = min(len(voice_bus), s0 + win * 2)
        if s1 > s0:
            rms = float(np.sqrt(np.mean(voice_bus[s0:s1] ** 2)))
            env_per_frame[fi] = min(1.0, rms * 5.2)

    # Base backdrop (Theme B warm paper or Theme D obsidian-gold cinema)
    if theme == "magazine":
        bg_pil = make_paper_canvas((248, 245, 238), grain=1.9, seed=seed)
        ink = (28, 25, 23)
        muted = (120, 113, 106)
        terra = (196, 82, 54)
        ov_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dbg = ImageDraw.Draw(ov_bg)
        dbg.text((76, 98), cat_meta["header_tag"], font=font("mono", 24), fill=(*terra, 255))
        dbg.line([(76, 144), (W - 76, 144)], fill=(*ink, 35), width=2)
        draw_centered_text(dbg, W // 2, 1690, cat_meta["cta"].upper(), font("mono", 23), (*ink, 210))
        bg_pil.alpha_composite(ov_bg)
    else:
        bg_pil = make_studio_canvas(W, H, orb1_rgb=(255, 185, 72), orb2_rgb=(60, 75, 120), dot_grid=False, seed=seed)
        gold = (255, 202, 88)
        ov_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dbg = ImageDraw.Draw(ov_bg)
        dbg.line([(460, 224), (W - 460, 224)], fill=(*gold, 130), width=2)
        draw_centered_text(dbg, W // 2, 1720, cat_meta["cta"].upper(), font("mono", 22), (*gold, 215))
        bg_pil.alpha_composite(ov_bg)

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

    f_hdr_mono = font("mono", 24)
    print(f"[Daily English PRO | {theme.upper()}] Rendering 60 FPS Episode #{ep} ({total_dur:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i / float(FPS)
            # Find active card
            cd = card_data[-1]
            for c_item in card_data:
                if t_sec < c_item["t_global_start"] + c_item["dur"]:
                    cd = c_item
                    break
            lt = t_sec - cd["t_global_start"]
            idx = cd["idx"]

            # Smooth card-out fade during final 0.25s of cards 1 & 2
            card_out = 1.0
            if idx < len(card_data) - 1 and lt > cd["dur"] - 0.25:
                card_out = max(0.0, (cd["dur"] - lt) / 0.25)

            # Individual section slide+fade progress
            p1 = ease_out_cubic(lt / 0.38) * card_out
            p2 = ease_out_cubic((lt - cd["t_reveal"]) / 0.40) * card_out if lt >= cd["t_reveal"] else 0.0
            p3 = ease_out_cubic((lt - cd["t_ex_card"]) / 0.40) * card_out if lt >= cd["t_ex_card"] else 0.0

            canvas = bg_pil.copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            amp_env = float(env_per_frame[f_i])

            if theme == "magazine":
                terra = (196, 82, 54)
                muted = (120, 113, 106)

                # Top progress counter + slim segmented hairline bar
                c_txt = f"0{idx + 1} / 03"
                cbb = d.textbbox((0, 0), c_txt, font=f_hdr_mono)
                d.text((W - 76 - (cbb[2] - cbb[0]), 98), c_txt, font=f_hdr_mono, fill=(*muted, 255))

                seg_w = (W - 152 - 20) / 3.0
                for si in range(3):
                    sx1 = int(76 + si * (seg_w + 10))
                    sx2 = int(sx1 + seg_w)
                    d.rounded_rectangle([sx1, 66, sx2, 72], radius=3, fill=(28, 25, 23, 28))
                    if si < idx:
                        d.rounded_rectangle([sx1, 66, sx2, 72], radius=3, fill=(*terra, 240))
                    elif si == idx:
                        frac_s = max(0.03, min(1.0, lt / cd["dur"]))
                        d.rounded_rectangle([sx1, 66, int(sx1 + seg_w * frac_s), 72], radius=3, fill=(*terra, 240))

                canvas.alpha_composite(ov)

                # Composite 3 editorial cards with gentle upward settle
                pad = 36
                y1_off = int((1.0 - p1) * 28)
                blend_layer_alpha(canvas, cd["layers"]["l1"], (72 - pad, 210 - pad + y1_off), p1)

                # Live animated waveform inside Card 1
                if p1 > 0.25:
                    ov_w = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    dw = ImageDraw.Draw(ov_w)
                    sx_w = (W - (24 * 8 + 23 * 10)) // 2
                    wy = 632 + y1_off
                    for bi in range(24):
                        cd_b = abs(bi - 11.5) / 12.0
                        wave_v = 0.22 + 0.78 * abs(math.sin(t_sec * 11.5 + bi * 0.55)) * (0.28 + 0.85 * amp_env)
                        amp = (1.0 - 0.52 * cd_b) * wave_v
                        bh = int(8 + amp * 52)
                        dw.rounded_rectangle(
                            [sx_w + bi * 18, wy - bh // 2, sx_w + bi * 18 + 8, wy + bh // 2],
                            radius=4,
                            fill=(*terra, int((105 + 145 * amp) * p1)),
                        )
                    canvas.alpha_composite(ov_w)

                if p2 > 0.01:
                    y2_off = int((1.0 - p2) * 32)
                    blend_layer_alpha(canvas, cd["layers"]["l2"], (72 - pad, 765 - pad + y2_off), p2)
                if p3 > 0.01:
                    y3_off = int((1.0 - p3) * 32)
                    blend_layer_alpha(canvas, cd["layers"]["l3"], (72 - pad, 1200 - pad + y3_off), p3)

            else:
                gold = (255, 202, 88)
                draw_centered_text(d, W // 2, 170, f"0{idx + 1}  /  {cat_meta['header_tag']}", f_hdr_mono, (*gold, 225))
                # Minimal hairline progress indicator at top edge
                prog = min(1.0, t_sec / max(0.1, total_dur))
                d.line([(200, 118), (W - 200, 118)], fill=(255, 255, 255, 24), width=3)
                d.line([(200, 118), (int(200 + (W - 400) * prog), 118)], fill=(*gold, 225), width=3)

                # Subtle live voice pulse dots under phonetic
                if p1 > 0.25:
                    sx_w = (W - (20 * 6 + 19 * 12)) // 2
                    wy = 716 + int((1.0 - p1) * 24)
                    for bi in range(20):
                        cd_b = abs(bi - 9.5) / 10.0
                        wave_v = 0.18 + 0.82 * abs(math.sin(t_sec * 11.0 + bi * 0.6)) * (0.25 + 0.85 * amp_env)
                        amp = (1.0 - 0.55 * cd_b) * wave_v
                        bh = int(6 + amp * 34)
                        d.rounded_rectangle(
                            [sx_w + bi * 18, wy - bh // 2, sx_w + bi * 18 + 6, wy + bh // 2],
                            radius=3,
                            fill=(*gold, int((75 + 165 * amp) * p1)),
                        )
                canvas.alpha_composite(ov)

                y1_off = int((1.0 - p1) * 24)
                blend_layer_alpha(canvas, cd["layers"]["l1"], (0, 434 + y1_off), p1)
                if p2 > 0.01:
                    y2_off = int((1.0 - p2) * 26)
                    blend_layer_alpha(canvas, cd["layers"]["l2"], (0, 770 + y2_off), p2)
                if p3 > 0.01:
                    y3_off = int((1.0 - p3) * 26)
                    blend_layer_alpha(canvas, cd["layers"]["l3"], (0, 1236 + y3_off), p3)

            bgr = np.asarray(canvas.convert("RGB"), dtype=np.uint8)[:, :, ::-1]
            proc.stdin.write(bgr.tobytes())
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
    print(f"[Daily English PRO | {theme.upper()}] DONE ({total_dur:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
