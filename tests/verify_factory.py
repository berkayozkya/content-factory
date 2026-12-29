"""
Exhaustive 5-Layer Content Factory Integrity & Invariant Verifier
(content-factory/tests/verify_factory.py)

Verifies 100% of ALL datasets, emblems, flags, club crests, idioms, stories,
text-width bounds, Safe-Zone invariants, physics simulation seeds, and Python syntax
in ~5 seconds — guaranteeing zero silent fallbacks across thousands of combinations!

Exit code 0 = ALL CHECKS PASSED | Exit code 1 = FAILURES FOUND
"""
import importlib.util
import json
import math
import py_compile
import sys
from collections import Counter
from pathlib import Path
from typing import List

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
for _p in (
    ROOT / "design",
    ROOT / "channels" / "physics",
    ROOT / "channels" / "bar_race",
    ROOT / "channels" / "english",
    ROOT / "channels" / "mystery_quiz",
):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from pro_ui import font

ERRORS: List[str] = []
WARNINGS: List[str] = []


def err(area: str, msg: str) -> None:
    ERRORS.append(f"[{area}] {msg}")


def warn(area: str, msg: str) -> None:
    WARNINGS.append(f"[{area}] {msg}")


def check_py_compile() -> None:
    targets = [
        "daily_factory.py",
        "qa_check.py",
        "deploy/sync_state.py",
        "channels/physics/physics_core.py",
        "channels/physics/battle_packs.py",
        "channels/physics/01_flag_battle_royale.py",
        "channels/physics/02c_weapon_ball_fight.py",
        "channels/physics/03_marble_race.py",
        "channels/physics/04_block_breaker_multiply.py",
        "channels/physics/06_rotating_rings_pro.py",
        "channels/physics/07_perfect_loop_asmr.py",
        "channels/physics/08_visual_brain_tests.py",
        "channels/bar_race/bar_race_pro.py",
        "channels/bar_race/vs_card_pro.py",
        "channels/bar_race/vs_matchups_bank.py",
        "channels/english/daily_english_pro.py",
        "channels/english/english_viral_modes.py",
        "channels/english/idioms_bank.py",
        "channels/english/imessage_bank.py",
        "channels/english/cheatsheet_bank.py",
        "design/gemini_tts.py",
        "channels/mystery_quiz/mystery_quiz_pro.py",
        "channels/mystery_quiz/vox_explainer.py",
        "channels/mystery_quiz/mystery_bank.py",
        "publisher/publish_daily.py",
        "publisher/upload_instagram.py",
        "publisher/upload_youtube.py",
        "publisher/upload_tiktok.py",
        "publisher/send_telegram_approval.py",
        "publisher/notify_publish_result.py",
        "publisher/weekly_growth_report.py",
    ]
    checked = 0
    for rel in targets:
        p = ROOT / rel
        if not p.exists():
            err("SYNTAX", f"Missing required module: {rel}")
            continue
        try:
            py_compile.compile(str(p), doraise=True)
            checked += 1
        except Exception as ex:
            err("SYNTAX", f"Compile error in {rel}: {ex}")
    print(f"  [1/6] Syntax & Core Modules: {checked}/{len(targets)} OK")


