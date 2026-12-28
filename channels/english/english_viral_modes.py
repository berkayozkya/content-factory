"""
Viral English Alt-Formats Engine v2 for 30 Saniye İngilizce (7.36M iMessage Bubbles + 1.27M 6s Cheat-Sheet!)
(content-factory/channels/english/english_viral_modes.py)

v2 Upgrades:
  1. iMessage Mode: Dual-Native Bilingual Voices (Ahmet/Emel TR gray bubble + Brian/Ava EN blue bubble — ZERO accent bugs!)
  2. iMessage Mode: 1.30s interactive '...' typing pause with gentle iOS key-tap SFX (~16-19s crisp pace!)
  3. Spiral Cheat-Sheet (6.0s): ZERO progress bar (invisible loop!), cozy 100 BPM Lo-Fi Rhodes study beat,
     gentle highlighter sweep across all 10 rows (100% readable from t=0), true Turkish title casing!
  4. ~4x faster 60 FPS rendering via pre-baked NumPy backdrops & pre-multiplied sprites!
"""
import argparse
import datetime
import json
import math
import subprocess
import sys
import wave
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))
if str(CHANNEL_DIR) not in sys.path:
    sys.path.insert(0, str(CHANNEL_DIR))

from daily_english_pro import (
    HOST_VOICE_PAIRS,
    OUTPUT_DIR,
    SR,
    WORK_DIR,
    _blit_premul,
    _draw_centered_box_text,
    _pil_to_premul,
    commit_episode,
    ensure_tts_wav,
    make_paper_canvas,
    peek_next_episode,
    read_wav_float,
    select_episode_items,
    synth_reveal_chime,
    tr_upper,
)
from cheatsheet_bank import CHEATSHEET_PAGES, LEVEL_COLORS
from idioms_bank import CATEGORIES, IDIOMS_BANK
from imessage_bank import IMESSAGE_PACKS
from pro_ui import draw_centered_text, font
from vps_codec import get_vcodec_args

FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
W, H, FPS = 1080, 1920, 60


def _tr_lower(s: str) -> str:
    return str(s).replace("İ", "i").replace("I", "ı").lower()


def _tr_title(s: str) -> str:
    words = []
    for w in str(s).split():
        lw = _tr_lower(w)
        if not lw:
            continue
        words.append(tr_upper(lw[0]) + lw[1:])
    return " ".join(words)


