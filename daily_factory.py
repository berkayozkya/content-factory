"""
Production 3-Brand-Channel Automated Content Factory Runner (VPS & Local Ready!)
(content-factory/daily_factory.py)

Maps all 4 locked content engines into your exact 3 Brand Channels (mirrored across YouTube, IG & TikTok):
  1. kanal_1_fizik       (Global EN) -> 5 locked Physics simulation formats (Themes A 'obsidian' / C 'cyber')
  2. kanal_2_bilgi_soru  (TR / Data) -> Alternates Mystery Quiz (odd days) & Bar Chart Race (even days)
                                        (or pass --both-kanal2 to produce BOTH on the same day!)
  3. kanal_3_ingilizce   (TR)        -> 128 Daily English Flashcards / Ava & Brian HD (Themes B / D)

Daily Ready Packages:
  output/daily_ready/YYYY-MM-DD/
    kanal_1_fizik/       (video.mp4, post_caption.txt, meta.json)
    kanal_2_bilgi_soru/  (video.mp4, post_caption.txt, meta.json)
    kanal_3_ingilizce/   (video.mp4, post_caption.txt, meta.json)
    manifest.json        (consumed automatically by publisher/publish_daily.py!)

Usage:
  python daily_factory.py                         # Full daily run (1 video per brand channel = 3 videos/day)
  python daily_factory.py --both-kanal2           # Produce BOTH Bar Race + Mystery Quiz for Kanal 2 (4 videos/day)
  python daily_factory.py --channel kanal_1_fizik # Run 1 specific brand channel
  python daily_factory.py --publish               # Also auto-publish via Official APIs right after rendering!
  python daily_factory.py --cpu                   # Force CPU libx264 (VPS test mode)
  python daily_factory.py --dry-run               # Verify readiness without rendering
"""
import argparse
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

FACTORY_DIR = Path(__file__).resolve().parent
CHANNELS_DIR = FACTORY_DIR / "channels"
CONFIG_FILE = FACTORY_DIR / "config" / "channels.json"
DESIGN_DIR = FACTORY_DIR / "design"
OUTPUT_DIR = FACTORY_DIR / "output"
DAILY_READY_ROOT = OUTPUT_DIR / "daily_ready"
LOG_DIR = OUTPUT_DIR / "logs"
WORK_DIR = FACTORY_DIR / "work"

for _d in (DAILY_READY_ROOT, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))

from vps_codec import encoder_label, has_nvenc
import qa_check

# Channel 1 data-driven weighted rotation (11-slot cycle, zero back-to-back repeats):
# Proven winners (Spot The Still, Rotating Rings, Marble Race, Battle Royale) = 8/11 (~73% share);
# Secondary formats (Brick Breaker, Weapon Duel, Perfect Loop) = 3/11 (~27% variety).
_PHYS_BATTLE = (
    "01_flag_battle_royale.py",
    "50 Countries Enter — Only 1 Survives! #shorts",
    "Where did YOUR country go out? Drop your pick in the comments!\n\n#shorts #physics #battleroyale #simulation #satisfying",
)
_PHYS_WEAPON = (
    "02c_weapon_ball_fight.py",
    "Scaling Weapons — Last Warrior Standing Wins! #shorts",
    "Sword (+DMG) vs Dagger (+SPD) vs Spear (+Reach) vs Mace — comment your winner!\n\n#shorts #physics #duel #satisfying #simulation",
)
_PHYS_RINGS = (
    "06_rotating_rings_pro.py",
    "Every Bounce = +2% Speed — Can It Escape All Rings? #shorts",
    "Wait for the final escape — pure 480 Hz physics simulation!\n\n#shorts #satisfying #physics #rings #oddlysatisfying",
)
_PHYS_BRAIN = (
    "08_visual_brain_tests.py",
    "Only 1% Can Pass This Visual Brain Test! #shorts",
    "99% miss it on the first loop — drop your answer in the comments!\n\n#shorts #opticalillusion #puzzle #satisfying #braingames",
)
_PHYS_BREAKER = (
    "04_block_breaker_multiply.py",
    "1,500+ Micro-Bricks Pixel Labyrinth Breakout! #shorts",
    "Watch the balls squeeze through the narrow tunnel and shatter the fortress!\n\n#shorts #satisfying #brickbreaker #asmr #oddlysatisfying",
)
_PHYS_MARBLE = (
    "03_marble_race.py",
    "Pick Your Marble Before Drop — 8-Marble Race! #shorts",
    "Did your marble survive the gauntlet to the finish line?\n\n#shorts #marblerace #satisfying #physics #race",
)
_PHYS_LOOP = (
    "07_perfect_loop_asmr.py",
    "Oddly Satisfying Meditative Perfect Physics Loop #shorts",
    "Watch chaos slowly melt back into perfect order — seamless loop!\n\n#shorts #satisfying #asmr #oddlysatisfying #loop",
)

