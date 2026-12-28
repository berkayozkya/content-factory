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
import os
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
from gemini_tts import has_gemini_tts, synthesize_gemini_wav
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

# Symmetrically Centered Optical-Balance Cinema Safe-Zone (x=110..970 -> cx=540 exact, y=226..1520!)
CARD_X, CARD_W = 110, 860
CARD_CX = CARD_X + CARD_W // 2
STAGE_X, STAGE_Y, STAGE_W, STAGE_H = 110, 304, 860, 560
CARD_Y, CARD_H = 884, 492

# Locked 100% Native Istanbul Turkish Neural Voices (Emel + Ahmet — natural +0% human speed, zero speedup!)
NATIVE_TR_VOICES = {
    "emel": ("tr-TR-EmelNeural", "+0%", "-1Hz"),
    "ahmet": ("tr-TR-AhmetNeural", "+0%", "-2Hz"),
}


def tr_upper(s: str) -> str:
    """True Turkish uppercase preserving dotted İ and dotless I (fixes EKSI -> EKSİ, BIR -> BİR!)."""
    return s.replace("i", "İ").replace("ı", "I").upper()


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

async def _gen_tts_with_words(text: str, voice: str, mp3_out: Path, rate: str, pitch: str) -> List[Tuple[str, float, float]]:
    import edge_tts
    kwargs = {"text": text, "voice": voice, "rate": rate, "boundary": "WordBoundary"}
    if pitch:
        kwargs["pitch"] = pitch
    comm = edge_tts.Communicate(**kwargs)
    words: List[Tuple[str, float, float]] = []
    with mp3_out.open("wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                t0 = float(chunk["offset"]) / 1e7
                dur = float(chunk["duration"]) / 1e7
                words.append((str(chunk.get("text", "")), t0, t0 + dur))
    return words


def ensure_tts_wav(text: str, voice_key: str) -> Tuple[Path, List[Tuple[str, float, float]]]:
    # Optional Gemini 3.8 Flash TTS ONLY if explicitly enabled via ENABLE_GEMINI_TTS=1
    if os.environ.get("ENABLE_GEMINI_TTS", "0").strip() == "1" and has_gemini_tts():
        gh = hashlib.md5(f"gemini_tts_v1|{voice_key}|{text}".encode("utf-8")).hexdigest()[:12]
        g_wav = TTS_CACHE / f"gem_{voice_key}_{gh}.wav"
        if g_wav.exists() and g_wav.stat().st_size > 2000:
            return g_wav, []
        g_raw = TTS_CACHE / f"gem_{voice_key}_{gh}_raw.wav"
        if synthesize_gemini_wav(text, g_raw, voice_key=voice_key) is not None:
            af_g = (
                "highpass=f=80,"
                "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB,"
                "areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-42dB,areverse"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
                    "-i", str(g_raw), "-af", af_g,
                    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
                    str(g_wav),
                ],
                check=True,
            )
            g_raw.unlink(missing_ok=True)
            return g_wav, []

    # Priority 2 (Always-Available Unlimited Zero-Key Native TR): Edge-TTS Emel/Ahmet with exact WordBoundary sync!
    v_name, rate, pitch = NATIVE_TR_VOICES.get(voice_key, NATIVE_TR_VOICES["emel"])
    h = hashlib.md5(f"tr_native_v6_wb|{v_name}|{rate}|{pitch}|{text}".encode("utf-8")).hexdigest()[:12]
    wav_p = TTS_CACHE / f"{voice_key}_{h}.wav"
    wb_p = TTS_CACHE / f"{voice_key}_{h}.words.json"
    if wav_p.exists() and wav_p.stat().st_size > 2000 and wb_p.exists():
        try:
            return wav_p, [tuple(x) for x in json.loads(wb_p.read_text(encoding="utf-8"))]
        except Exception:
            pass
    mp3_p = wav_p.with_suffix(".mp3")

    fallback_order = [(v_name, rate, pitch)]
    for k, tup in NATIVE_TR_VOICES.items():
        if tup[0] != v_name:
            fallback_order.append(tup)

    ok = False
    word_bounds: List[Tuple[str, float, float]] = []
    for vn, rt, pt in fallback_order:
        for attempt in range(3):
            try:
                word_bounds = asyncio.run(_gen_tts_with_words(text, vn, mp3_p, rate=rt, pitch=pt))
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
        word_bounds = []

    # Warm broadcast documentary microphone EQ (preserve leading offset so WordBoundary stays +-1ms exact; trim trailing silence only!)
    af = (
        "highpass=f=85,equalizer=f=185:width_type=o:width=1.4:g=2.8,"
        "equalizer=f=3100:width_type=o:width=1.6:g=-1.6,treble=f=7200:g=-1.8,"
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
    wb_p.write_text(json.dumps(word_bounds, ensure_ascii=False), encoding="utf-8")
    return wav_p, word_bounds


def map_body_word_timings(body_text: str, word_bounds: List[Tuple[str, float, float]], d_aud: float) -> List[float]:
    """
    Maps each visible Hormozi body word to its exact start time inside the TTS audio!
    Uses 1:1 WordBoundary timestamps when word counts match, or speech-window character-weighted
    alignment over the real [first_word_start .. last_word_end] speech span when numbers/names differ.
    """
    b_words = [w for w in body_text.strip().split() if w]
    n_b = len(b_words)
    if n_b == 0:
        return []
    if word_bounds and len(word_bounds) == n_b:
        return [float(wb[1]) for wb in word_bounds]
    t0 = float(word_bounds[0][1]) if word_bounds else 0.04
    t1 = float(word_bounds[-1][2]) if word_bounds else max(0.2, d_aud - 0.04)
    span = max(0.15, t1 - t0)
    # Weight each word by spoken syllable/char length (+ extra weight for digits like '1912' / '15')
    weights = []
    for w in b_words:
        digits = sum(ch.isdigit() for ch in w)
        letters = sum(ch.isalpha() for ch in w)
        punct = 1.6 if any(p in w for p in (".", ",", ";", "!", "?")) else 0.0
        weights.append(max(2.0, letters + digits * 2.6 + punct))
    tot_w = sum(weights) or 1.0
    starts = []
    acc = 0.0
    for wt in weights:
        starts.append(t0 + span * (acc / tot_w))
        acc += wt
    return starts


def read_wav_float(wav_p: Path) -> np.ndarray:
    with wave.open(str(wav_p), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def trim_dead_pauses_with_wb(
    aud: np.ndarray,
    word_bounds: List[Tuple[str, float, float]],
    max_gap: float = 0.19,
) -> Tuple[np.ndarray, List[Tuple[str, float, float]]]:
    """
    Studio jump-cut silence truncation: trims awkward 0.8-1.1s TTS dead pauses down to a crisp natural
    0.19s breath with 10ms crossfades while keeping EVERY WordBoundary timestamp +-1ms sample-exact!
    """
    if not word_bounds or len(aud) < SR // 5:
        return aud, word_bounds
    n = len(aud)
    fade_n = int(0.010 * SR)
    keep_chunks = []
    new_wb: List[Tuple[str, float, float]] = []
    cur_in = 0
    total_cut = 0.0

    # Trim excess leading silence (>0.06s) before first spoken word
    first_t0 = float(word_bounds[0][1])
    if first_t0 > 0.06:
        cut_s = int((first_t0 - 0.04) * SR)
        cur_in = min(n, cut_s)
        total_cut += cur_in / float(SR)

    for i, (wtxt, t0, t1) in enumerate(word_bounds):
        new_wb.append((wtxt, max(0.0, t0 - total_cut), max(0.0, t1 - total_cut)))
        if i + 1 < len(word_bounds):
            nxt_t0 = float(word_bounds[i + 1][1])
            gap = nxt_t0 - t1
            if gap > max_gap:
                # Keep 0.09s tail after word i + 0.09s lead-in before word i+1, cut the dead middle!
                cut_a = min(n, int((t1 + 0.09) * SR))
                cut_b = min(n, int((nxt_t0 - 0.09) * SR))
                if cut_b > cut_a + fade_n * 2 and cut_a > cur_in:
                    seg = aud[cur_in:cut_a].copy()
                    if keep_chunks and len(seg) > fade_n:
                        seg[:fade_n] *= np.linspace(0.0, 1.0, fade_n)
                    if len(seg) > fade_n:
                        seg[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
                    keep_chunks.append(seg)
                    cur_in = cut_b
                    total_cut += (cut_b - cut_a) / float(SR)

    tail = aud[cur_in:].copy()
    if keep_chunks and len(tail) > fade_n:
        tail[:fade_n] *= np.linspace(0.0, 1.0, fade_n)
    keep_chunks.append(tail)
    out = np.concatenate(keep_chunks) if keep_chunks else aud
    return out, new_wb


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
    """Clean airy documentary plucked bed (>= 220 Hz, ZERO sub-bass hum!): mysterious minor pluck -> warm major resolve!"""
    n = int((duration + 0.5) * SR)
    chords_pre = [
        (293.66, 349.23, 440.00, 523.25),  # Dm7
        (261.63, 329.63, 392.00, 493.88),  # Cmaj7
        (233.08, 293.66, 349.23, 440.00),  # Bbmaj7
        (220.00, 261.63, 329.63, 392.00),  # Am7
    ]
    chords_post = [
        (261.63, 329.63, 392.00, 523.25),  # C
        (293.66, 392.00, 493.88, 587.33),  # G/D
        (261.63, 349.23, 440.00, 523.25),  # F/C
        (220.00, 329.63, 440.00, 523.25),  # Am
    ]
    out = np.zeros(n, dtype=np.float64)
    step = 0.65
    bar_len = 4.2
    note_dur = 0.58
    mn = int(note_dur * SR)
    tm = np.linspace(0, note_dur, mn, endpoint=False)
    env = (1.0 - np.exp(-tm * 180.0)) * np.exp(-tm * 5.8)

    for si in range(int(duration / step)):
        t0 = si * step
        s0 = int(t0 * SR)
        if s0 >= n:
            break
        is_post = t0 >= reveal_t
        ch_set = chords_post if is_post else chords_pre
        ch = ch_set[(int(t0 // bar_len) + seed) % len(ch_set)]
        f_note = ch[si % len(ch)]
        vel = 0.044 if (si % 2 == 0) else 0.028
        clip = (0.78 * np.sin(2 * np.pi * f_note * tm) + 0.22 * np.sin(2 * np.pi * (f_note * 2.0) * tm) * np.exp(-tm * 10.0)) * env * vel
        s1 = min(n, s0 + mn)
        out[s0:s1] += clip[: s1 - s0]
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
        "pad_after": 0.18,
    })
    for b in p1["beats"]:
        segs.append({
            "kind": "beat",
            "phase": 1,
            "tag": b["tag"],
            "headline": b["headline"],
            "body": b["body"],
            "tts": b["tts"],
            "pad_after": 0.18,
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
        "countdown_sec": 2.4,   # Natural 3... 2... 1... comment pause AFTER voice finishes asking!
        "pad_after": 0.15,
    })

    # PHASE 2: "YAZDIYSAN CEVABI VERİYORUM!" -> BÜYÜK CEVAP + HİKAYENİN KALANI
    segs.append({
        "kind": "reveal",
        "phase": 2,
        "tag": p2["reveal_tag"],
        "headline": p2["reveal_title"],
        "body": "",
        "options": p1.get("options", []) if story["mode"] == "abc" else [],
        "correct_opt": p1.get("correct_opt", ""),
        "tts": "Yazdıysan, cevabı veriyorum! " + p2["tts_reveal"],
        "pad_after": 0.22,
    })

    for idx, b in enumerate(p2["beats"]):
        is_last = idx == len(p2["beats"]) - 1
        outro = " Doğru bildin mi? Yorumlara yaz!" if is_last else ""
        segs.append({
            "kind": "beat",
            "phase": 2,
            "tag": b["tag"],
            "headline": b["headline"],
            "body": b["body"] + outro,
            "tts": b["tts"] + outro,
            "pad_after": 0.50 if is_last else 0.18,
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
    """Pre-renders Universal Safe-Zone BGR backdrop (y=136..1342, x=64..924 clear of Shorts/Reels UI!)."""
    cta = "VİDEOYU DURDUR — TAHMİNİNİ YORUMA YAZ!" if phase == 1 else "DOĞRU BİLDİN Mİ? YORUMA YAZ • TAKİP ET!"
    pill = f"GİZEM DOSYASI  •  {story['category']}" if phase == 1 else "GERÇEK CEVAP  •  HİKAYENİN KALANI"

    if theme == "dossier":
        bg = make_paper_canvas((246, 241, 232), grain=1.9, seed=seed)
        ink = (24, 22, 20)
        accent = (196, 52, 46) if phase == 1 else (28, 128, 92)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f_p = font("mono", 20)
        pbb = d.textbbox((0, 0), pill, font=f_p)
        pw = min(CARD_W, (pbb[2] - pbb[0]) + 48)
        d.rounded_rectangle([CARD_X, 246, CARD_X + pw, 288], radius=21, fill=(*accent, 255))
        draw_centered_text(d, CARD_X + pw // 2, 255, pill, f_p, (255, 255, 255, 255))
        d.rounded_rectangle([STAGE_X - 2, STAGE_Y - 2, STAGE_X + STAGE_W + 2, STAGE_Y + STAGE_H + 2], radius=28, outline=(*accent, 185), width=3)
        d.rounded_rectangle([CARD_X, 1446, CARD_X + CARD_W, 1520], radius=37, fill=(*ink, 245))
        f_cta, _ = fit_wrapped_lines(d, cta, "mono", 21, 16, CARD_W - 60, 1)
        draw_centered_text(d, CARD_CX, 1470, cta, f_cta, (250, 246, 238, 255))
        bg.alpha_composite(ov)
    else:
        orb1 = (255, 178, 56) if phase == 1 else (48, 226, 156)
        orb2 = (145, 58, 230) if phase == 1 else (42, 168, 255)
        bg = make_studio_canvas(W, H, orb1_rgb=orb1, orb2_rgb=orb2, dot_grid=True, seed=seed)
        accent = (255, 198, 72) if phase == 1 else (74, 242, 168)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f_p = font("mono", 20)
        pbb = d.textbbox((0, 0), pill, font=f_p)
        pw = min(CARD_W, (pbb[2] - pbb[0]) + 54)
        d.rounded_rectangle([CARD_CX - pw // 2, 246, CARD_CX + pw // 2, 290], radius=22, fill=(14, 18, 28, 225), outline=(*accent, 235), width=2)
        draw_centered_text(d, CARD_CX, 256, pill, f_p, (*accent, 255))
        d.rounded_rectangle([STAGE_X - 2, STAGE_Y - 2, STAGE_X + STAGE_W + 2, STAGE_Y + STAGE_H + 2], radius=28, outline=(*accent, 185), width=3)
        d.rounded_rectangle([CARD_X, 1446, CARD_X + CARD_W, 1520], radius=37, fill=(14, 18, 28, 234), outline=(*accent, 220), width=3)
        f_cta, _ = fit_wrapped_lines(d, cta, "mono", 21, 16, CARD_W - 60, 1)
        draw_centered_text(d, CARD_CX, 1470, cta, f_cta, (250, 252, 255, 255))
        bg.alpha_composite(ov)

    return np.asarray(bg.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()


def build_hormozi_word_sprites(text: str, phase: int, is_light: bool) -> List[Tuple[np.ndarray, np.ndarray]]:
    """
    Pre-renders crisp Hormozi-style 3-word karaoke captions highlighting each active word in
    neon yellow (#FFE600) or neon green (#22FF66) with bold dark stroke (6.15M BilgiProfessor style!).
    Returns one RGBA sprite per spoken word (indexed by word_idx).
    """
    words = [w for w in text.strip().split() if w]
    if not words:
        return []
    box_w, box_h = CARD_W - 64, 185
    active_col = (255, 230, 0, 255) if phase == 1 else (34, 255, 102, 255)
    if is_light:
        active_col = (212, 42, 46, 255) if phase == 1 else (18, 148, 86, 255)
    idle_col = (28, 26, 24, 235) if is_light else (248, 250, 255, 245)
    stroke_col = (255, 255, 255, 220) if is_light else (10, 12, 18, 255)
    f_cap = font("display", 52)

    sprites = []
    chunk_sz = 3
    for wi in range(len(words)):
        ch_start = (wi // chunk_sz) * chunk_sz
        chunk = words[ch_start : ch_start + chunk_sz]
        local_active = wi - ch_start

        im = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # Auto-fit chunk font width cleanly inside box_w using TRUE Turkish uppercase!
        f_use = f_cap
        full_s = tr_upper(" ".join(chunk))
        for sz in (54, 48, 42, 36):
            f_try = font("display", sz)
            bb = d.textbbox((0, 0), full_s, font=f_try)
            if (bb[2] - bb[0]) <= box_w - 30:
                f_use = f_try
                break

        # Measure each word width + space to center the 3-word line cleanly
        sp_w = d.textbbox((0, 0), " ", font=f_use)[2] + 6
        ws = []
        tot_w = 0
        for ci, w_txt in enumerate(chunk):
            wu = tr_upper(w_txt)
            bb = d.textbbox((0, 0), wu, font=f_use)
            ww = bb[2] - bb[0]
            ws.append((wu, ww))
            tot_w += ww + (sp_w if ci > 0 else 0)

        cur_x = (box_w - tot_w) // 2
        cy_txt = (box_h - f_use.size) // 2 - 4
        for ci, (wu, ww) in enumerate(ws):
            is_act = (ci == local_active)
            col = active_col if is_act else idle_col
            if is_act:
                # Subtle glowing highlight pill behind active word!
                pill_bg = (255, 230, 0, 42) if (not is_light and phase == 1) else ((34, 255, 102, 42) if not is_light else (255, 220, 90, 95))
                d.rounded_rectangle([cur_x - 12, cy_txt - 8, cur_x + ww + 12, cy_txt + f_use.size + 14], radius=14, fill=pill_bg)
            d.text((cur_x, cy_txt), wu, font=f_use, fill=col, stroke_width=4, stroke_fill=stroke_col)
            cur_x += ww + sp_w

        arr = np.asarray(im, dtype=np.float32)
        a = arr[:, :, 3:4] / 255.0
        sprites.append((arr[:, :, [2, 1, 0]] * a, 1.0 - a))
    return sprites


def render_segment_card(seg: dict, theme: str) -> Tuple[np.ndarray, np.ndarray]:
    """Pre-renders Universal Safe-Zone lower story card (W x CARD_H) — body replaced by live Hormozi captions!"""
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
    px1, py1, px2, py2 = CARD_X, 6, CARD_X + CARD_W, CARD_H - 6
    if kind == "reveal":
        fill_c = (20, 56, 44, 245) if not is_light else (232, 248, 240, 255)
        edge_c = (74, 242, 168, 255) if not is_light else (28, 128, 92, 255)
        d.rounded_rectangle([px1, py1, px2, py2], radius=28, fill=fill_c, outline=edge_c, width=4)
    else:
        d.rounded_rectangle([px1, py1, px2, py2], radius=28, fill=card_fill, outline=card_edge, width=3)

    tag = seg["tag"]
    f_tag = font("mono", 21)
    tbb = d.textbbox((0, 0), tag, font=f_tag)
    tw = (tbb[2] - tbb[0]) + 44
    d.rounded_rectangle([CARD_CX - tw // 2, py1 + 22, CARD_CX + tw // 2, py1 + 64], radius=21, fill=(*accent, 38), outline=(*accent, 210), width=2)
    draw_centered_text(d, CARD_CX, py1 + 32, tag, f_tag, (*accent, 255))

    opts = seg.get("options", [])
    hl_family = "display" if kind in ("hook", "reveal", "beat") else "serif"
    hl_max = 50 if (kind == "reveal" and not opts) else (40 if opts else 44)
    f_hl, hl_lines = fit_wrapped_lines(d, seg["headline"], hl_family, hl_max, 26, CARD_W - 76, 2)
    hl_color = (*accent, 255) if kind == "reveal" else (*ink, 255)

    cur_y = py1 + 82
    lh = int(f_hl.size * 1.18)
    for ln in hl_lines:
        draw_centered_text(d, CARD_CX, cur_y, ln, f_hl, hl_color)
        cur_y += lh

    cur_y += 12
    d.line([(CARD_CX - 100, cur_y), (CARD_CX + 100, cur_y)], fill=(*accent, 190), width=3)
    cur_y += 18

    if opts:
        correct_opt = seg.get("correct_opt", "")
        opt_h = 68
        opt_gap = 10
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
            d.rounded_rectangle([px1 + 32, oy1, px2 - 32, oy2], radius=16, fill=bfill, outline=bedge, width=3 if is_win else 2)
            f_opt, opt_lns = fit_wrapped_lines(d, opt_txt, "ui_bold", 25, 18, CARD_W - 110, 2)
            if len(opt_lns) == 1:
                draw_centered_text(d, CARD_CX, oy1 + (opt_h - f_opt.size) // 2 - 2, opt_lns[0], f_opt, tcol)
            else:
                draw_centered_text(d, CARD_CX, oy1 + 8, opt_lns[0], f_opt, tcol)
                draw_centered_text(d, CARD_CX, oy1 + 36, opt_lns[1], f_opt, tcol)
    elif kind == "question":
        draw_centered_text(d, CARD_CX, cur_y + 4, "?", font("display", 104), (*accent, 235))
        draw_centered_text(d, CARD_CX, cur_y + 128, "VİDEOYU DURDUR & YORUMA YAZ!", font("mono", 23), (*muted, 240))
        draw_centered_text(d, CARD_CX, cur_y + 162, "CEVAP AZ SONRA GELİYOR...", font("mono", 20), (*accent, 245))
    elif kind == "reveal":
        draw_centered_text(d, CARD_CX, cur_y + 38, "YAZDIYSAN İŞTE GERÇEK HİKAYE...", font("mono", 23), (*muted, 240))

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
    t_cur = 0.15
    timeline = []
    reveal_t = 30.0
    for idx, sg in enumerate(segs):
        wav_p, word_bounds = ensure_tts_wav(sg["tts"], voice_key)
        # Keep 100% natural TTS speech cadence & pauses intact (NEVER speed up or truncate pauses!)
        aud = read_wav_float(wav_p)
        d_aud = len(aud) / float(SR)
        cd_sec = float(sg.get("countdown_sec", 0.0))
        seg_dur = 0.08 + d_aud + cd_sec + float(sg["pad_after"])
        if sg["kind"] == "reveal":
            reveal_t = t_cur
        hormozi_sprites = (
            build_hormozi_word_sprites(sg["body"], sg["phase"], is_light)
            if (sg.get("body") and not sg.get("options"))
            else []
        )
        word_starts = map_body_word_timings(sg.get("body", ""), word_bounds, d_aud) if hormozi_sprites else []
        timeline.append({
            "idx": idx,
            "seg": sg,
            "spec": doc_specs[idx],
            "card": render_segment_card(sg, theme),
            "hormozi": hormozi_sprites,
            "word_starts": word_starts,
            "d_aud": d_aud,
            "audio": aud,
            "t_start": t_cur,
            "t_voice": t_cur + 0.04,
            "t_countdown": (t_cur + 0.04 + d_aud + 0.04) if cd_sec > 0 else -1.0,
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
            step_cd = item["cd_sec"] / 3.0
            for k in range(3):
                mix(sfx_bus, tick_hi if k == 2 else tick_lo, item["t_countdown"] + k * step_cd, 0.88)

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
                step_cd = cur["cd_sec"] / 3.0
                rem = int(math.ceil((cur["cd_sec"] - cd_elapsed) / max(0.1, step_cd)))
                if 1 <= rem <= 3:
                    scx, scy = STAGE_W // 2, STAGE_H // 2
                    frac_digit = 1.0 - ((cd_elapsed % step_cd) / max(0.1, step_cd))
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

            # 2b) Exact WordBoundary-Synced Hormozi Neon Active Captions tucked snugly inside lower card!
            hz = cur.get("hormozi") or []
            if hz and vis_a > 0.25:
                v_elapsed = max(0.0, t_s - cur["t_voice"])
                w_starts = cur.get("word_starts") or []
                if w_starts and len(w_starts) == len(hz):
                    w_idx = 0
                    for wi_k, ws_t in enumerate(w_starts):
                        if v_elapsed >= ws_t:
                            w_idx = wi_k
                        else:
                            break
                else:
                    v_frac = min(0.999, v_elapsed / max(0.15, cur["d_aud"]))
                    w_idx = min(len(hz) - 1, int(v_frac * len(hz)))
                hb, ha = hz[w_idx]
                hh, hw = hb.shape[:2]
                hx0, hy0 = CARD_X + 32, CARD_Y + 258
                roi_hz = frame[hy0 : hy0 + hh, hx0 : hx0 + hw]
                frame[hy0 : hy0 + hh, hx0 : hx0 + hw] = (roi_hz.astype(np.float32) * ha + hb).astype(np.uint8)

            # 3) Segmented story progress bar inside Safe Zone (y=226..234)!
            seg_w = (CARD_W - (n_seg - 1) * 6) / float(n_seg)
            bar_bg = (210, 206, 198) if is_light else (46, 52, 68)
            for si in range(n_seg):
                sx1 = int(CARD_X + si * (seg_w + 6))
                sx2 = int(sx1 + seg_w)
                cv2.rectangle(frame, (sx1, 226), (sx2, 234), bar_bg, -1)
                if si < idx:
                    cv2.rectangle(frame, (sx1, 226), (sx2, 234), accent_bgr, -1)
                elif si == idx:
                    cv2.rectangle(frame, (sx1, 226), (int(sx1 + seg_w * max(0.04, prog)), 234), accent_bgr, -1)

            # 4) Live audio-driven waveform cleanly centered between card & bottom CTA (y=1408)!
            amp_e = float(env_f[fi])
            sx_w = CARD_CX - (24 * 8 + 23 * 10) // 2
            for bi in range(24):
                cd_b = abs(bi - 11.5) / 12.0
                wv = 0.20 + 0.80 * abs(math.sin(t_s * 12.0 + bi * 0.55)) * (0.25 + 0.88 * amp_e)
                amp = (1.0 - 0.50 * cd_b) * wv
                bh = int(6 + amp * 34)
                x0_b = sx_w + bi * 18
                cv2.rectangle(frame, (x0_b, 1408 - bh // 2), (x0_b + 8, 1408 + bh // 2), accent_bgr, -1)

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

    p1_hook = ((story.get("part1") or {}).get("hook") or "").strip().rstrip(".")
    raw_t = (story.get("title") or story.get("hook_headline") or story["id"]).strip()
    # Prefer natural-case curiosity-gap hook over ALL-CAPS label for higher Shorts/Reels CTR!
    if p1_hook and 18 <= len(p1_hook) <= 78:
        base_t = p1_hook
    else:
        tr_low = raw_t.replace("I", "ı").replace("İ", "i").lower()
        base_t = " ".join((w[0].replace("i", "İ").replace("ı", "I").upper() + w[1:]) if w else "" for w in tr_low.split())
    suffix = " #shorts" if "?" in base_t else " — Doğru Bilebilecek Misin? #shorts"
    dyn_title = f"{base_t[:86]}{suffix}"[:96]
    dyn_caption = (
        f"{base_t}! Cevap gelmeden doğru tahmin edebildin mi? Dürüstçe yoruma yaz!\n\n"
        f"#shorts #ilginçbilgiler #bilim #tarih #genelkültür"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "story_id": story["id"], "theme": theme}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"[Mystery Quiz PRO v3] DONE ({total_dur:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