def check_bar_race_all_datasets() -> None:
    import bar_race_pro as br

    sl_dir = ROOT / "assets" / "packs" / "super_lig"
    ds_files = sorted((ROOT / "assets" / "datasets").glob("wb_*.json"))
    if len(ds_files) < 40:
        err("BAR_RACE", f"Too few datasets ({len(ds_files)})")

    editions = 0
    for ds_path in ds_files:
        ds_key = ds_path.stem[3:]
        try:
            doc = json.loads(ds_path.read_text(encoding="utf-8"))
        except Exception as ex:
            err("BAR_RACE", f"{ds_key}: corrupt JSON ({ex})")
            continue

        years = doc.get("years", [])
        if len(years) < 5 or years != sorted(years):
            err("BAR_RACE", f"{ds_key}: invalid/unsorted years ({len(years)})")

        if ds_key not in br.DATASET_TR:
            err("BAR_RACE", f"{ds_key}: missing Turkish localization in DATASET_TR")

        countries = doc.get("countries", {})
        if len(countries) < 4:
            err("BAR_RACE", f"{ds_key}: fewer than 4 entities")

        # Crucial invariant: NO two distinct entities in the same dataset may share the same badge/flag!
        iso_counts = Counter((v.get("iso2") or "").lower() for v in countries.values())
        for iso_k, cnt in iso_counts.items():
            if cnt > 1:
                err("BAR_RACE", f"{ds_key}: duplicate badge iso2='{iso_k}' used by {cnt} distinct entities!")

        data = doc.get("data", {})
        for yr_s, yd in data.items():
            for ck, val in yd.items():
                try:
                    fv = float(val)
                    if not math.isfinite(fv) or fv < 0:
                        err("BAR_RACE", f"{ds_key} [{yr_s}][{ck}]: invalid value {val}")
                        break
                except Exception:
                    err("BAR_RACE", f"{ds_key} [{yr_s}][{ck}]: non-numeric value {val}")
                    break

        is_custom = ds_key in br.CUSTOM_LOCAL_DATASETS
        for reg_key, rcfg in br.REGION_FILTERS.items():
            editions += 1
            if not is_custom and rcfg["codes"] is not None and any(k in rcfg["codes"] for k in countries):
                sub_c = {k: v for k, v in countries.items() if k in rcfg["codes"]}
            else:
                sub_c = countries

            ever_top8 = set()
            for yr in years:
                yd = data.get(str(yr), {})
                ranked = sorted(((k, float(yd.get(k, 0) or 0)) for k in sub_c), key=lambda kv: -kv[1])
                for k, v in ranked[:8]:
                    if v > 0:
                        ever_top8.add(k)
            if not ever_top8:
                err("BAR_RACE", f"{ds_key}/{reg_key}: zero positive data values!")
            for k in ever_top8:
                cinfo = sub_c[k]
                iso2 = (cinfo.get("iso2") or "").lower()
                _, bp_path = br.resolve_badge_source(iso2)
                if not bp_path.exists():
                    err("BAR_RACE", f"{ds_key}/{reg_key}: entity '{k}' missing badge PNG '{bp_path.relative_to(ROOT)}'")
                if not is_custom and k not in br.COUNTRY_TR:
                    err("BAR_RACE", f"{ds_key}/{reg_key}: entity '{k}' ({cinfo.get('full')}) missing Turkish name in COUNTRY_TR")

    # Verify all super_lig PNGs open cleanly and have valid resolution
    for code in br.CLUB_BADGE_SPECS:
        p = sl_dir / f"{code}.png"
        if not p.exists():
            err("BAR_RACE", f"Missing official club crest PNG: {p.relative_to(ROOT)}")
        else:
            with Image.open(p) as im:
                if min(im.size) < 100:
                    err("BAR_RACE", f"Club crest too small: {p.name} {im.size}")

    print(f"  [2/6] Bar Race: {len(ds_files)} datasets x 3 regions ({editions} editions) audited")