def _circle_flag(iso2: str, diam: int = 52) -> Image.Image:
    p = FLAGS_DIR / f"{iso2}.png"
    if p.exists():
        im = Image.open(p).convert("RGB")
        sw, sh = im.size
        s = min(sw, sh)
        im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((diam, diam), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        raise FileNotFoundError(f"Missing required flag PNG: {p}")
    mask = Image.new("L", (diam, diam), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, diam - 1, diam - 1], fill=255)
    im.putalpha(mask)
    rim = Image.new("RGBA", (diam + 6, diam + 6), (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse([0, 0, diam + 5, diam + 5], outline=(255, 255, 255, 240), width=3)
    rim.alpha_composite(im, dest=(3, 3))
    return rim


def _synth_pop_bubble() -> np.ndarray:
    dur = 0.085
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f = 420.0 + 540.0 * (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (1.0 - np.exp(-t * 380.0)) * np.exp(-t * 36.0) * 0.40


def _synth_key_tap(pitch_mult: float = 1.0) -> np.ndarray:
    """Gentle tactile iPhone keyboard tap click during the 1.3s '...' typing pause."""
    dur = 0.032
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f0 = 1350.0 * pitch_mult
    sig = (0.65 * np.sin(2 * np.pi * f0 * t) + 0.35 * np.sin(2 * np.pi * (f0 * 1.7) * t)) * (1.0 - np.exp(-t * 900.0)) * np.exp(-t * 150.0)
    return sig * 0.14


def synth_lofi_study_loop(duration: float, seed: int, vocal_duck: bool = False) -> np.ndarray:
    """
    Cozy modern 100 BPM Lo-Fi Rhodes Electric Piano + gentle study beat!
    Cleanly replaces the dull sine hum on both iMessage (ducked gently under speech) and 6s Spiral Notebook!
    """
    n = int((duration + 0.65) * SR)
    out = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(seed + 41)

    beat_sec = 0.60  # 100 BPM cozy study groove (6.0s = 10 exact beats!)
    # Warm airy Jazzy Lo-Fi progression voiced cleanly >= 220 Hz (ZERO sub-bass hum!):
    chords = [
        (261.63, 329.63, 349.23, 440.00),  # Fmaj7
        (246.94, 293.66, 329.63, 392.00),  # Em7
        (220.00, 261.63, 293.66, 349.23),  # Dm7
        (261.63, 293.66, 329.63, 392.00),  # Cmaj9
    ]
    bar_len = beat_sec * 2.5 if duration <= 6.5 else beat_sec * 4.0

    # 1) Warm Rhodes electric piano chords with gentle bell attack & subtle tremolo
    t_all = np.linspace(0, n / SR, n, endpoint=False)
    trem = 0.88 + 0.12 * np.sin(2 * np.pi * 3.2 * t_all)
    for ci in range(int(math.ceil(duration / bar_len))):
        t0 = ci * bar_len
        s0 = int(t0 * SR)
        seg_n = min(n - s0, int((bar_len + 0.12) * SR))
        if seg_n <= 0:
            break
        ts = np.linspace(0, seg_n / SR, seg_n, endpoint=False)
        ch = chords[(ci + seed) % len(chords)]
        chord_sig = np.zeros(seg_n, dtype=np.float64)
        for ni, nf in enumerate(ch):
            # Soft strummed Rhodes tine + warm body
            d_off = ni * 0.022
            td = np.maximum(0.0, ts - d_off)
            m = ts >= d_off
            tine = 0.24 * np.sin(2 * np.pi * (nf * 2.0) * td) * np.exp(-td * 9.5)
            body = 0.76 * np.sin(2 * np.pi * nf * td)
            env = (1.0 - np.exp(-td * 110.0)) * np.exp(-td * 0.85)
            chord_sig += np.where(m, (body + tine) * env * 0.22, 0.0)
        fade = np.ones(seg_n)
        fl = min(int(0.06 * SR), seg_n // 5)
        fade[-fl:] = np.linspace(1.0, 0.0, fl)
        out[s0 : s0 + seg_n] += chord_sig * trem[s0 : s0 + seg_n] * fade

    # 2) Delicate Lo-Fi top pluck melody (Pentatonic C major / A minor ear-candy!)
    mel_notes = [523.25, 659.25, 587.33, 440.00, 523.25, 783.99, 659.25, 587.33]
    for bi in range(int(duration / (beat_sec * 0.5))):
        if bi % 2 == 1 and (bi % 4 != 3):
            continue
        t0 = bi * beat_sec * 0.5
        s0 = int(t0 * SR)
        mn = min(n - s0, int(0.32 * SR))
        if mn <= 0:
            break
        tm = np.linspace(0, mn / SR, mn, endpoint=False)
        mf = mel_notes[(bi + seed) % len(mel_notes)]
        pluck = (0.75 * np.sin(2 * np.pi * mf * tm) + 0.25 * np.sin(2 * np.pi * mf * 2.0 * tm)) * (1.0 - np.exp(-tm * 340.0)) * np.exp(-tm * 12.0)
        out[s0 : s0 + mn] += pluck * (0.055 if vocal_duck else 0.135)

    # 3) Soft cozy lo-fi kick + warm brush snare + gentle shaker
    for k in range(int(duration / (beat_sec * 0.5)) + 1):
        t0 = k * beat_sec * 0.5
        s0 = int(t0 * SR)
        if s0 >= n:
            break
        step4 = k % 4
        if step4 == 0:
            # Crisp light wooden rim pulse (clean mid frequency, ZERO 46Hz rumble!)
            kn = min(n - s0, int(0.048 * SR))
            tk = np.linspace(0, kn / SR, kn, endpoint=False)
            fk = 240.0 * np.exp(-tk * 52.0) + 165.0
            out[s0 : s0 + kn] += np.sin(2 * np.pi * np.cumsum(fk) / SR) * np.exp(-tk * 55.0) * (0.08 if vocal_duck else 0.16)
        elif step4 == 2:
            sn = min(n - s0, int(0.085 * SR))
            ts = np.linspace(0, sn / SR, sn, endpoint=False)
            brush = rng.normal(0.0, 1.0, sn) * np.exp(-ts * 46.0) * (0.05 if vocal_duck else 0.11)
            body_s = np.sin(2 * np.pi * 190.0 * ts) * np.exp(-ts * 42.0) * (0.04 if vocal_duck else 0.09)
            out[s0 : s0 + sn] += brush + body_s
        else:
            hn = min(n - s0, int(0.025 * SR))
            th = np.linspace(0, hn / SR, hn, endpoint=False)
            out[s0 : s0 + hn] += rng.normal(0.0, 1.0, hn) * np.exp(-th * 145.0) * (0.015 if vocal_duck else 0.036)

    # Smooth 35ms edge fades for seamless loop
    fl = min(int(0.035 * SR), n // 8)
    out[:fl] *= np.linspace(0.0, 1.0, fl)
    out[-fl:] *= np.linspace(1.0, 0.0, fl)

    if vocal_duck:
        return out * 0.18
    peak = float(np.max(np.abs(out))) + 1e-9
    return (out / peak) * 0.84


def _fit_cell(d: ImageDraw.ImageDraw, txt: str, role: str, max_sz: int, max_w: int, min_sz: int = 14):
    sz = max_sz
    f = font(role, sz)
    while sz > min_sz:
        bb = d.textbbox((0, 0), txt, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 1
        f = font(role, sz)
    return f


def render_imessage_mode(ep: int, voice_key: str) -> Path:
    """16-19s Pure iOS Light Mode 🇹🇷 vs 🇺🇸 4-pair iMessage Dialogue with Dual-Native Voices & 1.3s Typing Suspense!"""
    en_voice, tr_voice = HOST_VOICE_PAIRS.get(voice_key, HOST_VOICE_PAIRS["brian"])
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    n_curated = len(IMESSAGE_PACKS)
    if (ep - 1) % 3 != 2:
        pk = IMESSAGE_PACKS[(ep - 1) % n_curated]
        cat_key = pk["id"]
        cat_tag = tr_upper(pk["tag"])
        hook_title = tr_upper(pk["header"])
        raw_pairs = [{"meaning": tr, "phrase": en, "phonetic": ph} for tr, en, ph in pk["pairs"]]
    else:
        cat_key, raw_pairs = select_episode_items(ep, category="auto", count=4)
        cat_tag = tr_upper(CATEGORIES[cat_key]["header_tag"])
        hook_title = "BUNLARI İNGİLİZCE NASIL DERSİN?"

    # 1.30s interactive '...' typing pause per pair so viewer actually thinks before answer pops!
    typing_dur = 1.30
    pairs = []
    t_cur = 0.20
    for idx, it in enumerate(raw_pairs):
        tr_prompt = it["meaning"]
        tr_tts_clean = tr_prompt.replace(" / ", ", ").replace("/", ", ")
        w_tr = ensure_tts_wav(tr_tts_clean, tr_voice, is_tr=True)
        w_en = ensure_tts_wav(it["phrase"], en_voice, is_tr=False)
        a_tr = read_wav_float(w_tr)
        a_en = read_wav_float(w_en)
        d_tr = len(a_tr) / float(SR)
        d_en = len(a_en) / float(SR)
        t_tr_in = t_cur
        t_typ_in = t_tr_in + d_tr + 0.14
        t_en_in = t_typ_in + typing_dur
        dur = (t_en_in - t_tr_in) + d_en + 0.56
        pairs.append({
            "idx": idx, "item": it, "tr_text": tr_prompt,
            "t_tr": t_tr_in, "t_typ": t_typ_in, "t_en": t_en_in,
            "a_tr": a_tr, "a_en": a_en,
        })
        t_cur += dur

    total_dur = round(t_cur + 0.85, 2)
    n_frames = int(math.ceil(total_dur * FPS))
    n_samp = int((total_dur + 0.5) * SR)
    voice_bus = np.zeros(n_samp, dtype=np.float64)
    sfx_bus = np.zeros(n_samp, dtype=np.float64)
    pop = _synth_pop_bubble()
    chime = synth_reveal_chime()
    taps = [_synth_key_tap(0.95), _synth_key_tap(1.06), _synth_key_tap(0.98), _synth_key_tap(1.10), _synth_key_tap(1.02)]

    def mix(buf, clip, t0, g=1.0):
        s0 = int(t0 * SR)
        s1 = min(len(buf), s0 + len(clip))
        if s0 < len(buf) and s1 > s0:
            buf[s0:s1] += clip[: s1 - s0] * g

    for pr in pairs:
        mix(sfx_bus, pop, pr["t_tr"], 0.82)
        mix(voice_bus, pr["a_tr"], pr["t_tr"] + 0.04, 0.96)
        # Subtle iPhone typing taps spread naturally across the 1.30s typing pause
        for ti_k, off_s in enumerate((0.16, 0.38, 0.58, 0.82, 1.04)):
            mix(sfx_bus, taps[ti_k], pr["t_typ"] + off_s, 0.72)
        mix(sfx_bus, pop, pr["t_en"], 0.68)
        mix(sfx_bus, chime, pr["t_en"] + 0.02, 0.56)
        mix(voice_bus, pr["a_en"], pr["t_en"] + 0.05, 0.98)

    bed = synth_lofi_study_loop(total_dur, seed=ep * 17 + 3, vocal_duck=True)
    master = voice_bus * 0.92 + sfx_bus * 0.80 + bed[:n_samp]
    peak = float(np.max(np.abs(master))) + 1e-9
    master_i16 = np.clip((master / peak) * 0.90 * 32767.0, -32768, 32767).astype(np.int16)

    # Pure Crisp iOS Light Mode Backdrop (Symmetrically Centered x=110..970 -> cx=540 exact, y=238..1486!)
    bg = make_paper_canvas((244, 246, 250), grain=1.0, seed=ep * 29)
    card_x, card_w = 110, 860
    cx = card_x + card_w // 2
    ink = (22, 24, 30)
    terra = (212, 62, 42)
    imsg_blue = (0, 122, 255)
    imsg_gray = (233, 233, 235)

    ov0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(ov0)

    # Top Safe-Zone Hook Pill (y=238..310)
    d0.rounded_rectangle([card_x, 238, card_x + card_w, 310], radius=22, fill=(*terra, 252))
    f_hk = _fit_cell(d0, hook_title, "display", 35, card_w - 40, min_sz=22)
    _draw_centered_box_text(d0, cx, 274, hook_title, f_hk, (255, 255, 255, 255))

    # Crisp White iOS Light Mode Chat Frame (y=324..1386)
    d0.rounded_rectangle([card_x, 324, card_x + card_w, 1386], radius=30, fill=(255, 255, 255, 255), outline=(212, 216, 226, 255), width=3)
    d0.rounded_rectangle([card_x + 2, 326, card_x + card_w - 2, 398], radius=28, fill=(246, 247, 250, 255))
    d0.rectangle([card_x + 2, 370, card_x + card_w - 2, 398], fill=(246, 247, 250, 255))
    d0.line([(card_x + 4, 398), (card_x + card_w - 4, 398)], fill=(224, 226, 232, 255), width=2)
    d0.text((card_x + 24, 348), "< Mesajlar", font=font("ui_bold", 22), fill=(*imsg_blue, 255))
    draw_centered_text(d0, cx, 336, "Native Friend", font("ui_bold", 24), (*ink, 255))
    d0.ellipse([cx - 56, 369, cx - 44, 381], fill=(42, 198, 92, 255))
    d0.text((cx - 38, 365), "Çevrimiçi", font=font("ui_semi", 17), fill=(96, 104, 118, 255))
    f_tg = _fit_cell(d0, cat_tag, "mono", 15, 196, min_sz=11)
    tbb = d0.textbbox((0, 0), cat_tag, font=f_tg)
    tw_tag = (tbb[2] - tbb[0]) + 22
    d0.rounded_rectangle([card_x + card_w - tw_tag - 18, 344, card_x + card_w - 18, 376], radius=14, fill=(232, 238, 250, 255))
    _draw_centered_box_text(d0, card_x + card_w - 18 - tw_tag // 2, 360, cat_tag, f_tg, (*imsg_blue, 255))

    # Bottom CTA pill (y=1408..1486)
    d0.rounded_rectangle([card_x, 1408, card_x + card_w, 1486], radius=39, fill=(*ink, 248))
    _draw_centered_box_text(d0, cx, 1447, "KAÇ TANESİNİ BİLİYORDUN? YORUMA YAZ + KAYDET!", font("ui_bold", 21), (255, 220, 72, 255))
    bg.alpha_composite(ov0)

    bg_bgr = np.asarray(bg.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()
    fl_tr = _circle_flag("tr", diam=52)
    fl_us = _circle_flag("us", diam=52)

    # Pre-render 4 stacked TR + EN bubble sprites + 12 typing-bounce loop frames as premultiplied NumPy sprites!
    bubble_layers = []
    for i, pr in enumerate(pairs):
        y_base = 416 + i * 240
        it = pr["item"]

        # Left incoming bubble (TR light gray + circular TR flag)
        b_tr = Image.new("RGBA", (card_w, 96), (0, 0, 0, 0))
        d_tr = ImageDraw.Draw(b_tr)
        bx1, bx2 = 94, 594
        d_tr.rounded_rectangle([bx1, 6, bx2, 86], radius=24, fill=(*imsg_gray, 255))
        d_tr.polygon([(bx1 + 6, 66), (bx1 - 14, 84), (bx1 + 24, 84)], fill=(*imsg_gray, 255))
        f_t = _fit_cell(d_tr, pr["tr_text"], "ui_bold", 32, (bx2 - bx1) - 44, min_sz=18)
        _draw_centered_box_text(d_tr, (bx1 + bx2) // 2, 46, pr["tr_text"], f_t, (*ink, 255))
        b_tr.alpha_composite(fl_tr, dest=(22, 18))

        # Right outgoing bubble (EN iOS blue + circular US flag + phonetic!)
        b_en = Image.new("RGBA", (card_w, 128), (0, 0, 0, 0))
        d_en = ImageDraw.Draw(b_en)
        ex1, ex2 = 256, card_w - 94
        d_en.rounded_rectangle([ex1, 4, ex2, 118], radius=24, fill=(*imsg_blue, 255))
        d_en.polygon([(ex2 - 6, 98), (ex2 + 14, 116), (ex2 - 24, 116)], fill=(*imsg_blue, 255))
        f_e = _fit_cell(d_en, it["phrase"], "display", 38, (ex2 - ex1) - 40, min_sz=20)
        _draw_centered_box_text(d_en, (ex1 + ex2) // 2, 42, it["phrase"], f_e, (255, 255, 255, 255))
        f_ph = _fit_cell(d_en, it["phonetic"], "mono", 20, (ex2 - ex1) - 36, min_sz=14)
        _draw_centered_box_text(d_en, (ex1 + ex2) // 2, 88, it["phonetic"], f_ph, (214, 236, 255, 248))
        b_en.alpha_composite(fl_us, dest=(card_w - 80, 32))

        bubble_layers.append((y_base, pr["t_tr"], _pil_to_premul(b_tr), y_base + 98, pr["t_typ"], pr["t_en"], _pil_to_premul(b_en)))

    # Pre-render 24 smooth frames of the animated "..." typing bubble (zero per-frame PIL allocations!)
    typing_sprites = []
    for fk in range(24):
        im_t = Image.new("RGBA", (card_w, 86), (0, 0, 0, 0))
        dt_d = ImageDraw.Draw(im_t)
        tx2 = card_w - 94
        tx1 = tx2 - 134
        dt_d.rounded_rectangle([tx1, 10, tx2, 72], radius=24, fill=(224, 236, 252, 255))
        dt_d.polygon([(tx2 - 6, 54), (tx2 + 12, 70), (tx2 - 22, 70)], fill=(224, 236, 252, 255))
        ph_k = (fk / 24.0) * 2.0 * math.pi
        for dk in range(3):
            bounce = math.sin(ph_k - dk * 1.1)
            dy = int(-bounce * 5)
            al_d = int(120 + 135 * (0.5 + 0.5 * bounce))
            cx_d = tx1 + 36 + dk * 31
            dt_d.ellipse([cx_d - 8, 33 + dy, cx_d + 8, 49 + dy], fill=(*imsg_blue, al_d))
        im_t.alpha_composite(fl_us, dest=(card_w - 80, 12))
        typing_sprites.append(_pil_to_premul(im_t))

    raw_mp4 = WORK_DIR / f"eng_imsg_ep{ep}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[Daily English iMessage v2 Dual-Native | {cat_key} | Ep #{ep} | {voice_key.upper()}] Rendering 60 FPS ({total_dur:.1f}s)...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            frame = bg_bgr.copy()
            for y1, t1, s1, y2, t_typ, t2, s2 in bubble_layers:
                if t_s >= t1:
                    p = min(1.0, (t_s - t1) / 0.20)
                    e = 1.0 - (1.0 - p) ** 3
                    _blit_premul(frame, s1, card_x, y1 + int((1.0 - e) * 20), e)
                if t_typ <= t_s < t2:
                    tk_idx = int(((t_s - t_typ) * 28.0)) % len(typing_sprites)
                    _blit_premul(frame, typing_sprites[tk_idx], card_x, y2, 1.0)
                if t_s >= t2:
                    p = min(1.0, (t_s - t2) / 0.20)
                    e = 1.0 - (1.0 - p) ** 3
                    _blit_premul(frame, s2, card_x, y2 + int((1.0 - e) * 20), e)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    wav_path = WORK_DIR / f"eng_imsg_ep{ep}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(master_i16.tobytes())

    out_mp4 = OUTPUT_DIR / f"daily_english_imessage_{cat_key}_{voice_key}_ep{ep:02d}_{ts}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(raw_mp4), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total_dur:.2f}", "-movflags", "+faststart", str(out_mp4),
        ],
        check=True,
    )
    first_tr = raw_pairs[0]["meaning"]
    dyn_title = f"İngilizce'de '{first_tr}' Nasıl Denir? (4 Kalıp) #shorts"[:96]
    dyn_caption = (
        f"Günlük İngilizce kalıplar: {' · '.join(x['phrase'] for x in raw_pairs)}\n"
        f"Lazım olur diye kaydet ve kaçını bildiğini yoruma yaz!\n\n"
        f"#shorts #ingilizce #ingilizceöğreniyorum #ingilizcedersi #ingilizcekelimeler"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "mode": "imessage", "category": cat_key, "voice": voice_key}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Daily English iMessage v2 | {cat_key} | Ep #{ep}] DONE ({total_dur:.1f}s) -> {out_mp4}")
    return out_mp4


def render_cheatsheet_mode(ep: int) -> Path:
    """6.0-second 'Kaydet/Durdur' 3-Column Spiral-Notebook Cheat-Sheet (Lo-Fi Rhodes Beat + ZERO Progress Bar!)."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    n_curated = len(CHEATSHEET_PAGES)
    if (ep - 1) % 3 != 2:
        pg = CHEATSHEET_PAGES[(ep - 1) % n_curated]
        sheet_id = pg["id"]
        lvl = pg["level"]
        sheet_title = tr_upper(pg["title"])
        rows = pg["rows"]
    else:
        cat_keys = list(CATEGORIES.keys())
        cat_key = cat_keys[(ep - 1) % len(cat_keys)]
        pool = [c for c in IDIOMS_BANK if c.get("category") == cat_key]
        start = ((ep - 1) * 10) % len(pool)
        sheet_id = cat_key
        lvl = "B1" if cat_key in ("business_idioms", "phrasal_verbs") else "GÜNLÜK"
        sheet_title = tr_upper(CATEGORIES[cat_key]["header_tag"])
        rows = [(pool[(start + i) % len(pool)]["phrase"], pool[(start + i) % len(pool)]["meaning"], pool[(start + i) % len(pool)]["phonetic"].strip("/ ")) for i in range(10)]

    lvl_rgb = LEVEL_COLORS.get(lvl, (212, 46, 48))
    duration = 6.0
    n_frames = int(round(duration * FPS))
    card_x, card_w = 110, 860
    cx = card_x + card_w // 2

    bg = make_paper_canvas((248, 245, 238), grain=1.2, seed=ep * 13)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Notebook sheet frame symmetrically centered (x=122..970, y=240..1374 -> cx=540!)
    sheet_x1, sheet_x2 = card_x + 12, card_x + card_w
    d.rounded_rectangle([sheet_x1 + 6, 246, sheet_x2 + 6, 1380], radius=22, fill=(24, 28, 36, 26))
    d.rounded_rectangle([sheet_x1, 240, sheet_x2, 1374], radius=22, fill=(255, 255, 255, 255), outline=(202, 198, 188, 255), width=3)

    # Authentic pinkish-red margin line + 13 brushed metallic spiral binding rings
    d.line([(sheet_x1 + 36, 243), (sheet_x1 + 36, 1371)], fill=(236, 165, 165, 155), width=2)
    for ri_sp in range(13):
        ry_sp = 286 + ri_sp * 86
        d.ellipse([sheet_x1 + 10, ry_sp - 9, sheet_x1 + 28, ry_sp + 9], fill=(224, 220, 212, 255), outline=(175, 170, 162, 255), width=2)
        d.rounded_rectangle([card_x - 10, ry_sp - 7, sheet_x1 + 22, ry_sp + 5], radius=6, fill=(104, 112, 126, 255), outline=(66, 72, 84, 255), width=2)
        d.line([(card_x - 4, ry_sp - 3), (sheet_x1 + 16, ry_sp - 3)], fill=(228, 234, 244, 240), width=2)

    content_x1 = sheet_x1 + 46
    content_x2 = sheet_x2 - 18
    lvl_w = 104 if len(lvl) <= 2 else 148
    d.rounded_rectangle([content_x1, 258, content_x1 + lvl_w, 310], radius=14, fill=(*lvl_rgb, 255))
    _draw_centered_box_text(d, content_x1 + lvl_w // 2, 284, lvl, font("display", 26 if len(lvl) <= 2 else 22), (255, 255, 255, 255))

    title_x1 = content_x1 + lvl_w + 14
    title_cx = (title_x1 + content_x2) // 2
    f_hdr = _fit_cell(d, sheet_title, "display", 32, (content_x2 - title_x1) - 10, min_sz=20)
    _draw_centered_box_text(d, title_cx, 284, sheet_title, f_hdr, (28, 32, 40, 255))

    d.line([(content_x1, 324), (content_x2, 324)], fill=(214, 48, 48, 235), width=3)

    # 3 Color-Coded Column Headers (y=338..388)
    col_x = [content_x1, content_x1 + 262, content_x1 + 530, content_x2]
    hdrs = [("İNGİLİZCESİ", (22, 138, 76)), ("TÜRKÇESİ", (208, 42, 46)), ("OKUNUŞU", (32, 98, 212))]
    for ci, (htxt, hcol) in enumerate(hdrs):
        d.rounded_rectangle([col_x[ci] + 4, 338, col_x[ci + 1] - 4, 388], radius=12, fill=(*hcol, 248))
        _draw_centered_box_text(d, (col_x[ci] + col_x[ci + 1]) // 2, 363, htxt, font("ui_bold", 21), (255, 255, 255, 255))

    # 10 Crisp Lined Notebook Rows (y=402..1352 -> 95px per row!)
    row_y0, row_pitch = 402, 95
    for ri, (en_t, tr_t, ph_t) in enumerate(rows):
        ry = row_y0 + ri * row_pitch
        if ri % 2 == 1:
            d.rectangle([content_x1, ry, content_x2, ry + 89], fill=(245, 248, 253, 255))
        d.line([(content_x1, ry + 91), (content_x2, ry + 91)], fill=(192, 210, 232, 175), width=2)
        vals = [en_t, tr_t, ph_t.strip("/ ")]
        cols_rgb = [(22, 24, 30), (186, 36, 42), (34, 88, 178)]
        for ci, (vt, vc) in enumerate(zip(vals, cols_rgb)):
            cw_c = (col_x[ci + 1] - col_x[ci]) - 20
            fkey = "ui_bold" if ci < 2 else "mono"
            fv = _fit_cell(d, vt, fkey, 24 if ci < 2 else 19, cw_c, min_sz=12)
            _draw_centered_box_text(d, (col_x[ci] + col_x[ci + 1]) // 2, ry + 44, vt, fv, (*vc, 255))

    # Bottom Save-Bait Pill inside Safe Zone (y=1404..1484, ZERO progress bar!)
    d.rounded_rectangle([card_x, 1404, card_x + card_w, 1484], radius=40, fill=(22, 138, 76, 252))
    _draw_centered_box_text(d, cx, 1444, "DURDUR & KAYDET!  LAZIM OLUR — KAÇINI BİLİYORSUN?", font("ui_bold", 22), (255, 255, 255, 255))
    bg.alpha_composite(ov)

    base_bgr = np.asarray(bg.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()

    raw_mp4 = WORK_DIR / f"eng_sheet_ep{ep}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[Daily English 6s Spiral Cheat-Sheet v2 | {lvl} {sheet_id} | Ep #{ep}] Rendering 60 FPS (6.0s)...")
    try:
        # Gentle translucent yellow highlighter band gliding smoothly down rows 1..10 (100% readable at t=0, seamless loop!)
        hi_bgr = np.array([120.0, 238.0, 255.0], dtype=np.float32)  # Warm pastel yellow highlighter (BGR)
        lvl_bgr = (lvl_rgb[2], lvl_rgb[1], lvl_rgb[0])
        for fi in range(n_frames):
            u = fi / float(n_frames)
            frame = base_bgr.copy()
            # Smooth continuous highlighter gliding row 0 -> 9 -> wraps cleanly!
            hl_y = int(row_y0 + (u * 10.0 % 10.0) * row_pitch)
            hy1 = max(row_y0, hl_y)
            hy2 = min(row_y0 + 10 * row_pitch - 6, hl_y + 88)
            if hy2 > hy1:
                roi = frame[hy1:hy2, content_x1:content_x2].astype(np.float32)
                frame[hy1:hy2, content_x1:content_x2] = np.clip(roi * 0.84 + hi_bgr * 0.16, 0, 255).astype(np.uint8)
                cv2.rectangle(frame, (content_x1, hy1), (content_x1 + 6, hy2), lvl_bgr, -1)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Cozy 100 BPM Lo-Fi Rhodes Electric Piano study loop (6.0s!)
    bed = synth_lofi_study_loop(duration, seed=ep * 41, vocal_duck=False)
    norm = np.clip(bed * 32767.0, -32768, 32767).astype(np.int16)
    wav_path = WORK_DIR / f"eng_sheet_ep{ep}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(norm.tobytes())

    out_mp4 = OUTPUT_DIR / f"daily_english_cheatsheet_{sheet_id}_ep{ep:02d}_{ts}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(raw_mp4), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{duration:.2f}", "-movflags", "+faststart", str(out_mp4),
        ],
        check=True,
    )
    pretty_title = _tr_title(sheet_title)
    dyn_title = f"{lvl} İngilizce: {pretty_title} — Durdur & Kaydet! #shorts"[:96]
    dyn_caption = (
        f"Durdur ve kaydet! {lvl} seviye {_tr_lower(sheet_title)} + Türkçesi + okunuşu.\n"
        f"10 kelimeden kaçını biliyordun? Yorumlara yaz!\n\n"
        f"#shorts #ingilizce #ingilizceöğreniyorum #ingilizcekelimeler #ingilizcedersi"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "mode": "cheatsheet", "level": lvl, "sheet_id": sheet_id}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Daily English 6s Spiral Cheat-Sheet v2 | {lvl} {sheet_id} | Ep #{ep}] DONE (6.0s) -> {out_mp4}")
    return out_mp4


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["imessage", "cheatsheet", "auto"], default="auto")
    parser.add_argument("--voice", default="auto")
    parser.add_argument("--ep", type=int, default=0)
    args = parser.parse_args()

    ep = args.ep if args.ep > 0 else peek_next_episode()
    commit_episode(ep)
    mode = args.mode if args.mode != "auto" else ("imessage" if ep % 2 == 1 else "cheatsheet")
    voice = args.voice if args.voice in HOST_VOICE_PAIRS else ("brian" if ep % 2 == 1 else "ava")
    if mode == "imessage":
        render_imessage_mode(ep, voice)
    else:
        render_cheatsheet_mode(ep)


if __name__ == "__main__":
    main()