# Channel 1 clock-locked daily schedule:
#   - 12:00 TRT (UTC hour < 13)  -> 6 Physics Simulation formats (equal 1:1 sequential rotation)
#   - 19:30 TRT (UTC hour >= 13) -> ALWAYS 08_visual_brain_tests.py (global EN prime time, 11 sequential modes!)
PHYSICS_SIM_FORMATS: List[Tuple[str, str, str]] = [
    _PHYS_BATTLE,
    _PHYS_RINGS,
    _PHYS_MARBLE,
    _PHYS_BREAKER,
    _PHYS_WEAPON,
    _PHYS_LOOP,
]
# Kept for compatibility with dry-run summaries
PHYSICS_FORMATS: List[Tuple[str, str, str]] = [_PHYS_BRAIN, *PHYSICS_SIM_FORMATS]

# Channel 2 & 3 equal sequential A/B test rotations (Bar Race still uses curated 20-dataset viral pool!)
BILGI_ROTATION = ["mystery_quiz", "bar_race", "vs_card"]
ENGLISH_ROTATION = ["imessage", "quiz", "cheatsheet"]
ROTATION_STATE_FILE = WORK_DIR / "factory_rotation.json"


def _load_rotation_state() -> dict:
    if ROTATION_STATE_FILE.exists():
        try:
            return json.loads(ROTATION_STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"physics_idx": 0, "bilgi_idx": 0, "english_idx": 0}


def _next_rotation_index(key: str, modulus: int, commit: bool = True) -> int:
    st = _load_rotation_state()
    idx = int(st.get(key, 0)) % modulus
    if commit:
        st[key] = (idx + 1) % modulus
        ROTATION_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        ROTATION_STATE_FILE.write_text(json.dumps(st, indent=2), encoding="utf-8")
    return idx


def _log(msg: str, log_file: Path) -> None:
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def _newest_mp4(folder: Path, after_ts: float) -> Optional[Path]:
    if not folder.exists():
        return None
    files = [p for p in folder.glob("*.mp4") if p.stat().st_mtime >= after_ts - 2.0]
    if not files:
        files = list(folder.glob("*.mp4"))
    if not files:
        return None
    return max(files, key=lambda p: p.stat().st_mtime)


def _probe_duration(mp4: Path) -> float:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(mp4)],
            capture_output=True, text=True, timeout=10,
        )
        return round(float(r.stdout.strip()), 2)
    except Exception:
        return 0.0


def _cleanup_raw_scratch() -> int:
    """Deletes bulky intermediate *_raw.mp4 and temporary *.wav files (preserves TTS & data caches!)."""
    removed = 0
    if not WORK_DIR.exists():
        return 0
    for pat in ("*_raw.mp4", "*.wav"):
        for p in WORK_DIR.rglob(pat):
            if any("tts_cache" in part.lower() for part in p.parts):
                continue
            try:
                p.unlink()
                removed += 1
            except Exception:
                pass
    return removed


def _prune_old_daily_packs(keep_days: int, log_file: Path) -> None:
    if keep_days <= 0:
        return
    cutoff = datetime.date.today() - datetime.timedelta(days=keep_days)
    for d in DAILY_READY_ROOT.iterdir():
        if not d.is_dir():
            continue
        try:
            folder_date = datetime.date.fromisoformat(d.name[:10])
        except ValueError:
            continue
        if folder_date < cutoff:
            shutil.rmtree(d, ignore_errors=True)
            _log(f"Pruned old daily pack: {d.name}", log_file)


def _run_with_retry(cmd: List[str], cwd: Path, env: dict, log_file: Path, retries: int = 1) -> None:
    for attempt in range(retries + 1):
        _log(f"Running (attempt {attempt + 1}/{retries + 1}): {' '.join(cmd)}", log_file)
        r = subprocess.run(cmd, cwd=str(cwd), env=env)
        if r.returncode == 0:
            return
        if attempt < retries:
            _log(f"Command failed (rc={r.returncode}); retrying in 5s...", log_file)
            time.sleep(5)
        else:
            raise RuntimeError(f"Command failed after {retries + 1} attempts (rc={r.returncode}): {' '.join(cmd)}")


