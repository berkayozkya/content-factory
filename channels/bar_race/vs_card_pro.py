"""
Viral 7-Second 'Pause-to-Read' Turkish VS Comparison Card Engine (20M @DataStatsOfficial Formula!)
(content-factory/channels/bar_race/vs_card_pro.py)

Engineered for >180% retention & massive Turkish DM Shares / Comment Debates:
  - Instant 0.0s hook: High-contrast warm cream editorial card + bold yellow pill 'KARŞILAŞTIRMA 2026'
  - Two giant circular flags/badges side-by-side + 6 crisp high-stakes stat rows
  - Ultra-tight 7.0s duration -> viewers naturally pause/loop 2-3 times to read all 6 rows & debate in comments!
  - 100% Universal Safe Zone (x=64..924, y=148..1345) -> zero UI overlap on Shorts & Reels!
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
from PIL import Image, ImageDraw, ImageFilter

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))

from pro_ui import draw_centered_text, font
from vps_codec import get_vcodec_args

FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
OUTPUT_DIR = FACTORY_DIR / "output" / "bar_race_pro"
WORK_DIR = FACTORY_DIR / "work" / "bar_race_pro"
STATE_FILE = WORK_DIR / "vs_card_history.json"
for _d in (OUTPUT_DIR, WORK_DIR):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

VS_MATCHUPS = [
    {
        "id": "tr_vs_de",
        "title": "TÜRKİYE vs ALMANYA",
        "sub": "2026 GÜÇ KARŞILAŞTIRMASI",
        "left": ("TÜRKİYE", "tr", (226, 36, 46)),
        "right": ("ALMANYA", "de", (34, 38, 48)),
        "rows": [
            ("NÜFUS", "85.6 M", "84.4 M", 0),
            ("YÜZÖLÇÜMÜ", "783.562 km²", "357.588 km²", 0),
            ("EKONOMİ (GSYH)", "$1.34 T", "$4.71 T", 1),
            ("AKTİF ASKER", "355.200", "181.600", 0),
            ("TANK SAYISI", "2.238", "296", 0),
            ("YILLIK TURİST", "62.2 M", "34.8 M", 0),
        ],
        "cta": "SENCE HANGİ ÜLKE DAHA GÜÇLÜ? YORUMA YAZ!",
    },
    {
        "id": "gs_vs_fb",
        "title": "GALATASARAY vs FENERBAHÇE",
        "sub": "TÜM ZAMANLAR REKABET TABLOSU",
        "left": ("GALATASARAY", "club_gs", (206, 32, 46)),
        "right": ("FENERBAHÇE", "club_fb", (22, 62, 162)),
        "rows": [
            ("SÜPER LİG (1959+)", "25 KUPA", "19 KUPA", 0),
            ("TÜRKİYE KUPASI", "18 KUPA", "7 KUPA", 0),
            ("AVRUPA KUPASI", "2 KUPA", "0 KUPA", 0),
            ("DERBİ GALİBİYETİ", "129", "149", 1),
            ("DERBİ GOLLERİ", "499 GOL", "543 GOL", 1),
            ("STADYUM KAPASİTE", "53.978", "50.530", 0),
        ],
        "cta": "HANGİ TAKIM DAHA BÜYÜK? ARKADAŞINA GÖNDER!",
    },
    {
        "id": "tr_vs_jp",
        "title": "TÜRKİYE vs JAPONYA",
        "sub": "2026 DEV KARŞILAŞTIRMA",
        "left": ("TÜRKİYE", "tr", (226, 36, 46)),
        "right": ("JAPONYA", "jp", (196, 32, 62)),
        "rows": [
            ("NÜFUS", "85.6 M", "123.7 M", 1),
            ("YÜZÖLÇÜMÜ", "783.562 km²", "377.975 km²", 0),
            ("EKONOMİ (GSYH)", "$1.34 T", "$4.18 T", 1),
            ("AKTİF ASKER", "355.200", "247.150", 0),
            ("ORT. YAŞAM", "78.5 YIL", "84.8 YIL", 1),
            ("YILLIK TURİST", "62.2 M", "36.9 M", 0),
        ],
        "cta": "HANGİ VERİ SENİ ŞAŞIRTTI? YORUMA YAZ!",
    },
    {
        "id": "tr_vs_fr",
        "title": "TÜRKİYE vs FRANSA",
        "sub": "2026 GÜÇ KARŞILAŞTIRMASI",
        "left": ("TÜRKİYE", "tr", (226, 36, 46)),
        "right": ("FRANSA", "fr", (36, 86, 206)),
        "rows": [
            ("NÜFUS", "85.6 M", "68.4 M", 0),
            ("YÜZÖLÇÜMÜ", "783.562 km²", "551.695 km²", 0),
            ("EKONOMİ (GSYH)", "$1.34 T", "$3.21 T", 1),
            ("AKTİF ASKER", "355.200", "200.000", 0),
            ("TANK SAYISI", "2.238", "215", 0),
            ("YILLIK TURİST", "62.2 M", "100.0 M", 1),
        ],
        "cta": "SENİN FAVORİN HANGİSİ? YORUMLARDA BULUŞALIM!",
    },
    {
        "id": "tr_vs_it",
        "title": "TÜRKİYE vs İTALYA",
        "sub": "AKDENİZ DEVLERİ (2026)",
        "left": ("TÜRKİYE", "tr", (226, 36, 46)),
        "right": ("İTALYA", "it", (28, 152, 84)),
        "rows": [
            ("NÜFUS", "85.6 M", "58.9 M", 0),
            ("YÜZÖLÇÜMÜ", "783.562 km²", "301.340 km²", 0),
            ("EKONOMİ (GSYH)", "$1.34 T", "$2.38 T", 1),
            ("AKTİF ASKER", "355.200", "165.500", 0),
            ("TANK SAYISI", "2.238", "200", 0),
            ("YILLIK TURİST", "62.2 M", "57.2 M", 0),
        ],
        "cta": "TURİST SAYISINI BİLİYOR MUYDUN? YORUMA YAZ!",
    },
    {
        "id": "tr_vs_gb",
        "title": "TÜRKİYE vs İNGİLTERE",
        "sub": "2026 GÜÇ KARŞILAŞTIRMASI",
        "left": ("TÜRKİYE", "tr", (226, 36, 46)),
        "right": ("İNGİLTERE", "gb", (32, 68, 178)),
        "rows": [
            ("NÜFUS", "85.6 M", "68.9 M", 0),
            ("YÜZÖLÇÜMÜ", "783.562 km²", "243.610 km²", 0),
            ("EKONOMİ (GSYH)", "$1.34 T", "$3.64 T", 1),
            ("AKTİF ASKER", "355.200", "184.860", 0),
            ("TANK SAYISI", "2.238", "213", 0),
            ("YILLIK TURİST", "62.2 M", "37.8 M", 0),
        ],
        "cta": "HANGİ RAKAM DAHA ÇARPICI? YORUMA YAZ!",
    },
    {
        "id": "us_vs_cn",
        "title": "ABD vs ÇİN",
        "sub": "SÜPER GÜÇ YARIŞI (2026)",
        "left": ("ABD", "us", (38, 92, 212)),
        "right": ("ÇİN", "cn", (218, 36, 44)),
        "rows": [
            ("NÜFUS", "341 M", "1.410 M", 1),
            ("EKONOMİ (GSYH)", "$29.2 T", "$18.5 T", 0),
            ("SAVUNMA BÜTÇESİ", "$895 B", "$266 B", 0),
            ("AKTİF ASKER", "1.33 M", "2.03 M", 1),
            ("SAVAŞ UÇAĞI", "13.043", "3.309", 0),
            ("ALTIN REZERVİ", "8.133 TON", "2.280 TON", 0),
        ],
        "cta": "2035'TE KİM LİDER OLUR? YORUMA YAZ!",
    },
    {
        "id": "tr_vs_kr",
        "title": "TÜRKİYE vs GÜNEY KORE",
        "sub": "2026 KARŞILAŞTIRMASI",
        "left": ("TÜRKİYE", "tr", (226, 36, 46)),
        "right": ("G. KORE", "kr", (42, 108, 224)),
        "rows": [
            ("NÜFUS", "85.6 M", "51.7 M", 0),
            ("YÜZÖLÇÜMÜ", "783.562 km²", "100.210 km²", 0),
            ("EKONOMİ (GSYH)", "$1.34 T", "$1.87 T", 1),
            ("AKTİF ASKER", "355.200", "600.000", 1),
            ("İHRACAT", "$262 B", "$683 B", 1),
            ("YILLIK TURİST", "62.2 M", "16.4 M", 0),
        ],
        "cta": "KARDEŞ ÜLKEYLE KIYASLAMA — YORUMA YAZ!",
    },
    {
        "id": "tr_vs_es",
        "title": "TÜRKİYE vs İSPANYA",
        "sub": "2026 AKDENİZ YARIŞI",
        "left": ("TÜRKİYE", "tr", (226, 36, 46)),
        "right": ("İSPANYA", "es", (218, 132, 22)),
        "rows": [
            ("NÜFUS", "85.6 M", "48.8 M", 0),
            ("YÜZÖLÇÜMÜ", "783.562 km²", "505.990 km²", 0),
            ("EKONOMİ (GSYH)", "$1.34 T", "$1.73 T", 1),
            ("AKTİF ASKER", "355.200", "133.280", 0),
            ("TANK SAYISI", "2.238", "317", 0),
            ("YILLIK TURİST", "62.2 M", "94.0 M", 1),
        ],
        "cta": "HANGİ ÜLKEDE YAŞAMAK İSTERSİN? YORUMA YAZ!",
    },
    {
        "id": "ist_vs_lon",
        "title": "İSTANBUL vs LONDRA",
        "sub": "MEGA ŞEHİR KARŞILAŞTIRMASI",
        "left": ("İSTANBUL", "tr", (226, 36, 46)),
        "right": ("LONDRA", "gb", (32, 68, 178)),
        "rows": [
            ("NÜFUS", "15.9 M", "9.6 M", 0),
            ("YÜZÖLÇÜMÜ", "5.461 km²", "1.572 km²", 0),
            ("YILLIK TURİST", "23.0 M", "21.7 M", 0),
            ("METRO HATTI", "11 HAT", "11 HAT", -1),
            ("HAVALİMANI YOLCU", "118 M", "178 M", 1),
            ("GÖKDELEN (150m+)", "68 ADET", "42 ADET", 0),
        ],
        "cta": "İSTANBUL MU LONDRA MI? ARKADAŞINA GÖNDER!",
    },
]


def _make_badge(label: str, iso2: str, rgb: Tuple[int, int, int], diam: int = 124) -> Image.Image:
    club_p = FACTORY_DIR / "assets" / "packs" / "super_lig" / f"{iso2}.png" if iso2 else None
    if club_p and club_p.exists():
        im = Image.new("RGBA", (diam, diam), (250, 251, 254, 255))
        logo = Image.open(club_p).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        max_d = int(diam * 0.78)
        lw, lh = logo.size
        sc = min(max_d / max(1, lw), max_d / max(1, lh))
        nw, nh = max(8, int(lw * sc)), max(8, int(lh * sc))
        logo = logo.resize((nw, nh), Image.Resampling.LANCZOS)
        im.alpha_composite(logo, dest=((diam - nw) // 2, (diam - nh) // 2))
    elif iso2 and (FLAGS_DIR / f"{iso2}.png").exists():
        im = Image.open(FLAGS_DIR / f"{iso2}.png").convert("RGB")
        sw, sh = im.size
        s = min(sw, sh)
        im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((diam, diam), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        raise FileNotFoundError(f"STRICT ASSET ERROR: Missing VS badge PNG for '{label}' (iso2={iso2}) — silent fallback disabled!")
    mask = Image.new("L", (diam, diam), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, diam - 1, diam - 1], fill=255)
    im.putalpha(mask)
    rim = Image.new("RGBA", (diam + 12, diam + 12), (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse([0, 0, diam + 11, diam + 11], fill=(255, 255, 255, 255), outline=(*rgb, 255), width=5)
    rim.alpha_composite(im, dest=(6, 6))
    return rim


def synth_vs_beat(duration: float, seed: int) -> np.ndarray:
    """Punchy 7-second viral trap/phonk-inspired rhythmic bass pulse + crisp stat pop chimes."""
    n = int((duration + 0.2) * SR)
    t = np.linspace(0, duration + 0.2, n, endpoint=False)
    out = np.zeros(n, dtype=np.float64)
    # 130 BPM crisp bass kick + hi-hat pulse
    beat_sec = 60.0 / 130.0
    for k in range(int(duration / beat_sec) + 1):
        bt = k * beat_sec
        s0 = int(bt * SR)
        if s0 >= n:
            break
        kn = min(n - s0, int(0.18 * SR))
        tk = np.linspace(0, kn / SR, kn, endpoint=False)
        f_kick = 135.0 * np.exp(-tk * 26.0) + 42.0
        kick = np.sin(2 * np.pi * np.cumsum(f_kick) / SR) * np.exp(-tk * 16.0) * 0.55
        out[s0 : s0 + kn] += kick
    # 6 crisp stat-row pop chimes during 0.15s..1.35s
    notes = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    for ri, nf in enumerate(notes):
        s0 = int((0.16 + ri * 0.19) * SR)
        cn = min(n - s0, int(0.24 * SR))
        tc = np.linspace(0, cn / SR, cn, endpoint=False)
        ch = (0.65 * np.sin(2 * np.pi * nf * tc) + 0.35 * np.sin(2 * np.pi * nf * 2.0 * tc)) * (1.0 - np.exp(-tc * 320.0)) * np.exp(-tc * 14.0) * 0.42
        out[s0 : s0 + cn] += ch
    peak = float(np.max(np.abs(out))) + 1e-9
    return (out / peak) * 0.88


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--matchup", default="auto")
    args = parser.parse_args()

    st = {}
    if STATE_FILE.exists():
        try:
            st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            st = {}
    idx = int(st.get("idx", 0))
    if args.matchup != "auto":
        found = [i for i, m in enumerate(VS_MATCHUPS) if m["id"] == args.matchup]
        if found:
            idx = found[0]
    m = VS_MATCHUPS[idx % len(VS_MATCHUPS)]
    st["idx"] = (idx + 1) % len(VS_MATCHUPS)
    STATE_FILE.write_text(json.dumps(st, indent=2), encoding="utf-8")

    duration = 7.0
    n_frames = int(round(duration * FPS))
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Warm cream high-contrast editorial canvas (20M @DataStatsOfficial aesthetic!)
    rng = np.random.default_rng(idx * 91 + 7)
    arr = np.full((H, W, 3), (247, 243, 234), dtype=np.float32)
    arr += rng.normal(0, 1.5, (H, W, 1)).astype(np.float32)
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

    card_x, card_w = 64, 860  # x=64..924 -> 100% Universal Safe Zone!
    cx = card_x + card_w // 2
    ink = (20, 22, 28)
    yellow = (255, 212, 42)
    win_green = (22, 152, 86)

    ov0 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(ov0)
    # Bright Yellow Pill Header (y=148..206)
    d0.rounded_rectangle([cx - 240, 146, cx + 240, 202], radius=28, fill=(*yellow, 255), outline=(*ink, 255), width=3)
    draw_centered_text(d0, cx, 160, m["sub"], font("ui_bold", 23), (*ink, 255))

    # Header Team Badges + VS Circle (y=220..420)
    l_name, l_iso, l_rgb = m["left"]
    r_name, r_iso, r_rgb = m["right"]
    b_left = _make_badge(l_name, l_iso, l_rgb, diam=118)
    b_right = _make_badge(r_name, r_iso, r_rgb, diam=118)
    lx_c, rx_c = card_x + 175, card_x + card_w - 175
    base.alpha_composite(b_left, dest=(lx_c - b_left.width // 2, 224))
    base.alpha_composite(b_right, dest=(rx_c - b_right.width // 2, 224))

    d0.rounded_rectangle([lx_c - 140, 366, lx_c + 140, 412], radius=16, fill=(*l_rgb, 255))
    draw_centered_text(d0, lx_c, 376, l_name, font("display", 26), (255, 255, 255, 255))
    d0.rounded_rectangle([rx_c - 140, 366, rx_c + 140, 412], radius=16, fill=(*r_rgb, 255))
    draw_centered_text(d0, rx_c, 376, r_name, font("display", 26), (255, 255, 255, 255))
    d0.ellipse([cx - 44, 258, cx + 44, 346], fill=(*ink, 255), outline=(*yellow, 255), width=4)
    draw_centered_text(d0, cx, 281, "VS", font("display", 38), (*yellow, 255))

    # Bottom CTA pill cleanly inside Safe Zone (y=1264..1340)
    d0.rounded_rectangle([card_x, 1264, card_x + card_w, 1340], radius=38, fill=(*ink, 255))
    draw_centered_text(d0, cx, 1288, m["cta"], font("ui_bold", 23), (*yellow, 255))
    base.alpha_composite(ov0)

    # Pre-render each of the 6 crisp comparison row layers (y=440..1220 -> 124px per row!)
    row_layers = []
    f_metric = font("mono", 22)
    f_val = font("display", 38)
    for ri, (metric, v_l, v_r, win_side) in enumerate(m["rows"]):
        ry = 442 + ri * 130
        rim = Image.new("RGBA", (W, 114), (0, 0, 0, 0))
        dr = ImageDraw.Draw(rim)
        dr.rounded_rectangle([card_x, 4, card_x + card_w, 110], radius=22, fill=(255, 255, 255, 250), outline=(212, 206, 196, 255), width=2)
        # Center metric pill
        dr.rounded_rectangle([cx - 138, 28, cx + 138, 84], radius=16, fill=(242, 236, 224, 255), outline=(206, 198, 186, 255), width=2)
        draw_centered_text(dr, cx, 44, metric, f_metric, (*ink, 235))
        # Left & right values (winner highlighted in bold emerald!)
        lc = (*win_green, 255) if win_side == 0 else (*ink, 215)
        rc = (*win_green, 255) if win_side == 1 else (*ink, 215)
        draw_centered_text(dr, card_x + 150, 34, v_l, f_val, lc)
        draw_centered_text(dr, card_x + card_w - 150, 34, v_r, f_val, rc)
        row_layers.append((ry, rim))

    raw_mp4 = WORK_DIR / f"vs_{m['id']}_raw.mp4"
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
    print(f"[VS Comparison Card 7s | {m['id']}] Rendering 60 FPS ({duration:.1f}s)...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            canvas = base.copy()
            for ri, (ry, rim) in enumerate(row_layers):
                rt = t_s - (0.14 + ri * 0.19)
                if rt <= 0:
                    continue
                p = min(1.0, rt / 0.22)
                e = 1.0 - (1.0 - p) ** 3
                y_off = int((1.0 - e) * 26)
                if e >= 0.99:
                    canvas.alpha_composite(rim, dest=(0, ry))
                else:
                    tmp = rim.copy()
                    a = tmp.split()[3].point(lambda px: int(px * e))
                    tmp.putalpha(a)
                    canvas.alpha_composite(tmp, dest=(0, ry + y_off))
            # Subtle bottom progress bar (7s loop indicator inside Safe Zone!)
            ovp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dp = ImageDraw.Draw(ovp)
            dp.rounded_rectangle([card_x, 1236, card_x + card_w, 1246], radius=5, fill=(20, 22, 28, 32))
            dp.rounded_rectangle([card_x, 1236, int(card_x + card_w * (t_s / duration)), 1246], radius=5, fill=(*l_rgb, 245))
            canvas.alpha_composite(ovp)
            bgr = np.asarray(canvas.convert("RGB"), dtype=np.uint8)[:, :, ::-1]
            proc.stdin.write(bgr.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    audio = synth_vs_beat(duration, idx)
    norm = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)
    wav_path = WORK_DIR / f"vs_{m['id']}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(norm.tobytes())

    out_mp4 = OUTPUT_DIR / f"vs_card_{m['id']}_{ts}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(raw_mp4), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{duration:.2f}", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    dyn_title = f"{m['title']} (2026) — Hangisi Daha Güçlü? #shorts"[:96]
    dyn_caption = (
        f"{m['title']} 2026 karşılaştırması! {m['cta']}\n\n"
        f"#shorts #karşılaştırma #türkiye #istatistik #bilgi"
    )
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "matchup": m["id"]}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[VS Comparison Card 7s | {m['id']}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