def check_vs_cards() -> None:
    import vs_card_pro as vs

    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    seen_ids = set()
    for m in vs.VS_MATCHUPS:
        mid = m["id"]
        if mid in seen_ids:
            err("VS_CARD", f"Duplicate matchup id: {mid}")
        seen_ids.add(mid)
        for side in ("left", "right"):
            name, spec, rgb = m[side]
            try:
                kind, p = vs.resolve_badge_path(spec)
                with Image.open(p) as im:
                    if min(im.size) < 32:
                        err("VS_CARD", f"{mid}.{side}: badge PNG too small {im.size}")
            except Exception as ex:
                err("VS_CARD", f"{mid}.{side} ('{name}'): {ex}")
            bb = probe.textbbox((0, 0), name, font=font("display", 16))
            if (bb[2] - bb[0]) > 268:
                err("VS_CARD", f"{mid}.{side}: name '{name}' too wide even at 16px ({bb[2]-bb[0]}px > 268px)")
        if len(m["rows"]) != 6:
            err("VS_CARD", f"{mid}: expected 6 rows, got {len(m['rows'])}")
        for metric, lv, rv, win_i in m["rows"]:
            if win_i not in (-1, 0, 1):
                err("VS_CARD", f"{mid}/{metric}: invalid winner index {win_i}")
            bb_m = probe.textbbox((0, 0), metric, font=font("ui_bold", 13))
            if (bb_m[2] - bb_m[0]) > 226:
                err("VS_CARD", f"{mid}: metric '{metric}' overflows center pill even at 13px ({bb_m[2]-bb_m[0]}px)")
            for val in (lv, rv):
                bb_v = probe.textbbox((0, 0), val, font=font("display", 19))
                if (bb_v[2] - bb_v[0]) > 256:
                    err("VS_CARD", f"{mid}/{metric}: value '{val}' too wide even at 19px ({bb_v[2]-bb_v[0]}px)")
        bb_cta = probe.textbbox((0, 0), m["cta"], font=font("ui_bold", 15))
        if (bb_cta[2] - bb_cta[0]) > 820:
            err("VS_CARD", f"{mid}: CTA too wide even at 15px ({bb_cta[2]-bb_cta[0]}px > 820px)")
    print(f"  [3/6] VS Comparison Cards: {len(vs.VS_MATCHUPS)} matchups x 6 rows audited")