def _stage_daily_pack(
    day_dir: Path,
    brand_channel: str,
    generator: str,
    src_mp4: Path,
    title: str,
    caption: str,
    meta: dict,
    move_instead_of_copy: bool = False,
) -> dict:
    # Mandatory Automated Post-Render Video QA Gate (stream + audio + 6-frame visual + metadata!)
    qa_ok, qa_issues, qa_stats = qa_check.inspect_video(src_mp4, generator=generator, check_meta=True)
    if not qa_ok:
        raise RuntimeError(f"QA_GATE_FAILED for {src_mp4.name}: {'; '.join(qa_issues)}")

    # Prefer dynamic topic-specific title/caption/hashtags sidecar emitted by each generator!
    sidecar_p = src_mp4.with_suffix(".meta.json")
    if sidecar_p.exists():
        try:
            sc = json.loads(sidecar_p.read_text(encoding="utf-8"))
            if sc.get("title"):
                title = str(sc["title"]).strip()
            if sc.get("caption"):
                caption = str(sc["caption"]).strip()
            meta = {**meta, **{k: v for k, v in sc.items() if k not in ("title", "caption")}}
            if move_instead_of_copy:
                sidecar_p.unlink(missing_ok=True)
        except Exception:
            pass
    meta["qa_stats"] = qa_stats

    dest_dir = day_dir / brand_channel
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_mp4 = dest_dir / f"{brand_channel}_{generator}_{src_mp4.stem}.mp4"
    if move_instead_of_copy:
        shutil.move(str(src_mp4), str(dest_mp4))
    else:
        shutil.copy2(str(src_mp4), str(dest_mp4))

    stem = dest_mp4.stem
    (dest_dir / f"{stem}_caption.txt").write_text(
        f"TITLE:\n{title}\n\nCAPTION / DESCRIPTION:\n{caption}\n",
        encoding="utf-8",
    )
    meta_out = {
        **meta,
        "brand_channel": brand_channel,
        "generator": generator,
        "title": title,
        "caption": caption,
        "file_name": dest_mp4.name,
        "video_path": str(dest_mp4),
        "duration_sec": _probe_duration(dest_mp4),
        "size_mb": round(dest_mp4.stat().st_size / (1024 * 1024), 2),
        "created_at": datetime.datetime.now().isoformat(),
    }
    (dest_dir / f"{stem}_meta.json").write_text(json.dumps(meta_out, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta_out


def run_generator(brand_channel: str, generator: str, day_dir: Path, env: dict, log_file: Path, move_output: bool) -> dict:
    t0 = time.time()
    if generator == "physics":
        utc_hour = datetime.datetime.now(datetime.timezone.utc).hour
        if utc_hour >= 13:
            # Evening global prime-time slot (19:30 TRT / 16:30 UTC) -> ALWAYS Visual Brain Tests!
            script, title, caption = _PHYS_BRAIN
        else:
            # Morning/Noon slot (12:00 TRT / 09:00 UTC) -> 6 Physics Simulations in equal 1:1 order!
            p_idx = _next_rotation_index("physics_sim_idx", len(PHYSICS_SIM_FORMATS), commit=True)
            script, title, caption = PHYSICS_SIM_FORMATS[p_idx]
        if script == "02c_weapon_ball_fight.py":
            theme = random.choice(["earclacks", "obsidian", "cyber"])
            cmd = [sys.executable, "-u", script, "--theme", theme]
        elif script == "01_flag_battle_royale.py":
            theme = random.choice(["obsidian", "cyber"])
            cmd = [sys.executable, "-u", script, "--theme", theme, "--pack", "random"]
        else:
            theme = random.choice(["obsidian", "cyber"])
            cmd = [sys.executable, "-u", script, "--theme", theme]
        _run_with_retry(cmd, CHANNELS_DIR / "physics", env, log_file)
        mp4 = _newest_mp4(OUTPUT_DIR / "physics_pro", t0)
        if not mp4:
            raise FileNotFoundError("Physics generator produced no MP4.")
        return _stage_daily_pack(
            day_dir, brand_channel, generator, mp4, title, caption,
            {"format": script, "theme": theme, "language": "en"}, move_output,
        )

    if generator == "vs_card":
        vs_theme = random.choice(["cream", "neon"])
        _run_with_retry([sys.executable, "-u", "vs_card_pro.py", "--matchup", "auto", "--theme", vs_theme], CHANNELS_DIR / "bar_race", env, log_file)
        mp4 = _newest_mp4(OUTPUT_DIR / "bar_race_pro", t0)
        if not mp4:
            raise FileNotFoundError("VS Card generator produced no MP4.")
        title = "2026 Güç Karşılaştırması — Hangisi Daha Güçlü? #shorts"
        caption = "Sence hangi taraf önde? Yorumlara yaz ve arkadaşına gönder!\n\n#shorts #karşılaştırma #türkiye #istatistik #bilgi"
        return _stage_daily_pack(
            day_dir, brand_channel, "bar_race", mp4, title, caption,
            {"format": "vs_card_pro.py", "theme": vs_theme, "language": "tr"}, move_output,
        )

    if generator == "bar_race":
        theme = random.choice(["vox", "terminal"])
        _run_with_retry([sys.executable, "-u", "bar_race_pro.py", "--dataset", "random", "--theme", theme], CHANNELS_DIR / "bar_race", env, log_file)
        mp4 = _newest_mp4(OUTPUT_DIR / "bar_race_pro", t0)
        if not mp4:
            raise FileNotFoundError("Bar Race generator produced no MP4.")
        title = "Dünya Verileri Yarışıyor — Hangi Ülke Zirvede? #shorts"
        caption = "Resmi verilerle dev yarış! En çok hangi sıralama şaşırttı? Yorumlara yaz!\n\n#shorts #veriyarışı #istatistik #türkiye #bilgi"
        return _stage_daily_pack(
            day_dir, brand_channel, generator, mp4, title, caption,
            {"format": "bar_race_pro.py", "theme": theme, "language": "tr"}, move_output,
        )

    if generator == "mystery_quiz":
        _run_with_retry([sys.executable, "-u", "mystery_quiz_pro.py"], CHANNELS_DIR / "mystery_quiz", env, log_file)
        mp4 = _newest_mp4(OUTPUT_DIR / "mystery_quiz", t0)
        if not mp4:
            raise FileNotFoundError("Mystery Quiz generator produced no MP4.")
        title = "Bunu Doğru Tahmin Edebilecek Misin? #shorts"
        caption = "Cevap gelmeden videoyu durdurup tahminini yorumlara yaz — doğru bildin mi?\n\n#shorts #ilginçbilgiler #bilim #tarih #genelkültür"
        return _stage_daily_pack(
            day_dir, brand_channel, generator, mp4, title, caption,
            {"theme": "auto_noir_dossier", "language": "tr"}, move_output,
        )

    if generator == "english":
        # Strict sequential 3-format rotation: iMessage -> 3s Quiz -> 6s Spiral Cheat-Sheet!
        e_idx = _next_rotation_index("english_idx", len(ENGLISH_ROTATION), commit=True)
        eng_mode = ENGLISH_ROTATION[e_idx]
        if eng_mode == "quiz":
            theme = random.choice(["magazine", "cinema"])
            _run_with_retry([sys.executable, "-u", "daily_english_pro.py", "--theme", theme], CHANNELS_DIR / "english", env, log_file)
        else:
            theme = eng_mode
            _run_with_retry([sys.executable, "-u", "english_viral_modes.py", "--mode", eng_mode], CHANNELS_DIR / "english", env, log_file)
        mp4 = _newest_mp4(OUTPUT_DIR / "english_pro", t0)
        if not mp4:
            raise FileNotFoundError("Daily English generator produced no MP4.")
        title = "Günde 3 Viral İngilizce Kalıp Öğren! #shorts"
        caption = "Kaydet ve sesli tekrar et — hangisini ilk kez duydun? Yorumlara yaz!\n\n#shorts #ingilizce #ingilizceöğreniyorum #ingilizcekelimeler #ingilizcedersi"
        return _stage_daily_pack(
            day_dir, brand_channel, generator, mp4, title, caption,
            {"mode": eng_mode, "theme": theme, "language": "tr"}, move_output,
        )

    raise ValueError(f"Unknown generator: {generator}")


def _resolve_plan(selected_channels: List[str], both_kanal2: bool, commit_rotation: bool = True) -> List[Tuple[str, str]]:
    cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    ch_map: Dict[str, dict] = cfg["channels"]

    # Friendly aliases
    alias = {
        "physics": "kanal_1_fizik",
        "fizik": "kanal_1_fizik",
        "bilgi": "kanal_2_bilgi_soru",
        "bar_race": "kanal_2_bilgi_soru",
        "mystery_quiz": "kanal_2_bilgi_soru",
        "english": "kanal_3_ingilizce",
        "ingilizce": "kanal_3_ingilizce",
    }
    if "all" in selected_channels:
        targets = list(ch_map.keys())
    else:
        targets = []
        for s in selected_channels:
            key = alias.get(s, s)
            if key in ch_map and key not in targets:
                targets.append(key)

    plan: List[Tuple[str, str]] = []
    for ch_key in targets:
        cdef = ch_map[ch_key]
        gens = cdef["generators"]
        if len(gens) == 1:
            plan.append((ch_key, gens[0]))
        elif both_kanal2 or cdef.get("daily_mode") == "both":
            for g in gens:
                plan.append((ch_key, g))
        else:
            # Strict sequential 3-format rotation for Kanal 2 (Mystery Quiz -> Bar Race -> VS Duel!)
            b_idx = _next_rotation_index("bilgi_idx", len(BILGI_ROTATION), commit=commit_rotation)
            plan.append((ch_key, BILGI_ROTATION[b_idx]))
    return plan


def _send_webhook(url: str, summary_text: str, log_file: Path) -> None:
    if not url:
        return
    try:
        import requests
        r = requests.post(url, json={"content": summary_text, "text": summary_text}, timeout=10)
        _log(f"Webhook notified (HTTP {r.status_code}).", log_file)
    except Exception as ex:
        _log(f"Webhook warning: {ex}", log_file)


def run_dry_check(selected: List[str], both_kanal2: bool) -> int:
    print("=== 3-Channel Content Factory VPS Readiness Check ===")
    print(f"Python       : {sys.version.split()[0]}")
    print(f"Platform     : {sys.platform}")
    print(f"Video Encoder: {encoder_label()}")
    fonts = list((FACTORY_DIR / "assets" / "fonts").glob("*.ttf"))
    wb = list((FACTORY_DIR / "assets" / "datasets").glob("wb_*.json"))
    flags = list((FACTORY_DIR / "assets" / "flags").glob("*.png"))
    print(f"Bundled Fonts: {len(fonts)} TTF files")
    print(f"World Bank DB: {len(wb)} cached JSON datasets | {len(flags)} flags")
    print(f"Channel Cfg  : {'OK' if CONFIG_FILE.exists() else 'MISSING'} ({CONFIG_FILE.name})")
    plan = _resolve_plan(selected, both_kanal2, commit_rotation=False)
    print("Today's Plan :")
    for ch_k, gen in plan:
        print(f"   - {ch_k:22s} -> {gen}")
    missing = []
    for mod in ("cv2", "PIL", "numpy", "requests", "edge_tts"):
        try:
            __import__(mod)
        except Exception:
            missing.append(mod)
    print(f"Dependencies : {'ALL OK' if not missing else 'MISSING: ' + ', '.join(missing)}")
    ffmpeg_ok = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
    print(f"FFmpeg/Probe : {'OK' if ffmpeg_ok else 'MISSING!'}")
    return 0 if (not missing and ffmpeg_ok and len(fonts) >= 4 and CONFIG_FILE.exists()) else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="3-Brand-Channel Automated Content Factory Runner (VPS Ready)")
    parser.add_argument(
        "--channel",
        nargs="+",
        default=["all"],
        help="all | kanal_1_fizik | kanal_2_bilgi_soru | kanal_3_ingilizce (or aliases: physics, bilgi, english)",
    )
    parser.add_argument("--both-kanal2", action="store_true", help="Produce BOTH Mystery Quiz AND Bar Race for Kanal 2 today")
    parser.add_argument("--publish", action="store_true", help="Auto-publish generated videos via publisher/publish_daily.py")
    parser.add_argument("--cpu", action="store_true", help="Force CPU libx264 encoding (VPS test mode)")
    parser.add_argument("--move", action="store_true", help="Move MP4s into daily_ready instead of copying (saves VPS disk)")
    parser.add_argument("--keep-days", type=int, default=14, help="Auto-delete daily_ready folders older than N days (0=keep all)")
    parser.add_argument("--notify-url", default=os.environ.get("FACTORY_WEBHOOK_URL", ""), help="Optional Discord/Slack webhook URL")
    parser.add_argument("--dry-run", action="store_true", help="Verify environment & print today's 3-channel plan")
    args = parser.parse_args()

    env = os.environ.copy()
    if args.cpu:
        env["FORCE_CPU_ENCODER"] = "1"
        os.environ["FORCE_CPU_ENCODER"] = "1"
        has_nvenc.cache_clear()

    if args.dry_run:
        sys.exit(run_dry_check(args.channel, args.both_kanal2))

    today = datetime.date.today().isoformat()
    day_dir = DAILY_READY_ROOT / today
    day_dir.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / f"factory_{today}.log"
    plan = _resolve_plan(args.channel, args.both_kanal2)

    _log(f"=== DAILY FACTORY START | Date={today} | Encoder={encoder_label()} | Plan={plan} ===", log_file)
    t_start = time.time()
    results = []
    errors = []

    for brand_ch, gen in plan:
        ch_t0 = time.time()
        last_ex = None
        for qa_attempt in range(2):
            try:
                res = run_generator(brand_ch, gen, day_dir, env, log_file, args.move)
                res["render_sec"] = round(time.time() - ch_t0, 1)
                results.append(res)
                _log(
                    f"OK+QA_PASS [{brand_ch} / {gen}] -> {res['file_name']} ({res['duration_sec']}s, {res['size_mb']} MB) in {res['render_sec']}s",
                    log_file,
                )
                last_ex = None
                break
            except Exception as ex:
                last_ex = ex
                if "QA_GATE_FAILED" in str(ex) and qa_attempt == 0:
                    _log(f"QA GATE REJECTED [{brand_ch} / {gen}]: {ex} — regenerating once automatically...", log_file)
                    continue
                break
        if last_ex is not None:
            err_rec = {"brand_channel": brand_ch, "generator": gen, "error": str(last_ex), "time": datetime.datetime.now().isoformat()}
            errors.append(err_rec)
            _log(f"ERROR [{brand_ch} / {gen}]: {last_ex}", log_file)
        cleaned = _cleanup_raw_scratch()
        if cleaned:
            _log(f"Cleaned {cleaned} temporary scratch file(s).", log_file)

    _prune_old_daily_packs(args.keep_days, log_file)

    elapsed = round(time.time() - t_start, 1)
    manifest = {
        "date": today,
        "encoder": encoder_label(),
        "elapsed_sec": elapsed,
        "success_count": len(results),
        "error_count": len(errors),
        "outputs": results,
        "errors": errors,
    }
    manifest_path = day_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    summary = (
        f"Content Factory ({today}) tamamlandı! "
        f"Başarılı: {len(results)} | Hata: {len(errors)} | Süre: {elapsed}s | Encoder: {encoder_label()}"
    )
    _log(f"=== {summary} ===", log_file)
    _send_webhook(args.notify_url, summary, log_file)

    if args.publish and results:
        pub_script = FACTORY_DIR / "publisher" / "publish_daily.py"
        if pub_script.exists():
            _log("Launching ban-safe official multi-channel publisher...", log_file)
            pub_log_path = LOG_DIR / f"publish_last_{today}.log"
            pub_res = subprocess.run(
                [sys.executable, "-u", str(pub_script), "--date", today],
                cwd=str(FACTORY_DIR),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            pub_out = pub_res.stdout or ""
            print(pub_out, flush=True)
            pub_log_path.write_text(pub_out, encoding="utf-8")

            # Send crisp Telegram summary + ready-to-copy TikTok caption right after auto-publish!
            tg_tok = env.get("TELEGRAM_BOT_TOKEN", "").strip()
            tg_owner = env.get("TELEGRAM_OWNER_CHAT_ID", "").strip()
            notify_script = FACTORY_DIR / "publisher" / "notify_publish_result.py"
            if tg_tok and tg_owner and notify_script.exists():
                subprocess.run(
                    [
                        sys.executable, "-u", str(notify_script),
                        "--channel", "all",
                        "--log-file", str(pub_log_path),
                        "--manifest", str(manifest_path),
                        "--chat-id", tg_owner,
                    ],
                    cwd=str(FACTORY_DIR),
                    env=env,
                )

    if errors and not results:
        sys.exit(1)


if __name__ == "__main__":
    main()
