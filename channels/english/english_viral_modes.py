"""
Viral English Alt-Formats Engine for 30 Saniye İngilizce (7.36M iMessage Bubbles + 1.27M 6s Cheat-Sheet!)
(content-factory/channels/english/english_viral_modes.py)

Provides the two proven multi-million-view Turkish English Shorts formats from our forensic research:
  1) --mode imessage   : 15-18s 🇹🇷 vs 🇺🇸 left/right iMessage speech-bubble rapid dialogue (7.36M Çilem Akar style!)
  2) --mode cheatsheet : 6.0s 3-column 'Kaydet/Durdur' lined-notebook table (İngilizcesi | Türkçesi | Okunuşu — 1.27M Fehmi Hoca style!)
Both strictly inside the Universal Safe Zone (x=64..924, y=144..1342) and emit dynamic .meta.json!
"""
import argparse
import datetime
import json
import math
import random
import subprocess
import sys
import wave
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))
if str(CHANNEL_DIR) not in sys.path:
    sys.path.insert(0, str(CHANNEL_DIR))

from daily_english_pro import (
    HOST_VOICE_MAP,
    OUTPUT_DIR,
    SR,
    WORK_DIR,
    ensure_tts_wav,
    fit_font,
    make_paper_canvas,
    peek_next_episode,
    commit_episode,
    read_wav_float,
    select_episode_items,
    synth_reveal_chime,
    synth_warm_bed,
)
from cheatsheet_bank import CHEATSHEET_PAGES, LEVEL_COLORS
from idioms_bank import CATEGORIES, IDIOMS_BANK
from imessage_bank import IMESSAGE_PACKS
from pro_ui import draw_centered_text, font
from vps_codec import get_vcodec_args

FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
W, H, FPS = 1080, 1920, 60