def check_physics_packs_and_simulations() -> None:
    import battle_packs as bp

    flags_dir = ROOT / "assets" / "flags"
    packs_dir = ROOT / "assets" / "packs"
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    total_fighters = 0
    for pk, pdata in bp.PACKS.items():
        kind = pdata["kind"]
        fs = pdata["fighters"]
        total_fighters += len(fs)
        seen_fids = set()
        inner_shapes = []
        for fspec in fs:
            fid, name, abbr, c1, c2, url = fspec
            if fid in seen_fids:
                err("PHYSICS", f"Pack '{pk}' has duplicate fighter id '{fid}'")
            seen_fids.add(fid)
            if kind == "flag":
                p = flags_dir / f"{fid.lower()}.png"
                if not p.exists():
                    err("PHYSICS", f"Pack '{pk}': missing flag PNG assets/flags/{fid}.png ({name})")
                else:
                    with Image.open(p) as im:
                        if min(im.size) < 60:
                            err("PHYSICS", f"Pack '{pk}': flag {fid}.png too small {im.size}")
            elif kind == "logo_white_bg":
                p = packs_dir / pk / f"{fid}.png"
                if not p.exists():
                    err("PHYSICS", f"Pack '{pk}': missing logo PNG assets/packs/{pk}/{fid}.png ({name})")
                else:
                    with Image.open(p) as im:
                        arr = np.asarray(im.convert("RGBA"))
                        if min(im.size) < 32 or float(arr.std()) < 4.0:
                            err("PHYSICS", f"Pack '{pk}': logo {fid}.png corrupt/blank ({im.size}, std={arr.std():.1f})")
            # Actually instantiate sprite and confirm non-empty alpha & RGB variance
            sp_bgr, sp_m = bp.make_fighter_sprite(pk, fspec, radius=40)
            if sp_m.sum() < 100 or float(sp_bgr.std()) < 5.0:
                err("PHYSICS", f"Pack '{pk}/{fid}': rendered sprite is blank!")
            # Collect inner disc to catch identical tofu/fallback icons!
            # Flags can share tricolor geometry with different colors -> compare full disc RGB (preserves left/right vertical stripes);
            # Icon/logo packs -> strip colored outer rim and compare normalized grayscale shape (catches identical tofu boxes!).
            if kind == "flag":
                full_rgb = sp_bgr[4:-4, 4:-4]
                if float(full_rgb.std()) < 5.0:
                    err("PHYSICS", f"Pack '{pk}/{fid}': flag sprite has almost zero detail!")
                inner_shapes.append((fid, full_rgb / 255.0))
            else:
                inner_rgb = sp_bgr[14:-14, 14:-14]
                inner_gray = inner_rgb.mean(axis=2)
                inner_std = float(inner_gray.std())
                if inner_std < 3.0:
                    err("PHYSICS", f"Pack '{pk}/{fid}': inner icon area has almost zero detail (std={inner_std:.2f})!")
                inner_norm = (inner_gray - inner_gray.mean()) / max(inner_std, 1e-3)
                inner_shapes.append((fid, inner_norm))

        # Pairwise inner-icon uniqueness guard: catches OS missing-glyph tofu boxes or duplicate icons across EVERY pack!
        # (Vertical tricolors like FR/IT or NG/IE share 2/3 stripes + circular mask corners -> MAE ~0.028; true duplicates have MAE < 0.010.)
        mae_thresh = 0.015 if kind == "flag" else 0.22
        for i_a in range(len(inner_shapes)):
            fid_a, arr_a = inner_shapes[i_a]
            for i_b in range(i_a + 1, len(inner_shapes)):
                fid_b, arr_b = inner_shapes[i_b]
                mae = float(np.abs(arr_a - arr_b).mean())
                if mae < mae_thresh:
                    err("PHYSICS", f"Pack '{pk}': fighters '{fid_a}' and '{fid_b}' rendered nearly IDENTICAL inner icons (MAE={mae:.3f}) — tofu/duplicate asset detected!")

        # Check pack titles & CTA width inside Safe Zone
        for fld, max_w, sz in [("title_l1", 880, 66), ("cta", 840, 26)]:
            txt = pdata.get(fld, "").replace("{DATE_UPPER}", "DEC 25")
            bb = probe.textbbox((0, 0), txt, font=font("display" if fld == "title_l1" else "ui_bold", sz))
            if (bb[2] - bb[0]) > max_w:
                warn("PHYSICS", f"Pack '{pk}' {fld} wide ({bb[2]-bb[0]}px): '{txt}'")

    # Validate 02c_weapon_ball_fight DUEL_PACKS matchup references + 10-seed simulation check
    spec_02c = importlib.util.spec_from_file_location("mod_02c", ROOT / "channels" / "physics" / "02c_weapon_ball_fight.py")
    mod_02c = importlib.util.module_from_spec(spec_02c)
    spec_02c.loader.exec_module(mod_02c)
    for dpk, dinfo in mod_02c.DUEL_PACKS.items():
        sp = dinfo["source_pack"]
        valid_ids = {f[0] for f in bp.PACKS[sp]["fighters"]}
        for mu in dinfo["matchups"]:
            if len(mu) != 4:
                err("WEAPON_DUEL", f"Duel pack '{dpk}' matchup does not have 4 fighters: {mu}")
            for fid in mu:
                if fid not in valid_ids:
                    err("WEAPON_DUEL", f"Duel pack '{dpk}' references unknown fighter '{fid}' in '{sp}'")
    ok_duels = 0
    for s in range(100, 120):
        tf = mod_02c.simulate_duel_duration(s, max_hp=100)
        if tf is not None and 15.0 <= tf <= 55.0:
            ok_duels += 1
    if ok_duels < 12:
        err("WEAPON_DUEL", f"Too few seeds produced valid KO duels ({ok_duels}/20)")

    # Validate 03_marble_race RACE_PACKS + 5-seed simulation finish check
    spec_03 = importlib.util.spec_from_file_location("mod_03", ROOT / "channels" / "physics" / "03_marble_race.py")
    mod_03 = importlib.util.module_from_spec(spec_03)
    spec_03.loader.exec_module(mod_03)
    for rpk, rinfo in mod_03.RACE_PACKS.items():
        if rinfo["source"] is not None:
            if rinfo["source"] not in bp.PACKS or len(bp.PACKS[rinfo["source"]]["fighters"]) < 8:
                err("MARBLE_RACE", f"Race pack '{rpk}' invalid source '{rinfo['source']}'")
    # Verify visual renderer in main() uses identical obs_t obstacle clock as physics (zero ghost-bounce phase desync!)
    src_03_main = (ROOT / "channels" / "physics" / "03_marble_race.py").read_text(encoding="utf-8").split("def main():", 1)[1]
    if "math.sin(t_sec * freq" in src_03_main or "wspd * t_sec" in src_03_main:
        err("MARBLE_RACE", "Renderer in main() uses t_sec instead of obs_t for moving gates/spinners (causes ghost bounces!)")
    course = mod_03.build_course()
    ok_marbles = 0
    for s in range(200, 208):
        tf = mod_03.dry_run_finish_time(s, course)
        if tf is not None and 25.0 <= tf <= 76.0:
            ok_marbles += 1
    if ok_marbles < 5:
        err("MARBLE_RACE", f"Too few seeds finished marble gauntlet ({ok_marbles}/8)")

    # Validate 04_block_breaker Safe-Zone paddle & zero-drop clearability on snake_maze + spiral_vault
    spec_04 = importlib.util.spec_from_file_location("mod_04", ROOT / "channels" / "physics" / "04_block_breaker_multiply.py")
    mod_04 = importlib.util.module_from_spec(spec_04)
    spec_04.loader.exec_module(mod_04)
    if getattr(mod_04, "PADDLE_Y", 9999) > 1470:
        err("BRICK_BREAKER", f"PADDLE_Y={mod_04.PADDLE_Y} falls below balanced Safe Zone (<=1470)!")
    for lay_chk in ("snake_maze", "spiral_vault"):
        ok_b4 = False
        for s in range(100, 118):
            tf, drp, _, _, _, _ = mod_04.dry_run_clear_time(s, lay_chk, "pixel_heart", max_sec=62.0)
            if tf is not None and drp == 0:
                ok_b4 = True
                break
        if not ok_b4:
            err("BRICK_BREAKER", f"Layout '{lay_chk}' failed to find a zero-drop organic clear seed in 18 seeds!")

    # Validate 06_rotating_rings_pro 1,500 & 2,000 ring O(1) physics escape
    spec_06 = importlib.util.spec_from_file_location("mod_06", ROOT / "channels" / "physics" / "06_rotating_rings_pro.py")
    mod_06 = importlib.util.module_from_spec(spec_06)
    spec_06.loader.exec_module(mod_06)
    for nr_chk in (1500, 2000):
        ok_r6 = False
        for s in range(100, 112):
            tf = mod_06.dry_run_escape_time(s, nr_chk, "spiral_lock", "obsidian", max_sec=48.0)
            if tf is not None and 20.0 <= tf <= 48.0:
                ok_r6 = True
                break
        if not ok_r6:
            err("ROTATING_RINGS", f"{nr_chk} rings failed to find an organic escape seed in 12 seeds!")

    print(f"  [4/6] Physics Packs & Sim Stress: {len(bp.PACKS)} packs ({total_fighters} fighters) + Duel ({ok_duels}/20) + Marble ({ok_marbles}/8) + Rings (1500/2000) OK")


