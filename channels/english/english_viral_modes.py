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
from idioms_bank import CATEGORIES, IDIOMS_BANK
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


def render_imessage_mode(ep: int, voice_key: str) -> Path:
    """15-19s rapid 🇹🇷 vs 🇺🇸 left/right iMessage speech bubbles (3 pairs, 100% Universal Safe Zone!)."""
    cat_key, items = select_episode_items(ep, category="auto", count=3)
    cat_meta = CATEGORIES[cat_key]
    host_voice = HOST_VOICE_MAP.get(voice_key, "en-US-BrianMultilingualNeural")
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Prepare short crisp Turkish meaning + English phrase audio pairs (~5s per pair -> ~16-19s total!)
    pairs = []
    t_cur = 0.20
    for idx, it in enumerate(items):
        tr_prompt = it["meaning"]
        w_tr = ensure_tts_wav(tr_prompt, host_voice, is_tr=True)
        w_en = ensure_tts_wav(it["phrase"], host_voice, is_tr=False)
        a_tr = read_wav_float(w_tr)
        a_en = read_wav_float(w_en)
        d_tr = len(a_tr) / float(SR)
        d_en = len(a_en) / float(SR)
        t_tr_in = t_cur
        t_en_in = t_tr_in + d_tr + 0.25
        dur = (t_en_in - t_tr_in) + d_en + 0.55
        pairs.append({
            "idx": idx, "item": it, "tr_text": tr_prompt,
            "t_tr": t_tr_in, "t_en": t_en_in, "a_tr": a_tr, "a_en": a_en,
        })
        t_cur += dur

    total_dur = round(t_cur + 0.85, 2)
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
        mix(voice_bus, pr["a_tr"], pr["t_tr"] + 0.05, 0.96)
        mix(sfx_bus, chime, pr["t_en"], 0.65)
        mix(voice_bus, pr["a_en"], pr["t_en"] + 0.06, 0.98)

    bed = synth_warm_bed(total_dur, seed=ep * 17 + 3)
    master = voice_bus * 0.92 + sfx_bus * 0.85 + bed[:n_samp]
    peak = float(np.max(np.abs(master))) + 1e-9
    master_i16 = np.clip((master / peak) * 0.90 * 32767.0, -32768, 32767).astype(np.int16)

    # Warm terracotta-cream studio backdrop (7.36M Çilem Akar warm contrast palette!)
    bg = make_paper_canvas((246, 238, 228), grain=1.6, seed=ep * 29)
    card_x, card_w = 64, 860
    cx = card_x + card_w // 2
    ink = (22, 24, 30)
    terra = (204, 72, 46)
    imsg_blue = (18, 122, 255)
    imsg_gray = (232, 234, 240)

    ov0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(ov0)
    # Top Safe-Zone header (y=148..252)
    d0.rounded_rectangle([card_x, 146, card_x + card_w, 232], radius=24, fill=(*terra, 248))
    draw_centered_text(d0, cx, 160, "BUNLARI İNGİLİZCE NASIL DERSİN?", font("display", 38), (255, 255, 255, 255))
    draw_centered_text(d0, cx, 202, f"TR  →  EN  •  {cat_meta['header_tag']}", font("mono", 19), (255, 235, 220, 245))

    # Chat container frame (y=252..1238)
    d0.rounded_rectangle([card_x, 252, card_x + card_w, 1238], radius=30, fill=(255, 255, 255, 242), outline=(224, 214, 202, 255), width=3)
    # Bottom CTA pill (y=1262..1338, 100% inside Safe Zone!)
    d0.rounded_rectangle([card_x, 1262, card_x + card_w, 1338], radius=38, fill=(*ink, 245))
    draw_centered_text(d0, cx, 1286, "HANGİSİNİ İLK KEZ DUYDUN? YORUMA YAZ + KAYDET!", font("ui_bold", 22), (255, 220, 72, 255))
    bg.alpha_composite(ov0)

    fl_tr = _circle_flag("tr", diam=56)
    fl_us = _circle_flag("us", diam=56)

    # Pre-render 3 stacked left (TR gray) + right (EN blue) iMessage bubble sprites!
    bubble_layers = []
    for i, pr in enumerate(pairs):
        y_base = 286 + i * 310
        it = pr["item"]

        # Left bubble (TR gray + TR flag)
        b_tr = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
        d_tr = ImageDraw.Draw(b_tr)
        bx1, bx2 = card_x + 104, card_x + 650
        d_tr.rounded_rectangle([bx1, 10, bx2, 106], radius=28, fill=(*imsg_gray, 255))
        # Chat tail on bottom-left
        d_tr.polygon([(bx1 + 6, 84), (bx1 - 16, 104), (bx1 + 26, 104)], fill=(*imsg_gray, 255))
        f_t = fit_font(d_tr, pr["tr_text"], "ui_bold", 38, (bx2 - bx1) - 48)
        draw_centered_text(d_tr, (bx1 + bx2) // 2, 36, pr["tr_text"], f_t, (*ink, 255))
        b_tr.alpha_composite(fl_tr, dest=(card_x + 26, 28))

        # Right bubble (EN electric blue + US flag + phonetic!)
        b_en = Image.new("RGBA", (W, 165), (0, 0, 0, 0))
        d_en = ImageDraw.Draw(b_en)
        ex1, ex2 = card_x + 210, card_x + card_w - 104
        d_en.rounded_rectangle([ex1, 8, ex2, 146], radius=28, fill=(*imsg_blue, 255))
        # Chat tail on bottom-right
        d_en.polygon([(ex2 - 6, 122), (ex2 + 16, 142), (ex2 - 26, 142)], fill=(*imsg_blue, 255))
        f_e = fit_font(d_en, it["phrase"], "display", 44, (ex2 - ex1) - 44)
        draw_centered_text(d_en, (ex1 + ex2) // 2, 26, it["phrase"], f_e, (255, 255, 255, 255))
        draw_centered_text(d_en, (ex1 + ex2) // 2, 92, it["phonetic"], font("mono", 22), (210, 232, 255, 245))
        b_en.alpha_composite(fl_us, dest=(card_x + card_w - 88, 52))

        bubble_layers.append((y_base, pr["t_tr"], b_tr, y_base + 114, pr["t_en"], b_en))

    raw_mp4 = WORK_DIR / f"eng_imsg_ep{ep}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[Daily English iMessage | Ep #{ep}] Rendering 60 FPS ({total_dur:.1f}s)...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            canvas = bg.copy()
            for y1, t1, l1, y2, t2, l2 in bubble_layers:
                for yy, tt, lay in ((y1, t1, l1), (y2, t2, l2)):
                    if t_s >= tt:
                        p = min(1.0, (t_s - tt) / 0.22)
                        e = 1.0 - (1.0 - p) ** 3
                        y_off = int((1.0 - e) * 24)
                        if e >= 0.99:
                            canvas.alpha_composite(lay, dest=(0, yy))
                        else:
                            tmp = lay.copy()
                            tmp.putalpha(tmp.split()[3].point(lambda px: int(px * e)))
                            canvas.alpha_composite(tmp, dest=(0, yy + y_off))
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
    first_tr = items[0]["meaning"]
    dyn_title = f"İngilizce'de '{first_tr}' Nasıl Denir? (3 Kalıp) #shorts"[:96]
    dyn_caption = (
        f"Günlük İngilizce konuşma kalıpları: {' · '.join(x['phrase'] for x in items)}\n"
        f"Lazım olur diye kaydet ve yorumda en beğendiğini yaz!\n\n"
        f"#shorts #ingilizce #ingilizceöğreniyorum #ingilizcedersi #ingilizcekelimeler"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "mode": "imessage", "category": cat_key}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Daily English iMessage | Ep #{ep}] DONE ({total_dur:.1f}s) -> {out_mp4}")
    return out_mp4


def render_cheatsheet_mode(ep: int) -> Path:
    """6.0-second 'Kaydet/Durdur' 3-Column Lined-Notebook Cheat-Sheet Table (1.27M Fehmi Hoca Formula!)."""
    cat_keys = list(CATEGORIES.keys())
    cat_key = cat_keys[(ep - 1) % len(cat_keys)]
    pool = [c for c in IDIOMS_BANK if c.get("category") == cat_key]
    start = ((ep - 1) * 10) % len(pool)
    rows = [pool[(start + i) % len(pool)] for i in range(10)]
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    duration = 6.0
    n_frames = int(round(duration * FPS))
    card_x, card_w = 64, 860
    cx = card_x + card_w // 2
    ink = (22, 24, 28)

    bg = make_paper_canvas((252, 250, 244), grain=1.2, seed=ep * 13)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Notebook sheet frame inside Safe Zone (y=142..1245)
    d.rounded_rectangle([card_x, 142, card_x + card_w, 1246], radius=24, fill=(255, 255, 255, 255), outline=(210, 206, 198, 255), width=3)
    # Red spiral margin line
    d.line([(card_x + 28, 224), (card_x + card_w - 28, 224)], fill=(214, 48, 48, 240), width=4)
    draw_centered_text(d, cx, 162, f"GÜNLÜK İNGİLİZCE ÖZET TABLO  •  {CATEGORIES[cat_key]['header_tag']}", font("display", 32), (214, 48, 48, 255))

    # 3 Color-Coded Column Headers (y=238..294)
    col_x = [card_x + 16, card_x + 308, card_x + 586, card_x + card_w - 16]
    hdrs = [("İNGİLİZCESİ", (22, 138, 76)), ("TÜRKÇESİ", (208, 42, 46)), ("OKUNUŞU", (32, 98, 212))]
    for ci, (htxt, hcol) in enumerate(hdrs):
        d.rounded_rectangle([col_x[ci] + 4, 240, col_x[ci + 1] - 4, 288], radius=12, fill=(*hcol, 245))
        draw_centered_text(d, (col_x[ci] + col_x[ci + 1]) // 2, 251, htxt, font("ui_bold", 22), (255, 255, 255, 255))

    # 10 Crisp Lined Rows (y=302..1232 -> 92px per row!)
    for ri, it in enumerate(rows):
        ry = 304 + ri * 92
        if ri % 2 == 1:
            d.rectangle([card_x + 18, ry, card_x + card_w - 18, ry + 86], fill=(246, 248, 252, 255))
        d.line([(card_x + 18, ry + 88), (card_x + card_w - 18, ry + 88)], fill=(195, 212, 232, 165), width=2)
        vals = [it["phrase"], it["meaning"], it["phonetic"].strip("/ ")]
        cols_rgb = [(22, 24, 30), (186, 36, 42), (34, 88, 178)]
        for ci, (vt, vc) in enumerate(zip(vals, cols_rgb)):
            cw_c = (col_x[ci + 1] - col_x[ci]) - 24
            fkey = "ui_bold" if ci < 2 else "mono"
            sz = 23 if ci < 2 else 18
            fv = font(fkey, sz)
            while sz > 12:
                bb = d.textbbox((0, 0), vt, font=fv)
                if (bb[2] - bb[0]) <= cw_c:
                    break
                sz -= 1
                fv = font(fkey, sz)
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
    print(f"[Daily English 6s Cheat-Sheet | Ep #{ep}] Rendering 60 FPS (6.0s)...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            canvas = bg.copy()
            # Subtle scanning progress line across top margin so video feels alive & loops smoothly!
            ovp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dp = ImageDraw.Draw(ovp)
            dp.rounded_rectangle([card_x + 28, 1228, card_x + card_w - 28, 1236], radius=4, fill=(20, 22, 28, 30))
            dp.rounded_rectangle([card_x + 28, 1228, int(card_x + 28 + (card_w - 56) * (t_s / duration)), 1236], radius=4, fill=(214, 48, 48, 240))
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

    out_mp4 = OUTPUT_DIR / f"daily_english_cheatsheet_{cat_key}_ep{ep:02d}_{ts}.mp4"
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
    dyn_title = f"Kaydet Lazım Olur! 10 Günlük İngilizce Kalıp & Okunuşları #shorts"
    dyn_caption = (
        f"Durdur ve kaydet! 10 kritik İngilizce kalıp + Türkçe anlamı + okunuşu.\n"
        f"Kaç tanesini zaten biliyordun? Yorumlara yaz!\n\n"
        f"#shorts #ingilizce #ingilizceöğreniyorum #ingilizcekelimeler #ingilizcedersi"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "mode": "cheatsheet", "category": cat_key}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Daily English 6s Cheat-Sheet | Ep #{ep}] DONE (6.0s) -> {out_mp4}")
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