def _circle_flag(iso2: str, diam: int = 58) -> Image.Image:
    p = FLAGS_DIR / f"{iso2}.png"
    if p.exists():
        im = Image.open(p).convert("RGB")
        sw, sh = im.size
        s = min(sw, sh)
        im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((diam, diam), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        im = Image.new("RGBA", (diam, diam), (220, 42, 52, 255) if iso2 == "tr" else (42, 98, 224, 255))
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
    f = 420.0 + 520.0 * (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (1.0 - np.exp(-t * 360.0)) * np.exp(-t * 36.0) * 0.42


def _fit_cell(d: ImageDraw.ImageDraw, txt: str, role: str, max_sz: int, max_w: int, min_sz: int = 15):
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
    """14-18s pure iOS Light Mode 🇹🇷 vs 🇺🇸 4-pair iMessage bubbles with typing indicator (7.36M Çilem Akar style!)."""
    host_voice = HOST_VOICE_MAP.get(voice_key, "en-US-BrianMultilingualNeural")
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Prioritize the 16 curated viral daily-reaction packs, then seamlessly weave 4-pair idiom packs for 48+ unique episodes!
    n_curated = len(IMESSAGE_PACKS)
    if (ep - 1) % 3 != 2:
        # 2 out of 3 episodes use the punchy daily-reaction packs (7.36M formula!)
        pk = IMESSAGE_PACKS[(ep - 1) % n_curated]
        cat_key = pk["id"]
        cat_tag = pk["tag"]
        hook_title = pk["header"]
        raw_pairs = [{"meaning": tr, "phrase": en, "phonetic": ph} for tr, en, ph in pk["pairs"]]
    else:
        cat_key, raw_pairs = select_episode_items(ep, category="auto", count=4)
        cat_tag = CATEGORIES[cat_key]["header_tag"]
        hook_title = "BUNLARI İNGİLİZCE NASIL DERSİN?"

    # Prepare 4 crisp TR -> typing(...) -> EN audio pairs (~14-18s total!)
    typing_dur = 0.42
    pairs = []
    t_cur = 0.18
    for idx, it in enumerate(raw_pairs):
        tr_prompt = it["meaning"]
        w_tr = ensure_tts_wav(tr_prompt, host_voice, is_tr=True)
        w_en = ensure_tts_wav(it["phrase"], host_voice, is_tr=False)
        a_tr = read_wav_float(w_tr)
        a_en = read_wav_float(w_en)
        d_tr = len(a_tr) / float(SR)
        d_en = len(a_en) / float(SR)
        t_tr_in = t_cur
        t_typ_in = t_tr_in + d_tr + 0.14
        t_en_in = t_typ_in + typing_dur
        dur = (t_en_in - t_tr_in) + d_en + 0.52
        pairs.append({
            "idx": idx, "item": it, "tr_text": tr_prompt,
            "t_tr": t_tr_in, "t_typ": t_typ_in, "t_en": t_en_in,
            "a_tr": a_tr, "a_en": a_en,
        })
        t_cur += dur

    total_dur = round(t_cur + 0.90, 2)
    n_frames = int(math.ceil(total_dur * FPS))
    n_samp = int((total_dur + 0.5) * SR)
    voice_bus = np.zeros(n_samp, dtype=np.float64)
    sfx_bus = np.zeros(n_samp, dtype=np.float64)
    pop = _synth_pop_bubble()
    chime = synth_reveal_chime()

    def mix(buf, clip, t0, g=1.0):
        s0 = int(t0 * SR)
        s1 = min(len(buf), s0 + len(clip))
        if s0 < len(buf) and s1 > s0:
            buf[s0:s1] += clip[: s1 - s0] * g

    for pr in pairs:
        mix(sfx_bus, pop, pr["t_tr"], 0.85)
        mix(voice_bus, pr["a_tr"], pr["t_tr"] + 0.04, 0.96)
        mix(sfx_bus, pop, pr["t_en"], 0.65)
        mix(sfx_bus, chime, pr["t_en"] + 0.02, 0.55)
        mix(voice_bus, pr["a_en"], pr["t_en"] + 0.05, 0.98)

    bed = synth_warm_bed(total_dur, seed=ep * 17 + 3)
    master = voice_bus * 0.92 + sfx_bus * 0.82 + bed[:n_samp]
    peak = float(np.max(np.abs(master))) + 1e-9
    master_i16 = np.clip((master / peak) * 0.90 * 32767.0, -32768, 32767).astype(np.int16)

    # Pure Crisp iOS Light Mode Backdrop (clean soft cool-white canvas!)
    bg = make_paper_canvas((244, 246, 250), grain=1.0, seed=ep * 29)
    card_x, card_w = 64, 860
    cx = card_x + card_w // 2
    ink = (22, 24, 30)
    terra = (212, 62, 42)
    imsg_blue = (0, 122, 255)    # Authentic iOS Light Mode iMessage Blue (#007AFF)
    imsg_gray = (233, 233, 235)  # Authentic iOS Light Mode Incoming Gray (#E9E9EB)

    ov0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(ov0)

    # Top Safe-Zone Hook Pill (y=138..208)
    d0.rounded_rectangle([card_x, 138, card_x + card_w, 208], radius=22, fill=(*terra, 252))
    f_hk = _fit_cell(d0, hook_title, "display", 35, card_w - 40, min_sz=22)
    draw_centered_text(d0, cx, 155, hook_title, f_hk, (255, 255, 255, 255))

    # Crisp White iOS Light Mode Chat Frame (y=222..1254)
    d0.rounded_rectangle([card_x, 222, card_x + card_w, 1254], radius=30, fill=(255, 255, 255, 255), outline=(212, 216, 226, 255), width=3)
    # Realistic iOS iMessage Contact Header Bar inside top of frame (y=222..294)
    d0.rounded_rectangle([card_x + 2, 224, card_x + card_w - 2, 294], radius=28, fill=(246, 247, 250, 255))
    d0.rectangle([card_x + 2, 268, card_x + card_w - 2, 294], fill=(246, 247, 250, 255))
    d0.line([(card_x + 4, 294), (card_x + card_w - 4, 294)], fill=(224, 226, 232, 255), width=2)
    # "< Mesajlar" back button on left
    d0.text((card_x + 24, 246), "< Mesajlar", font=font("ui_bold", 22), fill=(*imsg_blue, 255))
    # Centered Contact Name + green online dot
    draw_centered_text(d0, cx, 234, "Native Friend", font("ui_bold", 24), (*ink, 255))
    d0.ellipse([cx - 56, 267, cx - 44, 279], fill=(42, 198, 92, 255))
    d0.text((cx - 38, 263), "Çevrimiçi", font=font("ui_semi", 17), fill=(96, 104, 118, 255))
    # Category pill on right of header bar
    f_tg = _fit_cell(d0, cat_tag, "mono", 15, 196, min_sz=11)
    tbb = d0.textbbox((0, 0), cat_tag, font=f_tg)
    tw_tag = (tbb[2] - tbb[0]) + 22
    d0.rounded_rectangle([card_x + card_w - tw_tag - 18, 242, card_x + card_w - 18, 274], radius=14, fill=(232, 238, 250, 255))
    draw_centered_text(d0, card_x + card_w - 18 - tw_tag // 2, 249, cat_tag, f_tg, (*imsg_blue, 255))

    # Bottom CTA pill (y=1274..1346, 100% inside Safe Zone!)
    d0.rounded_rectangle([card_x, 1274, card_x + card_w, 1346], radius=36, fill=(*ink, 248))
    draw_centered_text(d0, cx, 1297, "KAÇ TANESİNİ BİLİYORDUN? YORUMA YAZ + KAYDET!", font("ui_bold", 21), (255, 220, 72, 255))
    bg.alpha_composite(ov0)

    fl_tr = _circle_flag("tr", diam=50)
    fl_us = _circle_flag("us", diam=50)

    # Pre-render 4 stacked left (TR gray) + right (EN iOS blue) iMessage bubble sprites!
    # Vertical slot pitch = 232px (y=310..1224 -> 4 pairs fit cleanly inside frame with generous breathing room!)
    bubble_layers = []
    for i, pr in enumerate(pairs):
        y_base = 310 + i * 232
        it = pr["item"]

        # Left incoming bubble (TR light gray + circular TR flag)
        b_tr = Image.new("RGBA", (W, 96), (0, 0, 0, 0))
        d_tr = ImageDraw.Draw(b_tr)
        bx1, bx2 = card_x + 92, card_x + 586
        d_tr.rounded_rectangle([bx1, 6, bx2, 84], radius=24, fill=(*imsg_gray, 255))
        d_tr.polygon([(bx1 + 6, 64), (bx1 - 14, 82), (bx1 + 24, 82)], fill=(*imsg_gray, 255))
        f_t = _fit_cell(d_tr, pr["tr_text"], "ui_bold", 32, (bx2 - bx1) - 44, min_sz=18)
        t_bb = d_tr.textbbox((0, 0), pr["tr_text"], font=f_t)
        draw_centered_text(d_tr, (bx1 + bx2) // 2, 6 + (78 - (t_bb[3] - t_bb[1])) // 2 - 2, pr["tr_text"], f_t, (*ink, 255))
        b_tr.alpha_composite(fl_tr, dest=(card_x + 22, 18))

        # Right outgoing bubble (EN iOS blue + circular US flag + phonetic!)
        b_en = Image.new("RGBA", (W, 126), (0, 0, 0, 0))
        d_en = ImageDraw.Draw(b_en)
        ex1, ex2 = card_x + 258, card_x + card_w - 92
        d_en.rounded_rectangle([ex1, 4, ex2, 114], radius=24, fill=(*imsg_blue, 255))
        d_en.polygon([(ex2 - 6, 94), (ex2 + 14, 112), (ex2 - 24, 112)], fill=(*imsg_blue, 255))
        f_e = _fit_cell(d_en, it["phrase"], "display", 37, (ex2 - ex1) - 40, min_sz=20)
        draw_centered_text(d_en, (ex1 + ex2) // 2, 18, it["phrase"], f_e, (255, 255, 255, 255))
        f_ph = _fit_cell(d_en, it["phonetic"], "mono", 20, (ex2 - ex1) - 36, min_sz=14)
        draw_centered_text(d_en, (ex1 + ex2) // 2, 72, it["phonetic"], f_ph, (214, 236, 255, 248))
        b_en.alpha_composite(fl_us, dest=(card_x + card_w - 78, 32))

        bubble_layers.append((y_base, pr["t_tr"], b_tr, y_base + 94, pr["t_typ"], pr["t_en"], b_en))

    raw_mp4 = WORK_DIR / f"eng_imsg_ep{ep}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[Daily English iMessage 4-Pair Light | {cat_key} | Ep #{ep}] Rendering 60 FPS ({total_dur:.1f}s)...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            canvas = bg.copy()
            for y1, t1, l1, y2, t_typ, t2, l2 in bubble_layers:
                # Incoming TR bubble
                if t_s >= t1:
                    p = min(1.0, (t_s - t1) / 0.20)
                    e = 1.0 - (1.0 - p) ** 3
                    y_off = int((1.0 - e) * 20)
                    if e >= 0.99:
                        canvas.alpha_composite(l1, dest=(0, y1))
                    else:
                        tmp = l1.copy()
                        tmp.putalpha(tmp.split()[3].point(lambda px: int(px * e)))
                        canvas.alpha_composite(tmp, dest=(0, y1 + y_off))

                # Animated iMessage "..." typing indicator right before EN bubble drops!
                if t_typ <= t_s < t2:
                    ovt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    dt_d = ImageDraw.Draw(ovt)
                    tx2 = card_x + card_w - 92
                    tx1 = tx2 - 126
                    dt_d.rounded_rectangle([tx1, y2 + 12, tx2, y2 + 72], radius=24, fill=(226, 236, 252, 255))
                    dt_d.polygon([(tx2 - 6, y2 + 54), (tx2 + 12, y2 + 70), (tx2 - 22, y2 + 70)], fill=(226, 236, 252, 255))
                    phase = (t_s - t_typ) * 9.0
                    for dk in range(3):
                        bounce = math.sin(phase - dk * 1.1)
                        dy = int(-bounce * 5)
                        al_d = int(125 + 125 * (0.5 + 0.5 * bounce))
                        cx_d = tx1 + 34 + dk * 29
                        dt_d.ellipse([cx_d - 8, y2 + 34 + dy, cx_d + 8, y2 + 50 + dy], fill=(*imsg_blue, al_d))
                    ovt.alpha_composite(fl_us, dest=(card_x + card_w - 78, y2 + 14))
                    canvas.alpha_composite(ovt)

                # Outgoing EN bubble
                if t_s >= t2:
                    p = min(1.0, (t_s - t2) / 0.20)
                    e = 1.0 - (1.0 - p) ** 3
                    y_off = int((1.0 - e) * 20)
                    if e >= 0.99:
                        canvas.alpha_composite(l2, dest=(0, y2))
                    else:
                        tmp = l2.copy()
                        tmp.putalpha(tmp.split()[3].point(lambda px: int(px * e)))
                        canvas.alpha_composite(tmp, dest=(0, y2 + y_off))

            bgr = np.asarray(canvas.convert("RGB"), dtype=np.uint8)[:, :, ::-1]
            proc.stdin.write(bgr.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    wav_path = WORK_DIR / f"eng_imsg_ep{ep}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(master_i16.tobytes())

    out_mp4 = OUTPUT_DIR / f"daily_english_imessage_{cat_key}_ep{ep:02d}_{ts}.mp4"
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
        json.dumps({"title": dyn_title, "caption": dyn_caption, "mode": "imessage", "category": cat_key}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Daily English iMessage 4-Pair Light | {cat_key} | Ep #{ep}] DONE ({total_dur:.1f}s) -> {out_mp4}")
    return out_mp4


def render_cheatsheet_mode(ep: int) -> Path:
    """6.0-second 'Kaydet/Durdur' 3-Column Spiral-Notebook Cheat-Sheet with CEFR Level Badge (1.27M Fehmi Hoca Formula!)."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Prioritize the 20 curated level/topic-tagged sheets (200 practical words), then weave idiom sheets!
    n_curated = len(CHEATSHEET_PAGES)
    if (ep - 1) % 3 != 2:
        pg = CHEATSHEET_PAGES[(ep - 1) % n_curated]
        sheet_id = pg["id"]
        lvl = pg["level"]
        sheet_title = pg["title"]
        rows = pg["rows"]  # list of (en, tr, ph)
    else:
        cat_keys = list(CATEGORIES.keys())
        cat_key = cat_keys[(ep - 1) % len(cat_keys)]
        pool = [c for c in IDIOMS_BANK if c.get("category") == cat_key]
        start = ((ep - 1) * 10) % len(pool)
        sheet_id = cat_key
        lvl = "B1" if cat_key in ("business_idioms", "phrasal_verbs") else "GÜNLÜK"
        sheet_title = CATEGORIES[cat_key]["header_tag"]
        rows = [(pool[(start + i) % len(pool)]["phrase"], pool[(start + i) % len(pool)]["meaning"], pool[(start + i) % len(pool)]["phonetic"].strip("/ ")) for i in range(10)]

    lvl_rgb = LEVEL_COLORS.get(lvl, (212, 46, 48))
    duration = 6.0
    n_frames = int(round(duration * FPS))
    card_x, card_w = 64, 860
    cx = card_x + card_w // 2

    bg = make_paper_canvas((248, 245, 238), grain=1.2, seed=ep * 13)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Notebook sheet frame inside Safe Zone (x=72..924, y=142..1246) with soft shadow!
    sheet_x1, sheet_x2 = card_x + 12, card_x + card_w
    d.rounded_rectangle([sheet_x1 + 6, 148, sheet_x2 + 6, 1252], radius=22, fill=(24, 28, 36, 26))
    d.rounded_rectangle([sheet_x1, 142, sheet_x2, 1246], radius=22, fill=(255, 255, 255, 255), outline=(202, 198, 188, 255), width=3)

    # Authentic Vertical Margin Line (pinkish-red notebook rule next to spiral holes!)
    d.line([(sheet_x1 + 36, 145), (sheet_x1 + 36, 1243)], fill=(236, 165, 165, 155), width=2)

    # Realistic Brushed Metallic Spiral Binding Rings along left edge (13 crisp rings, zero text overlap!)
    for ri_sp in range(13):
        ry_sp = 186 + ri_sp * 84
        # Punched notebook paper hole
        d.ellipse([sheet_x1 + 10, ry_sp - 9, sheet_x1 + 28, ry_sp + 9], fill=(224, 220, 212, 255), outline=(175, 170, 162, 255), width=2)
        # Double metallic wire spiral arch bridging from left margin into punched hole
        d.rounded_rectangle([card_x - 10, ry_sp - 7, sheet_x1 + 22, ry_sp + 5], radius=6, fill=(104, 112, 126, 255), outline=(66, 72, 84, 255), width=2)
        d.line([(card_x - 4, ry_sp - 3), (sheet_x1 + 16, ry_sp - 3)], fill=(228, 234, 244, 240), width=2)

    # Top Header Row inside Sheet (y=156..218): Crisp CEFR Level Badge Pill + Sheet Title!
    content_x1 = sheet_x1 + 46
    content_x2 = sheet_x2 - 18
    # Level badge pill on top-left of header (e.g. 'A1', 'B1', 'GÜNLÜK')
    lvl_w = 104 if len(lvl) <= 2 else 148
    d.rounded_rectangle([content_x1, 158, content_x1 + lvl_w, 208], radius=14, fill=(*lvl_rgb, 255))
    draw_centered_text(d, content_x1 + lvl_w // 2, 169, lvl, font("display", 26 if len(lvl) <= 2 else 22), (255, 255, 255, 255))

    # Bold Sheet Title centered in remaining top header area
    title_x1 = content_x1 + lvl_w + 14
    title_cx = (title_x1 + content_x2) // 2
    f_hdr = _fit_cell(d, sheet_title, "display", 32, (content_x2 - title_x1) - 10, min_sz=20)
    hbb = d.textbbox((0, 0), sheet_title, font=f_hdr)
    draw_centered_text(d, title_cx, 158 + (50 - (hbb[3] - hbb[1])) // 2 - 2, sheet_title, f_hdr, (28, 32, 40, 255))

    # Red header rule
    d.line([(content_x1, 222), (content_x2, 222)], fill=(214, 48, 48, 235), width=3)

    # 3 Color-Coded Column Headers (y=236..286 -> total width 784px: 262 | 268 | 254)
    col_x = [content_x1, content_x1 + 262, content_x1 + 530, content_x2]
    hdrs = [("İNGİLİZCESİ", (22, 138, 76)), ("TÜRKÇESİ", (208, 42, 46)), ("OKUNUŞU", (32, 98, 212))]
    for ci, (htxt, hcol) in enumerate(hdrs):
        d.rounded_rectangle([col_x[ci] + 4, 236, col_x[ci + 1] - 4, 284], radius=12, fill=(*hcol, 248))
        draw_centered_text(d, (col_x[ci] + col_x[ci + 1]) // 2, 248, htxt, font("ui_bold", 21), (255, 255, 255, 255))

    # 10 Crisp Lined Notebook Rows (y=298..1218 -> 92px per row!)
    for ri, (en_t, tr_t, ph_t) in enumerate(rows):
        ry = 298 + ri * 92
        if ri % 2 == 1:
            d.rectangle([content_x1, ry, content_x2, ry + 86], fill=(245, 248, 253, 255))
        d.line([(content_x1, ry + 88), (content_x2, ry + 88)], fill=(192, 210, 232, 175), width=2)
        vals = [en_t, tr_t, ph_t.strip("/ ")]
        cols_rgb = [(22, 24, 30), (186, 36, 42), (34, 88, 178)]
        for ci, (vt, vc) in enumerate(zip(vals, cols_rgb)):
            cw_c = (col_x[ci + 1] - col_x[ci]) - 20
            fkey = "ui_bold" if ci < 2 else "mono"
            fv = _fit_cell(d, vt, fkey, 24 if ci < 2 else 19, cw_c, min_sz=12)
            bb = d.textbbox((0, 0), vt, font=fv)
            th = bb[3] - bb[1]
            draw_centered_text(d, (col_x[ci] + col_x[ci + 1]) // 2, ry + max(18, (86 - th) // 2 - 2), vt, fv, (*vc, 255))

    # Bottom Save-Bait Pill inside Safe Zone (y=1264..1340)
    d.rounded_rectangle([card_x, 1264, card_x + card_w, 1340], radius=38, fill=(22, 138, 76, 250))
    draw_centered_text(d, cx, 1288, "DURDUR & KAYDET!  LAZIM OLUR — KAÇINI BİLİYORSUN?", font("ui_bold", 22), (255, 255, 255, 255))
    bg.alpha_composite(ov)

    raw_mp4 = WORK_DIR / f"eng_sheet_ep{ep}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[Daily English 6s Spiral Cheat-Sheet | {lvl} {sheet_id} | Ep #{ep}] Rendering 60 FPS (6.0s)...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            canvas = bg.copy()
            ovp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dp = ImageDraw.Draw(ovp)
            dp.rounded_rectangle([content_x1, 1226, content_x2, 1234], radius=4, fill=(20, 22, 28, 30))
            dp.rounded_rectangle([content_x1, 1226, int(content_x1 + (content_x2 - content_x1) * (t_s / duration)), 1234], radius=4, fill=(*lvl_rgb, 245))
            canvas.alpha_composite(ovp)
            bgr = np.asarray(canvas.convert("RGB"), dtype=np.uint8)[:, :, ::-1]
            proc.stdin.write(bgr.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Warm upbeat lo-fi chord bed (6.0s!)
    bed = synth_warm_bed(duration, seed=ep * 41)
    peak = float(np.max(np.abs(bed))) + 1e-9
    norm = np.clip((bed / peak) * 0.80 * 32767.0, -32768, 32767).astype(np.int16)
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
    dyn_title = f"{lvl} İngilizce: {sheet_title.title()} — Durdur & Kaydet! #shorts"[:96]
    dyn_caption = (
        f"Durdur ve kaydet! {lvl} seviye {sheet_title.lower()} + Türkçesi + okunuşu.\n"
        f"10 kelimeden kaçını biliyordun? Yorumlara yaz!\n\n"
        f"#shorts #ingilizce #ingilizceöğreniyorum #ingilizcekelimeler #ingilizcedersi"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "mode": "cheatsheet", "level": lvl, "sheet_id": sheet_id}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Daily English 6s Spiral Cheat-Sheet | {lvl} {sheet_id} | Ep #{ep}] DONE (6.0s) -> {out_mp4}")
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
    voice = args.voice if args.voice in HOST_VOICE_MAP else ("brian" if ep % 2 == 1 else "ava")
    if mode == "imessage":
        render_imessage_mode(ep, voice)
    else:
        render_cheatsheet_mode(ep)


if __name__ == "__main__":
    main()