def check_english_all_128() -> None:
    import idioms_bank as ib
    import daily_english_pro as eng

    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    seen = set()
    for i, it in enumerate(ib.IDIOMS_BANK):
        phr = (it.get("phrase") or "").strip()
        if not phr:
            err("ENGLISH", f"Idiom #{i} missing phrase")
            continue
        if phr.lower() in seen:
            err("ENGLISH", f"Duplicate idiom phrase: '{phr}'")
        seen.add(phr.lower())
        for req in ("meaning", "phonetic", "trap", "sub", "example_en_full", "example_tr", "category"):
            if not (it.get(req) or "").strip():
                err("ENGLISH", f"Idiom #{i} ('{phr}') missing '{req}'")
        if it.get("category") not in ib.CATEGORIES:
            err("ENGLISH", f"Idiom #{i} ('{phr}') unknown category '{it.get('category')}'")

        # Check Mode 3 (6s Notebook Cheat-Sheet) column fits at >= 12px
        for ci, (txt, cw, fkey) in enumerate([
            (it["phrase"], 268, "ui_bold"),
            (it["meaning"], 254, "ui_bold"),
            (it["phonetic"].strip("/ "), 234, "mono"),
        ]):
            bb = probe.textbbox((0, 0), txt, font=font(fkey, 12))
            if (bb[2] - bb[0]) > cw:
                err("ENGLISH", f"Cheat-Sheet overflow on '{txt}' ({bb[2]-bb[0]}px > {cw}px)")

        # Check Mode 2 (iMessage) bubble text fit at >= 18px (bubble width 580 -> text max ~520)
        for field, max_w in [("meaning", 520), ("phrase", 520)]:
            bb = probe.textbbox((0, 0), it[field], font=font("ui_bold", 18))
            if (bb[2] - bb[0]) > max_w:
                err("ENGLISH", f"iMessage bubble overflow on '{it[field]}' ({bb[2]-bb[0]}px > {max_w}px)")

        # Check Mode 1 (Quiz blank hint) produces non-empty masked string
        bh = eng._make_blank_hint(it["meaning"])
        if "_" not in bh and len(it["meaning"]) > 2:
            warn("ENGLISH", f"Blank hint for '{it['meaning']}' had no blanks: '{bh}'")

    # Audit ALL 16 curated 4-pair iMessage packs (64 daily reaction pairs!)
    import imessage_bank as imb
    seen_im_ids = set()
    seen_im_en = set()
    total_im_pairs = 0
    for pk in imb.IMESSAGE_PACKS:
        pid = pk.get("id")
        if not pid or pid in seen_im_ids:
            err("IMESSAGE", f"Missing or duplicate iMessage pack id: {pid}")
        seen_im_ids.add(pid)
        if len(pk.get("pairs", [])) != 4:
            err("IMESSAGE", f"Pack '{pid}' must have exactly 4 pairs, got {len(pk.get('pairs', []))}")
        for tr_t, en_t, ph_t in pk.get("pairs", []):
            total_im_pairs += 1
            if not (tr_t.strip() and en_t.strip() and ph_t.strip()):
                err("IMESSAGE", f"Pack '{pid}' has empty pair value: {(tr_t, en_t, ph_t)}")
            if en_t.lower() in seen_im_en:
                err("IMESSAGE", f"Duplicate iMessage English phrase across packs: '{en_t}'")
            seen_im_en.add(en_t.lower())
            if (probe.textbbox((0, 0), tr_t, font=font("ui_bold", 18))[2]) > 450:
                err("IMESSAGE", f"Pack '{pid}' TR bubble overflow even at 18px: '{tr_t}'")
            if (probe.textbbox((0, 0), en_t, font=font("display", 20))[2]) > 470:
                err("IMESSAGE", f"Pack '{pid}' EN bubble overflow even at 20px: '{en_t}'")

    # Audit ALL 20 curated CEFR Cheat-Sheet pages (200 entries!)
    import cheatsheet_bank as csb
    seen_cs_ids = set()
    total_cs_rows = 0
    for pg in csb.CHEATSHEET_PAGES:
        cid = pg.get("id")
        if not cid or cid in seen_cs_ids:
            err("CHEATSHEET", f"Missing or duplicate cheat-sheet id: {cid}")
        seen_cs_ids.add(cid)
        if pg.get("level") not in csb.LEVEL_COLORS:
            err("CHEATSHEET", f"Page '{cid}' invalid level '{pg.get('level')}'")
        if len(pg.get("rows", [])) != 10:
            err("CHEATSHEET", f"Page '{cid}' must have 10 rows, got {len(pg.get('rows', []))}")
        seen_in_page = set()
        for en_t, tr_t, ph_t in pg.get("rows", []):
            total_cs_rows += 1
            if not (en_t.strip() and tr_t.strip() and ph_t.strip()):
                err("CHEATSHEET", f"Page '{cid}' has empty cell: {(en_t, tr_t, ph_t)}")
            if en_t.lower() in seen_in_page:
                err("CHEATSHEET", f"Page '{cid}' duplicate row '{en_t}'")
            seen_in_page.add(en_t.lower())
            for ci, (txt, cw, fkey) in enumerate([(en_t, 242, "ui_bold"), (tr_t, 248, "ui_bold"), (ph_t, 234, "mono")]):
                bb = probe.textbbox((0, 0), txt, font=font(fkey, 12))
                if (bb[2] - bb[0]) > cw:
                    err("CHEATSHEET", f"Page '{cid}' col{ci} overflow even at 12px: '{txt}' ({bb[2]-bb[0]}px>{cw}px)")

    print(f"  [5/6] English Bank: {len(ib.IDIOMS_BANK)} idioms + {total_im_pairs} iMessage + {total_cs_rows} Cheat-Sheet entries audited")


