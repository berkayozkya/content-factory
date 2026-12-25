"""
Viral 6.5-Second 'Pause-to-Read' Turkish VS Comparison Card Engine (20M @DataStatsOfficial Formula!)
(content-factory/channels/bar_race/vs_card_pro.py)

Engineered for >180% retention & massive Turkish DM Shares / Comment Wars:
  - 60 Curated High-Debate Matchups (Countries, Super Lig & UEFA Derbies, Car Brands, Tech/Gaming, Cities & NBA!)
  - 100% Real Official Flags & Club/Brand Logos (Fail-Fast — ZERO silent fallbacks!)
  - Animated 6 stat rows + punchy FINAL SCORE VERDICT PILL ('SKOR: 4 – 2 • KAZANAN: ...') to trigger comment debates!
  - Tight 6.5s loop with punchy 132 BPM phonk-trap kick/hi-hat beat + ascending chimes + verdict chord!
  - 100% Universal Safe Zone (x=64..924, y=140..1352) -> zero UI overlap on Shorts, Reels & TikTok!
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

import numpy as np
from PIL import Image, ImageDraw

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))
if str(CHANNEL_DIR) not in sys.path:
    sys.path.insert(0, str(CHANNEL_DIR))

from pro_ui import draw_centered_text, font
from vps_codec import get_vcodec_args
from vs_matchups_bank import VS_MATCHUPS

FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
PACKS_DIR = FACTORY_DIR / "assets" / "packs"
OUTPUT_DIR = FACTORY_DIR / "output" / "bar_race_pro"
WORK_DIR = FACTORY_DIR / "work" / "bar_race_pro"
STATE_FILE = WORK_DIR / "vs_card_history.json"
for _d in (OUTPUT_DIR, WORK_DIR):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

CAT_HASHTAGS = {
    "ülke": "#shorts #karşılaştırma #türkiye #istatistik #bilgi",
    "futbol": "#shorts #futbol #karşılaştırma #süperlig #spor",
    "otomobil": "#shorts #otomobil #araba #karşılaştırma #bilgi",
    "teknoloji": "#shorts #teknoloji #karşılaştırma #bilgi #yapayzeka",
    "oyun": "#shorts #oyun #gaming #karşılaştırma #teknoloji",
    "şehir": "#shorts #istanbul #şehir #karşılaştırma #bilgi",
    "nba": "#shorts #nba #basketbol #karşılaştırma #spor",
}


def resolve_badge_path(spec: str) -> Tuple[str, Path]:
    """Resolves 'flag:tr' or '<pack>:<id>' to an exact bundled PNG path (fail-fast!)."""
    if not spec or ":" not in spec:
        raise FileNotFoundError(f"STRICT VS ASSET ERROR: Invalid badge spec '{spec}' (expected 'kind:code')")
    kind, code = spec.split(":", 1)
    if kind == "flag":
        p = FLAGS_DIR / f"{code.lower()}.png"
    else:
        p = PACKS_DIR / kind / f"{code.lower()}.png"
    if not p.exists():
        raise FileNotFoundError(f"STRICT VS ASSET ERROR: Missing badge PNG '{p}' for spec '{spec}'")
    return kind, p


def _make_badge(label: str, spec: str, rgb: Tuple[int, int, int], diam: int = 114) -> Image.Image:
    kind, p = resolve_badge_path(spec)
    if kind == "flag":
        im = Image.open(p).convert("RGB")
        sw, sh = im.size
        s = min(sw, sh)
        im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((diam, diam), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        im = Image.new("RGBA", (diam, diam), (250, 251, 254, 255))
        logo = Image.open(p).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        max_d = int(diam * 0.78)
        lw, lh = logo.size
        sc = min(max_d / max(1, lw), max_d / max(1, lh))
        nw, nh = max(8, int(lw * sc)), max(8, int(lh * sc))
        logo = logo.resize((nw, nh), Image.Resampling.LANCZOS)
        im.alpha_composite(logo, dest=((diam - nw) // 2, (diam - nh) // 2))
    mask = Image.new("L", (diam, diam), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, diam - 1, diam - 1], fill=255)
    im.putalpha(mask)
    rim = Image.new("RGBA", (diam + 12, diam + 12), (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse([0, 0, diam + 11, diam + 11], fill=(255, 255, 255, 255), outline=(*rgb, 255), width=5)
    rim.alpha_composite(im, dest=(6, 6))
    return rim


def _fit_font(d: ImageDraw.ImageDraw, txt: str, role: str, max_sz: int, max_w: int, min_sz: int = 15):
    sz = max_sz
    f = font(role, sz)
    while sz > min_sz:
        bb = d.textbbox((0, 0), txt, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 1
        f = font(role, sz)
    return f


def synth_vs_beat(duration: float, seed: int) -> np.ndarray:
    """Punchy 6.5s viral 132 BPM phonk-inspired bass kick + crisp hi-hat + 6 stat chimes + final score chord!"""
    n = int((duration + 0.25) * SR)
    out = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(seed + 19)

    beat_sec = 60.0 / 132.0
    # 132 BPM punchy sub-kick + crisp 8th-note hi-hat groove
    for k in range(int(duration / (beat_sec * 0.5)) + 1):
        bt = k * beat_sec * 0.5
        s0 = int(bt * SR)
        if s0 >= n:
            break
        if k % 2 == 0:
            kn = min(n - s0, int(0.18 * SR))
            tk = np.linspace(0, kn / SR, kn, endpoint=False)
            f_kick = 140.0 * np.exp(-tk * 28.0) + 44.0
            kick = np.sin(2 * np.pi * np.cumsum(f_kick) / SR) * np.exp(-tk * 15.0) * 0.52
            out[s0 : s0 + kn] += kick
        # Crisp off-beat metallic hi-hat tick
        hn = min(n - s0, int(0.032 * SR))
        th = np.linspace(0, hn / SR, hn, endpoint=False)
        noise = rng.normal(0.0, 1.0, hn)
        hat = noise * np.exp(-th * 120.0) * (0.09 if k % 2 == 1 else 0.04)
        out[s0 : s0 + hn] += hat

    # 6 crisp ascending stat-row pop chimes during 0.14s..1.05s
    notes = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    for ri, nf in enumerate(notes):
        s0 = int((0.14 + ri * 0.17) * SR)
        cn = min(n - s0, int(0.24 * SR))
        if cn <= 0:
            continue
        tc = np.linspace(0, cn / SR, cn, endpoint=False)
        ch = (0.65 * np.sin(2 * np.pi * nf * tc) + 0.35 * np.sin(2 * np.pi * nf * 2.0 * tc)) * (1.0 - np.exp(-tc * 340.0)) * np.exp(-tc * 14.0) * 0.40
        out[s0 : s0 + cn] += ch

    # Final Score Verdict triumphant chord punch at t = 1.45s!
    s_v = int(1.45 * SR)
    vn = min(n - s_v, int(0.55 * SR))
    if vn > 0:
        tv = np.linspace(0, vn / SR, vn, endpoint=False)
        env = (1.0 - np.exp(-tv * 260.0)) * np.exp(-tv * 5.8)
        chord = (
            0.40 * np.sin(2 * np.pi * 523.25 * tv)
            + 0.32 * np.sin(2 * np.pi * 659.25 * tv)
            + 0.28 * np.sin(2 * np.pi * 783.99 * tv)
            + 0.22 * np.sin(2 * np.pi * 1046.50 * tv)
        ) * env * 0.50
        out[s_v : s_v + vn] += chord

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
        if not found:
            raise ValueError(f"Unknown VS matchup id: '{args.matchup}'")
        idx = found[0]
    m = VS_MATCHUPS[idx % len(VS_MATCHUPS)]
    if args.matchup == "auto":
        st["idx"] = (idx + 1) % len(VS_MATCHUPS)
        STATE_FILE.write_text(json.dumps(st, indent=2), encoding="utf-8")

    duration = 6.5
    n_frames = int(round(duration * FPS))
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Compute exact match score across the 6 rows!
    l_pts = sum(1 for _, _, _, w in m["rows"] if w == 0)
    r_pts = sum(1 for _, _, _, w in m["rows"] if w == 1)
    l_name, l_spec, l_rgb = m["left"]
    r_name, r_spec, r_rgb = m["right"]
    if l_pts > r_pts:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  KAZANAN: {l_name}"
        verdict_rgb = l_rgb
    elif r_pts > l_pts:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  KAZANAN: {r_name}"
        verdict_rgb = r_rgb
    else:
        verdict_txt = f"SKOR: {l_pts} – {r_pts}  •  BERABERE — SEN SEÇ!"
        verdict_rgb = (24, 28, 36)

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
    # Bright Yellow Pill Header (y=138..190)
    d0.rounded_rectangle([cx - 250, 138, cx + 250, 190], radius=26, fill=(*yellow, 255), outline=(*ink, 255), width=3)
    f_sub = _fit_font(d0, m["sub"], "ui_bold", 22, 470, min_sz=16)
    draw_centered_text(d0, cx, 151, m["sub"], f_sub, (*ink, 255))

    # Header Team Badges + VS Circle (y=204..382)
    b_left = _make_badge(l_name, l_spec, l_rgb, diam=110)
    b_right = _make_badge(r_name, r_spec, r_rgb, diam=110)
    lx_c, rx_c = card_x + 175, card_x + card_w - 175
    base.alpha_composite(b_left, dest=(lx_c - b_left.width // 2, 204))
    base.alpha_composite(b_right, dest=(rx_c - b_right.width // 2, 204))

    d0.rounded_rectangle([lx_c - 144, 336, lx_c + 144, 382], radius=16, fill=(*l_rgb, 255))
    f_ln = _fit_font(d0, l_name, "display", 25, 266, min_sz=16)
    draw_centered_text(d0, lx_c, 346, l_name, f_ln, (255, 255, 255, 255))
    d0.rounded_rectangle([rx_c - 144, 336, rx_c + 144, 382], radius=16, fill=(*r_rgb, 255))
    f_rn = _fit_font(d0, r_name, "display", 25, 266, min_sz=16)
    draw_centered_text(d0, rx_c, 346, r_name, f_rn, (255, 255, 255, 255))

    d0.ellipse([cx - 42, 236, cx + 42, 320], fill=(*ink, 255), outline=(*yellow, 255), width=4)
    draw_centered_text(d0, cx, 260, "VS", font("display", 34), (*yellow, 255))

    # Bottom CTA Pill inside Safe Zone (y=1278..1350)
    d0.rounded_rectangle([card_x, 1278, card_x + card_w, 1350], radius=36, fill=(*ink, 246))
    f_cta = _fit_font(d0, m["cta"], "ui_bold", 22, card_w - 44, min_sz=15)
    draw_centered_text(d0, cx, 1301, m["cta"], f_cta, (*yellow, 255))
    base.alpha_composite(ov0)

    # Pre-render 6 animated stat row sprites (y=402..1146 -> 6 rows x 122px pitch!)
    row_layers = []
    for ri, (metric, lv, rv, win_i) in enumerate(m["rows"]):
        ry = 402 + ri * 122
        rim = Image.new("RGBA", (W, 108), (0, 0, 0, 0))
        dr = ImageDraw.Draw(rim)
        dr.rounded_rectangle([card_x, 2, card_x + card_w, 104], radius=22, fill=(255, 255, 255, 252), outline=(216, 210, 198, 255), width=2)
        dr.rounded_rectangle([cx - 122, 26, cx + 122, 80], radius=14, fill=(242, 237, 226, 255), outline=(206, 198, 184, 255), width=2)
        f_met = _fit_font(dr, metric, "ui_bold", 20, 226, min_sz=13)
        draw_centered_text(dr, cx, 42, metric, f_met, (68, 66, 62, 255))

        lc = (*win_green, 255) if win_i == 0 else (*ink, 235)
        rc = (*win_green, 255) if win_i == 1 else (*ink, 235)
        f_lv = _fit_font(dr, lv, "display", 32, 256, min_sz=19)
        f_rv = _fit_font(dr, rv, "display", 32, 256, min_sz=19)
        draw_centered_text(dr, card_x + 150, 34, lv, f_lv, lc)
        draw_centered_text(dr, card_x + card_w - 150, 34, rv, f_rv, rc)
        row_layers.append((ry, rim))

    # Pre-render Final Score Verdict Pill sprite (pops cleanly at t=1.45s at y=1148..1224!)
    verdict_im = Image.new("RGBA", (W, 84), (0, 0, 0, 0))
    dv = ImageDraw.Draw(verdict_im)
    dv.rounded_rectangle([card_x, 4, card_x + card_w, 76], radius=22, fill=(*verdict_rgb, 255), outline=(*yellow, 255), width=4)
    f_verd = _fit_font(dv, verdict_txt, "display", 30, card_w - 48, min_sz=18)
    draw_centered_text(dv, cx, 22, verdict_txt, f_verd, (255, 255, 255, 255))

    raw_mp4 = WORK_DIR / f"vs_{m['id']}_raw.mp4"
    cmd = [
        "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0", *get_vcodec_args(), "-pix_fmt", "yuv420p", str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print(f"[VS Comparison Card 6.5s | {m['id']}] Rendering 60 FPS ({duration:.1f}s, {verdict_txt})...")
    try:
        for fi in range(n_frames):
            t_s = fi / float(FPS)
            canvas = base.copy()
            for ri, (ry, rim) in enumerate(row_layers):
                rt = t_s - (0.12 + ri * 0.17)
                if rt <= 0:
                    continue
                p = min(1.0, rt / 0.20)
                e = 1.0 - (1.0 - p) ** 3
                y_off = int((1.0 - e) * 24)
                if e >= 0.99:
                    canvas.alpha_composite(rim, dest=(0, ry))
                else:
                    tmp = rim.copy()
                    a = tmp.split()[3].point(lambda px: int(px * e))
                    tmp.putalpha(a)
                    canvas.alpha_composite(tmp, dest=(0, ry + y_off))

            # Pop Final Score Verdict Pill at t=1.45s!
            vt = t_s - 1.45
            if vt > 0:
                vp = min(1.0, vt / 0.22)
                ve = 1.0 - (1.0 - vp) ** 3
                vy_off = int((1.0 - ve) * 20)
                if ve >= 0.99:
                    canvas.alpha_composite(verdict_im, dest=(0, 1146))
                else:
                    vtmp = verdict_im.copy()
                    va = vtmp.split()[3].point(lambda px: int(px * ve))
                    vtmp.putalpha(va)
                    canvas.alpha_composite(vtmp, dest=(0, 1146 + vy_off))

            # Crisp bottom progress bar (6.5s loop indicator inside Safe Zone, y=1246..1256!)
            ovp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dp = ImageDraw.Draw(ovp)
            dp.rounded_rectangle([card_x, 1246, card_x + card_w, 1256], radius=5, fill=(20, 22, 28, 32))
            dp.rounded_rectangle([card_x, 1246, int(card_x + card_w * (t_s / duration)), 1256], radius=5, fill=(*verdict_rgb, 245))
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
    tags = CAT_HASHTAGS.get(m.get("category", "ülke"), CAT_HASHTAGS["ülke"])
    dyn_title = f"{m['title']} — Hangisi Kazandı? ({l_pts}–{r_pts}) #shorts"[:96]
    dyn_caption = f"{m['title']} karşılaştırması! {m['cta']}\n\n{tags}"
    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "matchup": m["id"], "category": m.get("category", "")}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[VS Comparison Card 6.5s | {m['id']}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
