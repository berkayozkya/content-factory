"""
Channel 4 PRO Engine (v3): Complete Single-Video Animated Mystery & Trivia Quiz (100% Native Turkish!)
(content-factory/channels/mystery_quiz/mystery_quiz_pro.py)

Single-Video High-Retention Narrative Flow (~50-68s, strictly within 40s-120s rule!):
  1. Hook (3s) + 3 Animated Clue Beats (NO spoilers!)
  2. Cliffhanger Question (Open-Ended OR A/B/C Options) -> "Videoyu durdur, tahminini yorumlara yaz!"
  3. Live Animated 3... 2... 1... Comment Countdown Ring + Ticking SFX!
  4. Bridge -> "Yazdıysan, cevabı veriyorum!" -> DRAMATIC REVEAL BOOM + Emerald Shockwave!
  5. Post-Reveal Story & Mind-Blowing Aftermath (3 animated beats!) + Closing CTA!

100% Native Turkish Neural Voices (NEVER English multilingual — zero accent glitches!):
  - 'emel'  -> tr-TR-EmelNeural  (Native Istanbul Turkish Female)
  - 'ahmet' -> tr-TR-AhmetNeural (Native Istanbul Turkish Male, studio-warm EQ tuned)
  - Alternates cleanly across episodes in 'auto' mode!

Usage:
  python mystery_quiz_pro.py                          # Next story automatically (24 unique stories)
  python mystery_quiz_pro.py --story 1 --theme noir   # Explicit story
  python mystery_quiz_pro.py --story 1 --prepare-audio-only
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
import textwrap
import wave
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))
if str(CHANNEL_DIR) not in sys.path:
    sys.path.insert(0, str(CHANNEL_DIR))

from vox_explainer import build_vox_story_specs, render_vox_stage
from mystery_bank import MYSTERY_BANK
from pro_ui import draw_centered_text, font, make_studio_canvas

from vps_codec import get_vcodec_args as _get_ffmpeg_vcodec_args

OUTPUT_DIR = FACTORY_DIR / "output" / "mystery_quiz"
WORK_DIR = FACTORY_DIR / "work" / "mystery_quiz"
TTS_CACHE = WORK_DIR / "tts_cache_tr"
STATE_FILE = WORK_DIR / "mystery_state.json"
for _d in (OUTPUT_DIR, WORK_DIR, TTS_CACHE):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

STAGE_X, STAGE_Y, STAGE_W, STAGE_H = 72, 208, W - 144, 500
CARD_Y, CARD_H = 732, 728

# 100% NATIVE TURKISH VOICES ONLY (Zero English-accented multilingual voices!)
NATIVE_TR_VOICES = {
    "emel": ("tr-TR-EmelNeural", "+2%", "+0Hz"),
    "ahmet": ("tr-TR-AhmetNeural", "+1%", "-1Hz"),
}


# ---------------------------------------------------------------------------
# Episode State Tracker (Cycles cleanly through all 24 stories!)
# ---------------------------------------------------------------------------

def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"story_idx": 0, "completed_videos": 0}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def resolve_story(story_arg: str) -> Tuple[int, bool]:
    st = load_state()
    if story_arg == "auto":
        return int(st.get("story_idx", 0)) % len(MYSTERY_BANK), True
    if story_arg.isdigit():
        return (int(story_arg) - 1) % len(MYSTERY_BANK), False
    for i, item in enumerate(MYSTERY_BANK):
        if item["id"] == story_arg:
            return i, False
    raise ValueError(f"Unknown story '{story_arg}'. Use 1..{len(MYSTERY_BANK)} or story id.")


def advance_state(s_idx: int) -> None:
    st = load_state()
    st["completed_videos"] = int(st.get("completed_videos", 0)) + 1
    st["story_idx"] = (s_idx + 1) % len(MYSTERY_BANK)
    save_state(st)


# ---------------------------------------------------------------------------
# 100% Native Turkish TTS + Documentary Suspense/Reveal SFX
# ---------------------------------------------------------------------------

async def _gen_tts(text: str, voice: str, mp3_out: Path, rate: str, pitch: str) -> None:
    import edge_tts
    await edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch).save(str(mp3_out))


def ensure_tts_wav(text: str, voice_key: str) -> Path:
    v_name, rate, pitch = NATIVE_TR_VOICES.get(voice_key, NATIVE_TR_VOICES["emel"])
    h = hashlib.md5(f"tr_native_v3|{v_name}|{rate}|{pitch}|{text}".encode("utf-8")).hexdigest()[:12]
    wav_p = TTS_CACHE / f"{voice_key}_{h}.wav"
    if wav_p.exists() and wav_p.stat().st_size > 2000:
        return wav_p
    mp3_p = wav_p.with_suffix(".mp3")

    fallback_order = [(v_name, rate, pitch)]
    for k, tup in NATIVE_TR_VOICES.items():
        if tup[0] != v_name:
            fallback_order.append(tup)

    ok = False
    for vn, rt, pt in fallback_order:
        for attempt in range(3):
            try:
                asyncio.run(_gen_tts(text, vn, mp3_p, rate=rt, pitch=pt))
                if mp3_p.exists() and mp3_p.stat().st_size > 500:
                    ok = True
                    break
            except Exception as exc:
                print(f"  [TR-TTS retry] {vn} attempt {attempt + 1}: {type(exc).__name__}")
                import time as _t
                _t.sleep(0.5)
        if ok:
            break

    if not ok:
        from gtts import gTTS
        print(f"  [TR-TTS fallback] gTTS for: {text[:40]}")
        gTTS(text=text, lang="tr", slow=False).save(str(mp3_p))

    # Warm broadcast documentary microphone EQ (removes thin digital edge, adds silky warmth!)
    af = (
        "highpass=f=85,equalizer=f=185:width_type=o:width=1.4:g=2.8,"
        "equalizer=f=3100:width_type=o:width=1.6:g=-1.6,treble=f=7200:g=-1.8,"
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB,"
        "areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-42dB,areverse"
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


def synth_whoosh_sfx(dur: float = 0.22) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.sin(np.pi * t / dur) ** 1.6
    freq = 190.0 + 340.0 * (t / dur)
    return np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * env * 0.20


def synth_countdown_tick(freq: float = 820.0, dur: float = 0.09) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 420.0)) * np.exp(-t * 42.0)
    return (0.75 * np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 1.5 * t)) * env * 0.42


def synth_reveal_boom(dur: float = 0.95) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    sub = np.sin(2.0 * np.pi * (82.0 * np.exp(-t * 1.4)) * t) * np.exp(-t * 3.8) * 0.58
    chord = (
        0.35 * np.sin(2 * np.pi * 261.63 * t)
        + 0.28 * np.sin(2 * np.pi * 329.63 * t)
        + 0.25 * np.sin(2 * np.pi * 392.00 * t)
        + 0.20 * np.sin(2 * np.pi * 523.25 * t)
    ) * (1.0 - np.exp(-t * 140.0)) * np.exp(-t * 3.6) * 0.48
    return sub + chord


def synth_story_bed(duration: float, reveal_t: float, seed: int) -> np.ndarray:
    """Smooth documentary bed: tense suspense minor BEFORE reveal_t -> triumphant warm resolve AFTER reveal_t!"""
    n = int((duration + 0.5) * SR)
    t = np.linspace(0, duration + 0.5, n, endpoint=False)
    chords_pre = [
        (73.42, 146.83, 174.61, 220.00),
        (65.41, 130.81, 164.81, 196.00),
        (58.27, 116.54, 146.83, 174.61),
        (55.00, 110.00, 130.81, 164.81),
    ]
    chords_post = [
        (65.41, 130.81, 164.81, 196.00),
        (98.00, 146.83, 196.00, 246.94),
        (87.31, 130.81, 174.61, 220.00),
        (110.00, 164.81, 220.00, 261.63),
    ]
    out = np.zeros(n, dtype=np.float64)
    pulse = 0.72 + 0.28 * np.sin(2 * np.pi * 1.35 * t) ** 2
    seg_len = 4.2
    for ci in range(int(math.ceil(duration / seg_len))):
        s0 = int(ci * seg_len * SR)
        s1 = min(n, int((ci + 1) * seg_len * SR))
        if s0 >= n:
            break
        ts = t[s0:s1]
        is_post = (ci * seg_len) >= reveal_t
        ch_set = chords_post if is_post else chords_pre
        ch = ch_set[(ci + seed) % len(ch_set)]
        seg = sum(w * np.sin(2 * np.pi * f * ts) for w, f in zip((0.40, 0.25, 0.20, 0.14), ch))
        fade = np.ones(s1 - s0)
        fl = min(int(0.18 * SR), (s1 - s0) // 4)
        fade[:fl] = np.linspace(0, 1, fl)
        fade[-fl:] = np.linspace(1, 0, fl)
        out[s0:s1] += seg * pulse[s0:s1] * fade * 0.082
    return out


# ---------------------------------------------------------------------------
# Unified Single-Video Story Timeline Builder!
#   Hook -> 3 Clue Beats -> Question -> 3-2-1 Comment Countdown ->
#   "Yazdıysan cevabı veriyorum!" -> BIG REVEAL -> 3 Aftermath Beats!
# ---------------------------------------------------------------------------

def build_full_segments(story: dict) -> List[dict]:
    p1 = story["part1"]
    p2 = story["part2"]
    segs = []

    # PHASE 1: MERAK & İPUÇLARI (part_phase = 1 -> Gold / Crimson suspense palette)
    segs.append({
        "kind": "hook",
        "phase": 1,
        "tag": story["category"],
        "headline": story["title"],
        "body": p1["hook"],
        "tts": p1.get("tts_hook", p1["hook"]),
        "pad_after": 0.22,
    })
    for b in p1["beats"]:
        segs.append({
            "kind": "beat",
            "phase": 1,
            "tag": b["tag"],
            "headline": b["headline"],
            "body": b["body"],
            "tts": b["tts"],
            "pad_after": 0.24,
        })

    # QUESTION + INTERACTIVE 3-2-1 COMMENT PAUSE!
    segs.append({
        "kind": "question",
        "phase": 1,
        "tag": "TAHMİNİNİ YORUMA YAZ!" if story["mode"] == "open" else "DOĞRU ŞIK HANGİSİ?",
        "headline": p1["question"],
        "body": "",
        "options": p1.get("options", []),
        "mode": story["mode"],
        "tts": p1["tts_question"],
        "countdown_sec": 3.0,   # Live 3... 2... 1... comment pause AFTER voice finishes asking!
        "pad_after": 0.15,
    })

    # PHASE 2: "YAZDIYSAN CEVABI VERİYORUM!" -> BÜYÜK CEVAP + HİKAYENİN KALANI (part_phase = 2 -> Emerald!)
    segs.append({
        "kind": "reveal",
        "phase": 2,
        "tag": p2["reveal_tag"],
        "headline": p2["reveal_title"],
        "body": "",
        "options": p1.get("options", []) if story["mode"] == "abc" else [],
        "correct_opt": p1.get("correct_opt", ""),
        "tts": "Yazdıysan, cevabı veriyorum! " + p2["tts_reveal"],
        "pad_after": 0.30,
    })

    for idx, b in enumerate(p2["beats"]):
        is_last = idx == len(p2["beats"]) - 1
        outro = " Doğru tahmin edebildin mi? Yorumlara yaz, yarın yeni bir gizemde görüşürüz!" if is_last else ""
        segs.append({
            "kind": "beat",
            "phase": 2,
            "tag": b["tag"],
            "headline": b["headline"],
            "body": b["body"],
            "tts": b["tts"] + outro,
            "pad_after": 0.95 if is_last else 0.24,
        })

    return segs


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def fit_wrapped_lines(draw: ImageDraw.ImageDraw, text: str, family: str, max_sz: int, min_sz: int, max_w: int, max_lines: int) -> Tuple[object, List[str]]:
    for sz in range(max_sz, min_sz - 1, -3):
        f = font(family, sz)
        avg_w = max(8.0, (draw.textbbox((0, 0), "Merhaba dünya 123", font=f)[2]) / 17.0)
        wrap_c = max(12, int(max_w / avg_w))
        lines = textwrap.wrap(text, width=wrap_c)
        if len(lines) <= max_lines and all((draw.textbbox((0, 0), ln, font=f)[2] - draw.textbbox((0, 0), ln, font=f)[0]) <= max_w for ln in lines):
            return f, lines
    f = font(family, min_sz)
    return f, textwrap.wrap(text, width=32)[:max_lines]


def make_paper_canvas(base_rgb=(246, 241, 232), grain=1.9, seed=41) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.full((H, W, 3), base_rgb, dtype=np.float32)
    arr += rng.normal(0.0, grain, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def make_rounded_mask(w: int, h: int, radius: int) -> np.ndarray:
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    return (np.asarray(m, dtype=np.float32) / 255.0)[:, :, None]


def build_phase_backdrop_bgr(theme: str, story: dict, phase: int, seed: int) -> np.ndarray:
    """Pre-renders crisp BGR backdrop for Phase 1 (SORU / MERAK) or Phase 2 (CEVAP / GERÇEK)."""
    cta = "VİDEOYU DURDUR — TAHMİNİNİ YORUMA YAZ!" if phase == 1 else "DOĞRU BİLDİN Mİ? YORUMA YAZ • TAKİP ET!"
    pill = f"GİZEM DOSYASI  •  {story['category']}" if phase == 1 else "GERÇEK CEVAP  •  HİKAYENİN KALANI"

    if theme == "dossier":
        bg = make_paper_canvas((246, 241, 232), grain=1.9, seed=seed)
        ink = (24, 22, 20)
        accent = (196, 52, 46) if phase == 1 else (28, 128, 92)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f_p = font("mono", 22)
        pbb = d.textbbox((0, 0), pill, font=f_p)
        pw = min(W - 144, (pbb[2] - pbb[0]) + 56)
        d.rounded_rectangle([72, 118, 72 + pw, 166], radius=24, fill=(*accent, 255))
        draw_centered_text(d, 72 + pw // 2, 129, pill, f_p, (255, 255, 255, 255))
        d.line([(72, 188), (W - 72, 188)], fill=(*ink, 45), width=2)
        d.rounded_rectangle([STAGE_X - 2, STAGE_Y - 2, STAGE_X + STAGE_W + 2, STAGE_Y + STAGE_H + 2], radius=34, outline=(*accent, 185), width=3)
        d.rounded_rectangle([72, 1595, W - 72, 1675], radius=40, fill=(*ink, 245))
        f_cta, _ = fit_wrapped_lines(d, cta, "mono", 23, 17, W - 190, 1)
        draw_centered_text(d, W // 2, 1621, cta, f_cta, (250, 246, 238, 255))
        bg.alpha_composite(ov)
    else:
        orb1 = (255, 178, 56) if phase == 1 else (48, 226, 156)
        orb2 = (145, 58, 230) if phase == 1 else (42, 168, 255)
        bg = make_studio_canvas(W, H, orb1_rgb=orb1, orb2_rgb=orb2, dot_grid=True, seed=seed)
        accent = (255, 198, 72) if phase == 1 else (74, 242, 168)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f_p = font("mono", 22)
        pbb = d.textbbox((0, 0), pill, font=f_p)
        pw = min(W - 144, (pbb[2] - pbb[0]) + 64)
        d.rounded_rectangle([W // 2 - pw // 2, 122, W // 2 + pw // 2, 172], radius=25, fill=(14, 18, 28, 225), outline=(*accent, 235), width=2)
        draw_centered_text(d, W // 2, 134, pill, f_p, (*accent, 255))
        d.rounded_rectangle([STAGE_X - 2, STAGE_Y - 2, STAGE_X + STAGE_W + 2, STAGE_Y + STAGE_H + 2], radius=34, outline=(*accent, 185), width=3)
        d.rounded_rectangle([72, 1595, W - 72, 1678], radius=41, fill=(14, 18, 28, 230), outline=(*accent, 220), width=3)
        f_cta, _ = fit_wrapped_lines(d, cta, "mono", 23, 17, W - 190, 1)
        draw_centered_text(d, W // 2, 1623, cta, f_cta, (250, 252, 255, 255))
        bg.alpha_composite(ov)

    return np.asarray(bg.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()


def render_segment_card(seg: dict, theme: str) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders the crisp lower editorial story card (W x CARD_H) as (BGR_float32, Alpha_float32)."""
    im = Image.new("RGBA", (W, CARD_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    phase = seg["phase"]
    is_light = (theme == "dossier")
    if is_light:
        ink = (24, 22, 20)
        muted = (102, 96, 88)
        accent = (196, 52, 46) if phase == 1 else (28, 128, 92)
        card_fill = (255, 254, 250, 255)
        card_edge = (218, 210, 198, 255)
        opt_fill = (244, 239, 230, 255)
    else:
        ink = (248, 250, 255)
        muted = (176, 184, 204)
        accent = (255, 198, 72) if phase == 1 else (74, 242, 168)
        card_fill = (16, 20, 32, 234)
        card_edge = (*accent, 155)
        opt_fill = (24, 30, 48, 238)

    kind = seg["kind"]
    px1, py1, px2, py2 = 72, 6, W - 72, CARD_H - 6
    if kind == "reveal":
        fill_c = (20, 56, 44, 245) if not is_light else (232, 248, 240, 255)
        edge_c = (74, 242, 168, 255) if not is_light else (28, 128, 92, 255)
        d.rounded_rectangle([px1, py1, px2, py2], radius=34, fill=fill_c, outline=edge_c, width=4)
    else:
        d.rounded_rectangle([px1, py1, px2, py2], radius=34, fill=card_fill, outline=card_edge, width=3)

    tag = seg["tag"]
    f_tag = font("mono", 24)
    tbb = d.textbbox((0, 0), tag, font=f_tag)
    tw = (tbb[2] - tbb[0]) + 56
    d.rounded_rectangle([W // 2 - tw // 2, py1 + 36, W // 2 + tw // 2, py1 + 86], radius=25, fill=(*accent, 38), outline=(*accent, 210), width=2)
    draw_centered_text(d, W // 2, py1 + 49, tag, f_tag, (*accent, 255))

    opts = seg.get("options", [])
    hl_family = "display" if kind in ("hook", "reveal", "beat") else "serif"
    hl_max = 62 if (kind == "reveal" and not opts) else (50 if opts else 56)
    f_hl, hl_lines = fit_wrapped_lines(d, seg["headline"], hl_family, hl_max, 30, (px2 - px1) - 96, 3)
    hl_color = (*accent, 255) if kind == "reveal" else (*ink, 255)

    cur_y = py1 + 114
    lh = int(f_hl.size * 1.22)
    for ln in hl_lines:
        draw_centered_text(d, W // 2, cur_y, ln, f_hl, hl_color)
        cur_y += lh

    cur_y += 18
    d.line([(W // 2 - 120, cur_y), (W // 2 + 120, cur_y)], fill=(*accent, 190), width=4)
    cur_y += 28

    if opts:
        correct_opt = seg.get("correct_opt", "")
        opt_h = 92
        opt_gap = 16
        for oi, opt_txt in enumerate(opts):
            oy1 = cur_y + oi * (opt_h + opt_gap)
            oy2 = oy1 + opt_h
            is_win = (kind == "reveal" and correct_opt and opt_txt.startswith(f"{correct_opt})"))
            if is_win:
                bfill = (32, 138, 96, 255) if not is_light else (28, 128, 92, 255)
                bedge = (140, 255, 200, 255)
                tcol = (255, 255, 255, 255)
            else:
                bfill = opt_fill
                bedge = (*accent, 125) if not is_light else (200, 192, 180, 255)
                tcol = (*ink, 240 if not (kind == "reveal" and correct_opt) else 125)
            d.rounded_rectangle([px1 + 42, oy1, px2 - 42, oy2], radius=20, fill=bfill, outline=bedge, width=3 if is_win else 2)
            f_opt, opt_lns = fit_wrapped_lines(d, opt_txt, "ui_bold", 30, 21, (px2 - px1) - 140, 2)
            if len(opt_lns) == 1:
                draw_centered_text(d, W // 2, oy1 + (opt_h - f_opt.size) // 2 - 3, opt_lns[0], f_opt, tcol)
            else:
                draw_centered_text(d, W // 2, oy1 + 14, opt_lns[0], f_opt, tcol)
                draw_centered_text(d, W // 2, oy1 + 48, opt_lns[1], f_opt, tcol)
    elif seg.get("body"):
        f_bd, bd_lines = fit_wrapped_lines(d, seg["body"], "ui_semi", 39, 27, (px2 - px1) - 104, 5)
        blh = int(f_bd.size * 1.40)
        rem_h = (py2 - 26) - cur_y
        block_h = len(bd_lines) * blh
        start_by = cur_y + max(0, (rem_h - block_h) // 2 - 6)
        for ln in bd_lines:
            draw_centered_text(d, W // 2, start_by, ln, f_bd, (*ink, 236))
            start_by += blh
    elif kind == "question":
        draw_centered_text(d, W // 2, cur_y + 24, "?", font("display", 140), (*accent, 235))
        draw_centered_text(d, W // 2, cur_y + 195, "VİDEOYU DURDUR & YORUMA YAZ!", font("mono", 26), (*muted, 240))
        draw_centered_text(d, W // 2, cur_y + 240, "3 SANİYE SONRA CEVAP GELİYOR...", font("mono", 22), (*accent, 245))
    elif kind == "reveal":
        draw_centered_text(d, W // 2, cur_y + 70, "YAZDIYSAN İŞTE GERÇEK HİKAYE...", font("mono", 26), (*muted, 240))

    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def make_countdown_badge(num_str: str, is_light: bool) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders crisp Google Fonts countdown digit (3 / 2 / 1) centered inside a glowing circle."""
    sz = 200
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    accent = (196, 52, 46) if is_light else (255, 198, 72)
    fill_c = (255, 252, 246, 235) if is_light else (14, 18, 28, 230)
    d.ellipse([10, 10, sz - 10, sz - 10], fill=fill_c, outline=(*accent, 255), width=7)
    draw_centered_text(d, sz // 2, 34, num_str, font("display", 112), (*accent, 255))
    arr = np.asarray(im, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--story", default="auto", help="'auto', 1-based index, or story id")
    parser.add_argument("--theme", choices=["noir", "dossier", "auto", "random"], default="auto")
    parser.add_argument("--voice", choices=["emel", "ahmet", "auto", "random"], default="auto")
    parser.add_argument("--prepare-audio-only", action="store_true")
    args = parser.parse_args()

    s_idx, auto_advance = resolve_story(args.story)
    story = MYSTERY_BANK[s_idx]

    if args.voice == "auto":
        voice_key = "emel" if s_idx % 2 == 0 else "ahmet"
    elif args.voice == "random":
        voice_key = random.choice(["emel", "ahmet"])
    else:
        voice_key = args.voice

    if args.theme == "auto":
        theme = "noir" if s_idx % 2 == 0 else "dossier"
    elif args.theme == "random":
        theme = random.choice(["noir", "dossier"])
    else:
        theme = args.theme

    segs = build_full_segments(story)

    if args.prepare_audio_only:
        print(f"[Mystery Quiz v3 TR] Pre-caching 100% Native Turkish TTS ({voice_key}) for Story #{s_idx + 1} '{story['id']}'...")
        for sg in segs:
            ensure_tts_wav(sg["tts"], voice_key)
        print(f"[Mystery Quiz v3 TR] Audio cache ready ({len(segs)} segments)!")
        return

    # Load audio & build exact single-video timeline + Vox/Kurzgesagt Verified Photo & Sentence-Synced Infographics!
    is_light = (theme == "dossier")
    print(f"[Mystery Quiz PRO v5 VOX | Story #{s_idx + 1:02d} '{story['id']}'] Preparing verified photos & sentence-synced Vox animations...")
    doc_specs = build_vox_story_specs(story, segs, STAGE_W, STAGE_H, is_light)
    t_cur = 0.25
    timeline = []
    reveal_t = 30.0
    for idx, sg in enumerate(segs):
        wav_p = ensure_tts_wav(sg["tts"], voice_key)
        aud = read_wav_float(wav_p)
        d_aud = len(aud) / float(SR)
        cd_sec = float(sg.get("countdown_sec", 0.0))
        seg_dur = 0.20 + d_aud + cd_sec + float(sg["pad_after"])
        if sg["kind"] == "reveal":
            reveal_t = t_cur
        timeline.append({
            "idx": idx,
            "seg": sg,
            "spec": doc_specs[idx],
            "card": render_segment_card(sg, theme),
            "audio": aud,
            "t_start": t_cur,
            "t_voice": t_cur + 0.14,
            "t_countdown": (t_cur + 0.14 + d_aud + 0.10) if cd_sec > 0 else -1.0,
            "cd_sec": cd_sec,
            "dur": seg_dur,
        })
        t_cur += seg_dur

    total_dur = round(t_cur + 0.35, 2)
    n_frames = int(math.ceil(total_dur * FPS))
    n_samp = int((total_dur + 0.5) * SR)

    voice_bus = np.zeros(n_samp, dtype=np.float64)
    sfx_bus = np.zeros(n_samp, dtype=np.float64)
    whoosh = synth_whoosh_sfx()
    boom = synth_reveal_boom()
    tick_lo = synth_countdown_tick(740.0)
    tick_hi = synth_countdown_tick(987.77)

    def mix(buf, clip, t_sec, gain=1.0):
        s0 = int(t_sec * SR)
        s1 = min(len(buf), s0 + len(clip))
        if s0 < len(buf) and s1 > s0:
            buf[s0:s1] += clip[: s1 - s0] * gain

    for item in timeline:
        mix(voice_bus, item["audio"], item["t_voice"], 0.96)
        if item["seg"]["kind"] == "reveal":
            mix(sfx_bus, boom, item["t_start"], 0.92)
        elif item["idx"] > 0:
            mix(sfx_bus, whoosh, item["t_start"], 0.62)
        if item["cd_sec"] > 0:
            for k in range(3):
                mix(sfx_bus, tick_hi if k == 2 else tick_lo, item["t_countdown"] + k * 1.0, 0.88)

    seed = (s_idx + 1) * 313 + 7
    bed_bus = synth_story_bed(total_dur, reveal_t, seed)
    master = voice_bus * 0.92 + sfx_bus * 0.85 + bed_bus[:n_samp]
    peak = float(np.max(np.abs(master))) + 1e-9
    master_i16 = np.clip((master / peak) * 0.90 * 32767.0, -32768, 32767).astype(np.int16)

    win = int(SR / FPS)
    env_f = np.zeros(n_frames, dtype=np.float32)
    for fi in range(n_frames):
        s0 = fi * win
        s1 = min(len(voice_bus), s0 + win * 2)
        if s1 > s0:
            env_f[fi] = min(1.0, float(np.sqrt(np.mean(voice_bus[s0:s1] ** 2))) * 5.2)

    bg_p1 = build_phase_backdrop_bgr(theme, story, phase=1, seed=seed)
    bg_p2 = build_phase_backdrop_bgr(theme, story, phase=2, seed=seed)
    stage_mask = make_rounded_mask(STAGE_W, STAGE_H, radius=32)
    stage_edge = (stage_mask[:, :, 0] < 0.995)
    stage_edge_a = stage_mask[stage_edge]
    cd_badges = {k: make_countdown_badge(str(k), is_light) for k in (1, 2, 3)}

    # Pre-bake steady-state background + lower card ONCE per segment (6x faster 60 FPS rendering!)
    for it in timeline:
        base_bg = bg_p1 if it["seg"]["phase"] == 1 else bg_p2
        baked = base_bg.copy()
        cb, ca = it["card"]
        cy0 = CARD_Y
        cy1 = min(H, cy0 + CARD_H)
        ch_act = cy1 - cy0
        if ch_act > 0:
            roi_c = baked[cy0:cy1, :].astype(np.float32)
            baked[cy0:cy1, :] = (roi_c * (1.0 - ca[:ch_act]) + cb[:ch_act] * ca[:ch_act]).astype(np.uint8)
        it["baked_bg"] = baked

    n_seg = len(timeline)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_mp4 = WORK_DIR / f"mq_v3_s{s_idx + 1:02d}_{theme}_{voice_key}_raw.mp4"

    vcodec_args = _get_ffmpeg_vcodec_args()
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        *vcodec_args,
        "-pix_fmt", "yuv420p",
        str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    print(f"[Mystery Quiz PRO v4 DOC | Story #{s_idx + 1:02d} '{story['id']}' | {theme.upper()} | {voice_key.upper()} TR] Rendering 60 FPS ({total_dur:.1f}s)...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            cur = timeline[-1]
            for it in timeline:
                if t_s < it["t_start"] + it["dur"]:
                    cur = it
                    break
            lt = max(0.0, t_s - cur["t_start"])
            idx = cur["idx"]
            prog = min(1.0, lt / max(0.1, cur["dur"]))
            phase = cur["seg"]["phase"]

            in_p = ease_out_cubic(lt / 0.32)
            out_p = 1.0
            if idx < n_seg - 1 and lt > cur["dur"] - 0.20:
                out_p = max(0.0, (cur["dur"] - lt) / 0.20)
            vis_a = in_p * out_p
            steady = (vis_a >= 0.998 and in_p >= 0.998)

            accent_rgb = (196, 52, 46) if (is_light and phase == 1) else ((28, 128, 92) if is_light else ((255, 198, 72) if phase == 1 else (74, 242, 168)))
            accent_bgr = (accent_rgb[2], accent_rgb[1], accent_rgb[0])

            frame = cur["baked_bg"].copy() if steady else (bg_p1.copy() if phase == 1 else bg_p2.copy())

            # 1) LIVE 60 FPS VOX / KURZGESAGT DOCUMENTARY + SENTENCE-SYNCED ANIMATED INFOGRAPHIC STAGE!
            scene_bgr = render_vox_stage(
                cur["spec"], STAGE_W, STAGE_H, lt, prog, is_light, phase
            )

            # Live 3... 2... 1... Comment Countdown overlay right in the center of the visual stage!
            if cur["t_countdown"] > 0 and t_s >= cur["t_countdown"]:
                cd_elapsed = t_s - cur["t_countdown"]
                rem = int(math.ceil(cur["cd_sec"] - cd_elapsed))
                if 1 <= rem <= 3:
                    scx, scy = STAGE_W // 2, STAGE_H // 2
                    frac_digit = 1.0 - (cd_elapsed % 1.0)
                    cv2.ellipse(scene_bgr, (scx, scy), (112, 112), -90, 0, int(360 * frac_digit), accent_bgr, 9, cv2.LINE_AA)
                    bd_b, bd_a = cd_badges[rem]
                    bh, bw = bd_b.shape[:2]
                    x0, y0 = scx - bw // 2, scy - bh // 2
                    roi_bd = scene_bgr[y0:y0 + bh, x0:x0 + bw].astype(np.float32)
                    scene_bgr[y0:y0 + bh, x0:x0 + bw] = (roi_bd * (1.0 - bd_a) + bd_b * bd_a).astype(np.uint8)

            if steady:
                roi_bg = frame[STAGE_Y:STAGE_Y + STAGE_H, STAGE_X:STAGE_X + STAGE_W]
                edge_blend = (roi_bg[stage_edge].astype(np.float32) * (1.0 - stage_edge_a) + scene_bgr[stage_edge].astype(np.float32) * stage_edge_a).astype(np.uint8)
                scene_bgr[stage_edge] = edge_blend
                frame[STAGE_Y:STAGE_Y + STAGE_H, STAGE_X:STAGE_X + STAGE_W] = scene_bgr
            else:
                roi_st = frame[STAGE_Y:STAGE_Y + STAGE_H, STAGE_X:STAGE_X + STAGE_W].astype(np.float32)
                st_a = stage_mask * vis_a
                frame[STAGE_Y:STAGE_Y + STAGE_H, STAGE_X:STAGE_X + STAGE_W] = (
                    roi_st * (1.0 - st_a) + scene_bgr.astype(np.float32) * st_a
                ).astype(np.uint8)
                # 2) LOWER STORY / QUESTION / REVEAL CARD during fade-in / fade-out!
                card_bgr, card_a = cur["card"]
                y_off = int((1.0 - in_p) * 30)
                cy0 = CARD_Y + y_off
                cy1 = min(H, cy0 + CARD_H)
                ch_act = cy1 - cy0
                if ch_act > 0 and vis_a > 0.01:
                    ca_eff = card_a[:ch_act] * vis_a
                    roi_c = frame[cy0:cy1, :].astype(np.float32)
                    frame[cy0:cy1, :] = (roi_c * (1.0 - ca_eff) + card_bgr[:ch_act] * ca_eff).astype(np.uint8)

            # 3) Segmented story progress bar at top!
            seg_w = (W - 144 - (n_seg - 1) * 8) / float(n_seg)
            bar_bg = (210, 206, 198) if is_light else (46, 52, 68)
            for si in range(n_seg):
                sx1 = int(72 + si * (seg_w + 8))
                sx2 = int(sx1 + seg_w)
                cv2.rectangle(frame, (sx1, 78), (sx2, 86), bar_bg, -1)
                if si < idx:
                    cv2.rectangle(frame, (sx1, 78), (sx2, 86), accent_bgr, -1)
                elif si == idx:
                    cv2.rectangle(frame, (sx1, 78), (int(sx1 + seg_w * max(0.04, prog)), 86), accent_bgr, -1)

            # 4) Live audio-driven waveform at y=1518!
            amp_e = float(env_f[fi])
            sx_w = (W - (28 * 8 + 27 * 10)) // 2
            for bi in range(28):
                cd_b = abs(bi - 13.5) / 14.0
                wv = 0.20 + 0.80 * abs(math.sin(t_s * 12.0 + bi * 0.55)) * (0.25 + 0.88 * amp_e)
                amp = (1.0 - 0.50 * cd_b) * wv
                bh = int(8 + amp * 48)
                x0_b = sx_w + bi * 18
                cv2.rectangle(frame, (x0_b, 1518 - bh // 2), (x0_b + 8, 1518 + bh // 2), accent_bgr, -1)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    wav_path = WORK_DIR / f"mq_v3_s{s_idx + 1:02d}_{theme}_{voice_key}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(master_i16.tobytes())

    out_mp4 = OUTPUT_DIR / f"mystery_{s_idx + 1:02d}_{story['id']}_{theme}_{voice_key}_{ts}.mp4"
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

    if auto_advance:
        advance_state(s_idx)

    s_title = (story.get("title") or story.get("hook_headline") or story["id"]).strip()
    dyn_title = f"{s_title} — Doğru Bilebilecek Misin? #shorts"[:96]
    dyn_caption = (
        f"{s_title}! Cevap gelmeden doğru tahmin edebildin mi? Dürüstçe yoruma yaz!\n\n"
        f"#shorts #ilginçbilgiler #bilim #tarih #genelkültür"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "story_id": story["id"], "theme": theme}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"[Mystery Quiz PRO v3] DONE ({total_dur:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