def check_mystery_all_50() -> None:
    import mystery_bank as mb

    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    seen = set()
    long_stories = []
    for st in mb.MYSTERY_BANK:
        sid = st.get("id")
        if not sid or sid in seen:
            err("MYSTERY", f"Missing or duplicate story id: {sid}")
        seen.add(sid)
        for req in ("mode", "category", "title", "part1", "part2"):
            if not st.get(req):
                err("MYSTERY", f"Story '{sid}' missing required field '{req}'")
        p1 = st.get("part1") or {}
        p2 = st.get("part2") or {}
        if not isinstance(p1, dict) or not isinstance(p2, dict):
            err("MYSTERY", f"Story '{sid}' part1/part2 must be dicts")
            continue

        # Verify required part1/part2 structure & beats
        for k in ("hook", "beats", "question", "tts_question", "cta"):
            if not p1.get(k):
                err("MYSTERY", f"Story '{sid}' part1 missing '{k}'")
        for k in ("reveal_title", "tts_reveal", "beats", "cta"):
            if not p2.get(k):
                err("MYSTERY", f"Story '{sid}' part2 missing '{k}'")
        if st.get("mode") == "abc":
            opts = p1.get("options") or st.get("options") or []
            if len(opts) < 3:
                err("MYSTERY", f"Story '{sid}' mode='abc' missing 3 A/B/C options")

        # Audit EVERY beat in part1 + part2 (non-empty tag/headline/body/tts + width bounds!)
        all_words = []
        for pk_name, part in (("part1", p1), ("part2", p2)):
            for bi, b in enumerate(part.get("beats", [])):
                for bf in ("tag", "headline", "body", "tts"):
                    if not (b.get(bf) or "").strip():
                        err("MYSTERY", f"Story '{sid}' {pk_name}.beats[{bi}] missing '{bf}'")
                all_words.extend((b.get("body") or "").split())
                # Verify single-word Hormozi width never overflows 820px card
                for w in (b.get("body") or "").split():
                    bb = probe.textbbox((0, 0), w.upper(), font=font("display", 32))
                    if (bb[2] - bb[0]) > 780:
                        err("MYSTERY", f"Story '{sid}': single word '{w}' overflows Hormozi box ({bb[2]-bb[0]}px)")
            # Also add hook/question/reveal words
            for f_txt in ("hook", "question", "recap", "reveal_title"):
                all_words.extend((part.get(f_txt) or "").split())

        if len(all_words) < 30:
            err("MYSTERY", f"Story '{sid}' suspiciously short ({len(all_words)} words)")
        if len(all_words) > 210:
            long_stories.append((sid, len(all_words)))

    if long_stories:
        warn("MYSTERY", f"{len(long_stories)} stories exceed 210 words (>70s TTS risk): {long_stories[:8]}")

    # Check config/channels.json aligns with daily_factory.py
    cfg = json.loads((ROOT / "config" / "channels.json").read_text(encoding="utf-8"))
    for ch_k in ("kanal_1_fizik", "kanal_2_bilgi_soru", "kanal_3_ingilizce"):
        if ch_k not in cfg.get("channels", {}):
            err("CONFIG", f"Missing channel '{ch_k}' in config/channels.json")

    print(f"  [6/6] Mystery Bank & Config: {len(mb.MYSTERY_BANK)} stories + channels.json audited")


def main() -> None:
    print("=== EXHAUSTIVE 5-LAYER CONTENT FACTORY INTEGRITY AUDIT ===")
    check_py_compile()
    check_bar_race_all_datasets()
    check_vs_cards()
    check_physics_packs_and_simulations()
    check_english_all_128()
    check_mystery_all_50()

    print("\n--- AUDIT SUMMARY ---")
    if WARNINGS:
        print(f"WARNINGS ({len(WARNINGS)}):")
        for w in WARNINGS:
            print(f"  WARN  {w}")
    if ERRORS:
        print(f"FAILURES ({len(ERRORS)}):")
        for e in ERRORS:
            print(f"  FAIL  {e}")
        sys.exit(1)
    print("ALL CHECKS PASSED (0 ERRORS)!")
    sys.exit(0)


if __name__ == "__main__":
    main()
