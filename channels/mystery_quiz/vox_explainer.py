"""
Vox / Kurzgesagt Hybrid Documentary & Animated Infographic Engine (Channel 4 v5 — 100% VPS/CPU Friendly!)
(content-factory/channels/mystery_quiz/vox_explainer.py)

ZERO random stock photos. ZERO meaningless placeholder shapes.
Every single beat combines:
  1. Verified, exact-topic Wikipedia lead photography (strictly 1-2 curated encyclopedia articles per story,
     NEVER noisy keyword searches that pull random divers or malls!) softly graded as cinematic backdrop.
  2. TRUE sentence-synchronized 60 FPS Vox/Kurzgesagt animated explainer infographics on top:
       - photo_hero       : Verified real subject hero photo + smooth Ken Burns dolly + archival caption
       - split_compare    : Animated side-by-side comparison cards (e.g. Red Fe Blood vs Blue Cu Blood!)
       - checklist_reveal : 3 animated editorial clue cards popping in synced to speech (✓ / ✗ badges!)
       - xray_split       : Animated vertical X-ray scanner bar revealing Surface Illusion vs Hidden Reality!
       - count_up_stat    : Live animated Vox odometer racing from 0 -> exact beat metric + unit ring!
       - multi_pulse      : 2-3 independently animated pulsing cores/hearts (can visibly pause 1 core!)
       - radial_hub       : Animated center brain/hub + N radiating arm nodes firing live electric pulses!
       - bar_compare      : Crisp animated 2-3 horizontal data bars comparing real numbers side-by-side!
       - flow_steps       : 3 connected evolution/cause-effect cards lighting up sequentially with arrows!
       - swiss_bunker_open: Bespoke animated Swiss chalet sliding walls revealing concealed anti-tank cannon!
       - question_sonar   : Softly blurred verified subject photo + pulsing radar ring for 3-2-1 countdown!
       - reveal_proof     : Dramatic emerald flash + verified Phase-2 real evidence photo / hero visual!
"""
import hashlib
import math
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
PHOTO_CACHE = FACTORY_DIR / "assets" / "verified_wiki_photos"
STORY_ART_ROOT = FACTORY_DIR / "assets" / "story_art"
PHOTO_CACHE.mkdir(parents=True, exist_ok=True)
STORY_ART_ROOT.mkdir(parents=True, exist_ok=True)

if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))

from pro_ui import draw_centered_text, font

def _tr_upper(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper()


HTTP_HEADERS = {
    "User-Agent": "ContentFactoryVoxEngine/3.0 (educational-documentary-automation)"
}

# ---------------------------------------------------------------------------
# Exact Verified Wikipedia Page Titles per Story (Phase-1 Safe Hero, Phase-2 Proof Hero)
# Uses Wikipedia REST /page/summary/<ExactTitle> -> guaranteed 100% exact main subject photo!
# NEVER uses noisy web search!
# ---------------------------------------------------------------------------
VERIFIED_WIKI_PAGES: Dict[str, Tuple[str, str]] = {
    "titanic_baker": ("RMS_Titanic", "Sinking_of_the_Titanic"),
    "airplane_window_hole": ("Aircraft_cabin", "Cabin_pressurization"),
    "swiss_fake_houses": ("Chalet", "National_Redoubt_(Switzerland)"),
    "bull_red_color": ("Bullfighting", "Spanish_Fighting_Bull"),
    "ww2_bomber_bias": ("Boeing_B-17_Flying_Fortress", "Survivorship_bias"),
    "eiffel_summer_height": ("Eiffel_Tower", "Eiffel_Tower"),
    "mona_lisa_theft": ("Louvre", "Mona_Lisa"),
    "shark_older_than_trees": ("Great_white_shark", "Shark"),
    "elevator_mirrors": ("Elevator", "Skyscraper"),
    "watch_10_10": ("Mechanical_watch", "Wristwatch"),
    "point_nemo": ("Pole_of_inaccessibility", "Spacecraft_cemetery"),
    "blood_falls": ("Taylor_Glacier", "Blood_Falls"),
    "tunguska_1908": ("Taiga", "Tunguska_event"),
    "ea_nasir_tablet": ("Ur", "Complaint_tablet_to_Ea-n%C4%81%E1%B9%A3ir"),
    "forget_dreams": ("Dream", "Rapid_eye_movement_sleep"),
    "shortest_war": ("Zanzibar", "Anglo-Zanzibar_War"),
    "cold_welding": ("Extravehicular_activity", "Galileo_(spacecraft)"),
    "most_timezones": ("Time_zone", "Overseas_France"),
    "immortal_honey": ("Honey", "Honeycomb"),
    "chess_vs_atoms": ("Chess", "Observable_universe"),
    "olympic_gold_medal": ("Olympic_medal", "Gold_medal"),
    "venus_acid_rain": ("Venus", "Atmosphere_of_Venus"),
    "db_cooper": ("Boeing_727", "D._B._Cooper"),
    "strongest_muscle": ("Human_musculoskeletal_system", "Masseter_muscle"),
    "hiroo_onoda": ("Lubang_Island", "Hiroo_Onoda"),
    "octopus_hearts": ("Octopus", "Giant_Pacific_octopus"),
    "self_surgery_antarctica": ("Antarctica", "Leonid_Rogozov"),
    "venus_day_year": ("Venus", "Venera"),
    "olbers_paradox": ("Night_sky", "Hubble_Ultra-Deep_Field"),
    "most_pyramids": ("Giza_pyramid_complex", "Nubian_pyramids"),
    "rubber_ducks_ocean": ("Container_ship", "Friendly_Floatees"),
    "banana_dna": ("Banana", "DNA"),
    "hate_own_voice": ("Microphone", "Bone_conduction"),
    "expensive_spice": ("Crocus_sativus", "Saffron"),
    "alcatraz_escape": ("Alcatraz_Island", "June_1962_Alcatraz_escape"),
    "mauna_kea_tallest": ("Mount_Everest", "Mauna_Kea"),
    "qwerty_keyboard": ("Typewriter", "QWERTY"),
    "cheetah_sprint": ("Cheetah", "Cheetah"),
    "skyscraper_windows": ("Skyscraper", "Stack_effect"),
    "canada_lakes": ("Moraine_Lake", "List_of_lakes_of_Canada"),
    "why_planes_white": ("Airliner", "Boeing_787_Dreamliner"),
    "first_computer_bug": ("Harvard_Mark_II", "Grace_Hopper"),
    "everest_boiling": ("Mount_Everest", "Pressure_cooking"),
    "mariana_trench": ("Mariana_Trench", "Challenger_Deep"),
    "pink_flamingos": ("Flamingo", "Greater_flamingo"),
    "sunlight_time": ("Sun", "Solar_System"),
    "paper_folding_moon": ("Paper", "Moon"),
    "most_native_speakers": ("World_map", "Standard_Chinese"),
    "why_ocean_salty": ("Ocean", "Dead_Sea"),
    "brain_energy": ("Human_brain", "Neuron"),
}

# ---------------------------------------------------------------------------
# Curated Sentence-Synchronized Vox/Kurzgesagt Infographic Storyboards!
# Any story listed here gets bespoke beat-by-beat animated visuals matching EVERY sentence.
# Stories not listed here automatically get smart data-driven Vox explainer cards!
# ---------------------------------------------------------------------------
STORY_VIZ_PLANS: Dict[str, Dict[int, dict]] = {
    "swiss_fake_houses": {
        0: {"type": "photo_hero", "use": "p1", "caption": "İSVİÇRE ALPLERİ  •  GİZLİ KÖY EVLERİ"},
        1: {
            "type": "checklist_reveal",
            "title": "DIŞARIDAN NORMAL, AMA...",
            "items": [
                ("✗", "BACA", "Hiç duman çıkmıyor", "danger"),
                ("✗", "IŞIKLAR", "Gece bile yanmıyor", "danger"),
                ("✗", "KAPILAR", "Yıllardır hep kilitli", "danger"),
            ],
        },
        2: {
            "type": "xray_split",
            "title": "YAKINDAN BAKILDIĞINDA...",
            "left_tag": "GÖRÜNEN İLLÜZYON",
            "left_main": "AHŞAP & PERDE",
            "left_sub": "Duvara boyanmış sahte pencere",
            "right_tag": "ALTINDAKİ GERÇEK",
            "right_main": "KALIN BETON",
            "right_sub": "Zırhlı gizli duvar yapısı",
        },
        3: {
            "type": "count_up_stat",
            "target": 250, "suffix": "+",
            "title": "STRATEJİK DAĞ GEÇİTLERİ",
            "subtitle": "İSVİÇRE GENELİNDE SAHTE EV",
        },
        4: {"type": "question_sonar"},
        5: {"type": "reveal_proof", "use": "p2", "caption": "İSVİÇRE ULUSAL SAVUNMA HATTI (RÉDUIT)"},
        6: {
            "type": "swiss_bunker_open",
            "title": "BOYALI DUVARLAR YANA KAYIYOR",
            "badge": "GİZLİ TANKSAVAR BATARYASI",
        },
        7: {
            "type": "count_up_stat",
            "target": 3000, "suffix": "",
            "title": "SOĞUK SAVAŞ ÖNLEMİ (2014'E KADAR)",
            "subtitle": "TUZAKLI KÖPRÜ VE TÜNEL",
        },
        8: {
            "type": "flow_steps",
            "title": "GİZLİ KALELERİN DÖNÜŞÜMÜ",
            "steps": [
                ("1940'LAR", "Savaş Sığınağı"),
                ("2014", "Silahsızlanma"),
                ("BUGÜN", "Müze & Veri Merkezi"),
            ],
        },
    },
    "octopus_hearts": {
        0: {"type": "photo_hero", "use": "p1", "caption": "DERİN OKYANUS  •  AHTAPOT ANATOMİSİ"},
        1: {
            "type": "split_compare",
            "title": "KAN RENGİNİN BİYOLOJİK SIRRI",
            "left_label": "İNSAN KANI",
            "left_val": "DEMİR (Fe)",
            "left_sub": "Kırmızı oksijen taşıyıcı",
            "left_col": (220, 62, 62),
            "right_label": "AHTAPOT KANI",
            "right_val": "BAKIR (Cu)",
            "right_sub": "Mavi oksijen taşıyıcı",
            "right_col": (42, 138, 245),
        },
        2: {
            "type": "checklist_reveal",
            "title": "OLAĞANÜSTÜ SUALTI ZEKASI",
            "items": [
                ("✓", "PROBLEM ÇÖZME", "Kavanoz kapağı ve kilit açar", "ok"),
                ("✓", "HAFIZA", "İnsan yüzlerini tek tek tanır", "ok"),
                ("✓", "KAMUFLAJ", "Saniyede renk & doku değiştirir", "ok"),
            ],
        },
        3: {
            "type": "multi_pulse",
            "title": "DERİN DENİZ YAŞAM SİSTEMİ",
            "cores": [
                ("KALP SİSTEMİ", "? ADET", "accent", True),
                ("SİNİR MERKEZİ", "? ADET", "accent", True),
            ],
        },
        4: {"type": "question_sonar"},
        5: {"type": "reveal_proof", "use": "p2", "caption": "3 KALP  •  9 AYRI BEYİN SİSTEMİ"},
        6: {
            "type": "multi_pulse",
            "title": "3 KALP NASIL ÇALIŞIYOR?",
            "cores": [
                ("SOLUNGAÇ 1", "AKTİF ATIM", "ok", True),
                ("SOLUNGAÇ 2", "AKTİF ATIM", "ok", True),
                ("ANA KALP", "YÜZERKEN DURUR!", "danger", False),
            ],
        },
        7: {
            "type": "radial_hub",
            "title": "1 MERKEZ + 8 BAĞIMSIZ KOL BEYNİ",
            "center_lbl": "MERKEZ",
            "n_nodes": 8,
            "node_prefix": "K",
            "footer": "HER KOL KENDİ KARARINI VERİR",
        },
        8: {
            "type": "bar_compare",
            "title": "BU DAHİLERİN KISACIK ÖMRÜ",
            "bars": [
                ("İNSAN ÖMRÜ", 80, "~80 YIL", "muted"),
                ("AHTAPOT ÖMRÜ", 2, "SADECE 1-2 YIL", "ok"),
            ],
        },
    },
}


def _fetch_verified_wiki_photo(page_title: str) -> Optional[np.ndarray]:
    """Fetches the EXACT lead photograph of a curated Wikipedia encyclopedia page (ZERO random search!)."""
    key = hashlib.md5(page_title.encode("utf-8")).hexdigest()[:10]
    cache_p = PHOTO_CACHE / f"{re.sub(r'[^a-zA-Z0-9_]', '_', page_title)[:32]}_{key}.jpg"
    if cache_p.exists():
        img = cv2.imread(str(cache_p))
        if img is not None and img.shape[1] >= 400:
            return img
    try:
        r = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{page_title}",
            headers=HTTP_HEADERS,
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json()
            # Prefer high-res originalimage, fallback to thumbnail
            url = (data.get("originalimage") or {}).get("source") or (data.get("thumbnail") or {}).get("source")
            if url and not url.lower().endswith((".svg", ".gif")):
                ir = requests.get(url, headers=HTTP_HEADERS, timeout=14)
                if ir.status_code == 200 and len(ir.content) > 6000:
                    img = cv2.imdecode(np.frombuffer(ir.content, dtype=np.uint8), cv2.IMREAD_COLOR)
                    if img is not None and img.shape[1] >= 400 and img.shape[0] >= 260:
                        cv2.imwrite(str(cache_p), img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
                        return img
        # Fallback: first clean non-SVG photo from the exact page's media-list
        mr = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/media-list/{page_title}",
            headers=HTTP_HEADERS,
            timeout=10,
        )
        if mr.status_code == 200:
            for it in mr.json().get("items", []):
                if it.get("type") != "image":
                    continue
                tl = (it.get("title") or "").lower()
                if any(b in tl for b in (".svg", ".gif", "icon", "logo", "flag_of", "coat_of_arms")):
                    continue
                srcset = it.get("srcset") or []
                src = srcset[-1].get("src", "") if srcset else ""
                if src.startswith("//"):
                    src = "https:" + src
                if src:
                    ir = requests.get(src, headers=HTTP_HEADERS, timeout=14)
                    if ir.status_code == 200 and len(ir.content) > 6000:
                        img = cv2.imdecode(np.frombuffer(ir.content, dtype=np.uint8), cv2.IMREAD_COLOR)
                        if img is not None and img.shape[1] >= 400 and img.shape[0] >= 260:
                            cv2.imwrite(str(cache_p), img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
                            return img
    except Exception:
        pass
    return None


def _fetch_verified_wiki_gallery(page_title: str, max_photos: int = 5) -> List[np.ndarray]:
    """
    Fetches up to `max_photos` REAL verified high-res photographs directly from one exact
    Wikipedia encyclopedia article (lead photo + curated article media-list photos, cached locally!).
    Strictly filters out SVGs, icons, logos, maps & tiny thumbnails — zero random stock noise!
    """
    gal: List[np.ndarray] = []
    lead = _fetch_verified_wiki_photo(page_title)
    if lead is not None:
        gal.append(lead)
    if len(gal) >= max_photos:
        return gal

    safe_slug = re.sub(r"[^a-zA-Z0-9_]", "_", page_title)[:28]
    # Check already-cached gallery slots first
    for slot in range(1, max_photos):
        cp = PHOTO_CACHE / f"gal_{safe_slug}_{slot:02d}.jpg"
        if cp.exists():
            im = cv2.imread(str(cp))
            if im is not None and im.shape[1] >= 480:
                gal.append(im)
    if len(gal) >= max_photos:
        return gal[:max_photos]

    try:
        mr = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/media-list/{page_title}",
            headers=HTTP_HEADERS,
            timeout=10,
        )
        if mr.status_code != 200:
            return gal
        seen_hashes = {hashlib.md5(g[::8, ::8].tobytes()).hexdigest() for g in gal}
        slot_idx = 1
        for it in mr.json().get("items", []):
            if len(gal) >= max_photos:
                break
            if it.get("type") != "image":
                continue
            tl = (it.get("title") or "").lower()
            if not any(tl.endswith(ext) for ext in (".jpg", ".jpeg")):
                continue
            if any(b in tl for b in ("icon", "logo", "flag_of", "coat_of_arms", "commons-", "symbol", "map", "diagram", "chart", "signature")):
                continue
            srcset = it.get("srcset") or []
            src = srcset[-1].get("src", "") if srcset else ""
            if src.startswith("//"):
                src = "https:" + src
            if not src:
                continue
            try:
                ir = requests.get(src, headers=HTTP_HEADERS, timeout=12)
                if ir.status_code != 200 or len(ir.content) < 12000:
                    continue
                img = cv2.imdecode(np.frombuffer(ir.content, dtype=np.uint8), cv2.IMREAD_COLOR)
                if img is None:
                    continue
                ih, iw = img.shape[:2]
                if iw < 500 or ih < 300 or (iw / float(ih)) < 0.78 or (iw / float(ih)) > 2.6:
                    continue
                sig = hashlib.md5(img[::8, ::8].tobytes()).hexdigest()
                if sig in seen_hashes:
                    continue
                seen_hashes.add(sig)
                cp = PHOTO_CACHE / f"gal_{safe_slug}_{slot_idx:02d}.jpg"
                cv2.imwrite(str(cp), img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
                slot_idx += 1
                gal.append(img)
            except Exception:
                continue
    except Exception:
        pass
    return gal


def _fit_cover(img: np.ndarray, sw: int, sh: int, overscan: float = 1.14) -> np.ndarray:
    ow, oh = int(round(sw * overscan)), int(round(sh * overscan))
    ih, iw = img.shape[:2]
    sc = max(ow / float(iw), oh / float(ih))
    nw, nh = int(round(iw * sc)), int(round(ih * sc))
    rs = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_CUBIC)
    x0, y0 = max(0, (nw - ow) // 2), max(0, (nh - oh) // 2)
    return rs[y0:y0 + oh, x0:x0 + ow].copy()


def _make_blurred_backdrop(photo: Optional[np.ndarray], sw: int, sh: int, is_light: bool, phase: int) -> np.ndarray:
    """Creates a gorgeous, deeply legible documentary infographic canvas tinted with the verified subject photo."""
    if photo is not None:
        cov = _fit_cover(photo, sw, sh, overscan=1.0)
        bl = cv2.GaussianBlur(cov, (45, 45), 0).astype(np.float32)
        if is_light:
            base = np.full((sh, sw, 3), (235, 240, 246), dtype=np.float32)
            out = base * 0.84 + bl * 0.16
        else:
            base = np.full((sh, sw, 3), (26, 20, 14) if phase == 1 else (22, 28, 18), dtype=np.float32)
            out = base * 0.78 + bl * 0.22
        canvas = np.clip(out, 0, 255).astype(np.uint8)
    else:
        col = (234, 239, 246) if is_light else ((26, 20, 14) if phase == 1 else (20, 28, 18))
        canvas = np.full((sh, sw, 3), col, dtype=np.uint8)

    # Subtle Vox architectural grid
    gcol = (214, 222, 232) if is_light else (46, 40, 32)
    for gx in range(36, sw, 48):
        cv2.line(canvas, (gx, 0), (gx, sh), gcol, 1)
    for gy in range(36, sh, 48):
        cv2.line(canvas, (0, gy), (sw, gy), gcol, 1)
    return canvas


def _grade_hero_photo(photo: np.ndarray, is_light: bool, phase: int) -> np.ndarray:
    f = photo.astype(np.float32)
    if is_light:
        f = np.clip((f - 128.0) * 1.07 + 129.0, 0, 255)
    else:
        f = np.clip((f - 120.0) * 1.13 + 115.0, 0, 255)
        if phase == 1:
            f[:, :, 0] *= 0.92
            f[:, :, 2] *= 1.04
    h, w = f.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rad2 = ((xx - w * 0.5) / (w * 0.55)) ** 2 + ((yy - h * 0.5) / (h * 0.55)) ** 2
    vig = np.clip(1.0 - (0.36 if not is_light else 0.16) * np.maximum(0.0, rad2 - 0.35), 0.52, 1.0)
    f *= vig[:, :, None]
    return np.clip(f, 0, 255).astype(np.uint8)


def _rgba_to_masked(im: Image.Image) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    arr = np.asarray(im, dtype=np.float32)
    bgr = arr[:, :, [2, 1, 0]]
    a = arr[:, :, 3:4] / 255.0
    m = a[:, :, 0] > 0.01
    return m, bgr[m], a[m]


def _blend_masked(dst: np.ndarray, m: np.ndarray, bgr_m: np.ndarray, a_m: np.ndarray, mult: float = 1.0):
    if a_m.size == 0 or mult <= 0.01:
        return
    eff = a_m * mult
    dst[m] = (dst[m].astype(np.float32) * (1.0 - eff) + bgr_m * eff).astype(np.uint8)


def _colors(is_light: bool, phase: int):
    if is_light:
        return {
            "ink": (26, 24, 22),
            "muted": (105, 98, 90),
            "card": (252, 249, 244),
            "card_b": (212, 204, 194),
            "accent": (196, 52, 46) if phase == 1 else (28, 128, 92),
            "ok": (28, 138, 92),
            "danger": (205, 48, 48),
        }
    return {
        "ink": (245, 248, 255),
        "muted": (165, 174, 190),
        "card": (26, 32, 44),
        "card_b": (68, 78, 98),
        "accent": (255, 198, 72) if phase == 1 else (74, 242, 168),
        "ok": (74, 242, 168),
        "danger": (255, 86, 86),
    }


def _auto_plan_for_beat(idx: int, seg: dict, story: dict) -> dict:
    """Automatic clean documentary planner: real verified Wikipedia photos + numeric odometers (ZERO mid-word sliced text cards!)."""
    kind = seg["kind"]
    if kind == "hook":
        return {"type": "photo_hero", "use": "p1", "photo_idx": 0}
    if kind == "question":
        return {"type": "question_sonar"}
    if kind == "reveal":
        return {"type": "reveal_proof", "use": "p2", "photo_idx": 0}

    body = seg.get("body", "")
    hl = seg.get("headline", "")
    tag = seg.get("tag", "")
    # Use animated Vox count-up odometer ONLY when a real meaningful numeric stat appears in beat 3 or 7!
    m_num = re.search(r"\b(\d{1,3}(?:\.\d{3})+|\d{2,4})\b", f"{hl} {body}")
    if m_num and idx in (3, 7):
        raw_s = m_num.group(1)
        val = int(raw_s.replace(".", ""))
        if 10 <= val <= 999999 and not (1850 <= val <= 2035):
            return {"type": "count_up_stat", "target": val, "suffix": "+", "title": _tr_upper(tag), "subtitle": _tr_upper(hl)}

    # Otherwise show a distinct real verified documentary photograph with smooth Ken Burns cinema movement!
    return {"type": "photo_hero", "use": "p1" if seg["phase"] == 1 else "p2", "photo_idx": idx}


def build_vox_story_specs(story: dict, segments: List[dict], sw: int, sh: int, is_light: bool) -> List[dict]:
    """
    Builds all 9 Vox/Kurzgesagt documentary + animated infographic stage specs for a story.
    Fetches at most 2 EXACT verified Wikipedia encyclopedia photos (p1 + p2) — ZERO random images!
    """
    sid = story["id"]
    # Priority 0: Bespoke local art in assets/story_art/<story_id>/ ONLY if pre-curated (or ENABLE_CF_AI_ART=1).
    # Blind auto-FLUX is OFF by default so all 50 stories use verified real photos + sentence-synced Vox infographics!
    art_dir = STORY_ART_ROOT / sid
    if os.environ.get("ENABLE_CF_AI_ART", "0").strip() == "1" and not (art_dir / "beat_00.jpg").exists():
        try:
            from cf_ai_artist import generate_story_art, has_cf_creds
            if has_cf_creds():
                generate_story_art(story)
        except Exception as _cf_ex:
            print(f"[Vox Explainer] Cloudflare AI art fallback notice: {_cf_ex}")

    custom_art: Dict[int, np.ndarray] = {}
    if art_dir.exists():
        for b_idx in range(len(segments)):
            for ext in (".jpg", ".jpeg", ".png", ".webp"):
                cand = art_dir / f"beat_{b_idx:02d}{ext}"
                if cand.exists():
                    im_a = cv2.imread(str(cand))
                    if im_a is not None:
                        custom_art[b_idx] = im_a
                        break

    p1_title, p2_title = VERIFIED_WIKI_PAGES.get(sid, ("Earth", "Earth"))
    p1_gal = [custom_art[0]] if 0 in custom_art else _fetch_verified_wiki_gallery(p1_title, max_photos=5)
    p2_gal = [custom_art[5]] if 5 in custom_art else (_fetch_verified_wiki_gallery(p2_title, max_photos=5) if p2_title != p1_title else list(p1_gal))
    if not p2_gal:
        p2_gal = list(p1_gal)
    if not p1_gal:
        p1_gal = list(p2_gal)
    p1_raw = p1_gal[0] if p1_gal else None
    p2_raw = p2_gal[0] if p2_gal else None

    plan_map = STORY_VIZ_PLANS.get(sid, {})
    specs: List[dict] = []
    art_cams = ["zoom_in", "pan_right", "zoom_out", "pan_left", "hold_blur", "reveal_snap", "pan_right", "zoom_in", "zoom_out"]

    for idx, seg in enumerate(segments):
        phase = seg["phase"]
        c = _colors(is_light, phase)

        # If bespoke 3D AI art exists for this beat, render pure unobstructed cinema frame (zero duplicate corner badge!)
        if idx in custom_art and seg["kind"] != "question":
            is_rev = (seg["kind"] == "reveal")
            vtype = "reveal_proof" if is_rev else "photo_hero"
            cov = _fit_cover(custom_art[idx], sw, sh, overscan=1.14)
            graded = _grade_hero_photo(cov, is_light, phase)
            specs.append({
                "type": vtype,
                "viz": {"cam": art_cams[idx % len(art_cams)]},
                "hero": graded,
                "is_light": is_light,
                "phase": phase,
                "colors": c,
            })
            continue

        viz = dict(plan_map.get(idx) or _auto_plan_for_beat(idx, seg, story))
        viz.setdefault("cam", art_cams[idx % len(art_cams)])
        vtype = viz["type"]

        use_gal = p1_gal if (viz.get("use", "p1" if phase == 1 else "p2") == "p1") else p2_gal
        p_idx = int(viz.get("photo_idx", idx)) % max(1, len(use_gal))
        base_photo = use_gal[p_idx] if use_gal else (p1_raw if phase == 1 else p2_raw)
        bg_infog = _make_blurred_backdrop(base_photo, sw, sh, is_light, phase)

        spec: dict = {"type": vtype, "viz": viz, "bg": bg_infog, "is_light": is_light, "phase": phase, "colors": c}

        if vtype in ("photo_hero", "reveal_proof"):
            if base_photo is not None:
                cov = _fit_cover(base_photo, sw, sh, overscan=1.16)
                spec["hero"] = _grade_hero_photo(cov, is_light, phase)
            else:
                spec["hero"] = _fit_cover(bg_infog, sw, sh, overscan=1.16)
            # Only draw corner caption for curated storyboards with explicit caption (never duplicate auto-card!)
            cap = viz.get("caption", "")[:38]
            if cap and idx in plan_map:
                im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
                d = ImageDraw.Draw(im)
                f_c = font("mono", 20)
                cb = d.textbbox((0, 0), cap, font=f_c)
                cw = (cb[2] - cb[0]) + 44
                px, py = 26, sh - 60
                d.rounded_rectangle([px, py, px + cw, py + 40], radius=10, fill=(14, 18, 28, 215), outline=(*c["accent"], 220), width=2)
                d.ellipse([px + 14, py + 14, px + 26, py + 26], fill=(*c["accent"], 255))
                d.text((px + 34, py + 9), cap, font=f_c, fill=(248, 250, 255, 255))
                spec["hud"] = _rgba_to_masked(im)

        elif vtype == "question_sonar":
            if p1_raw is not None:
                cov = _fit_cover(p1_raw, sw, sh, overscan=1.06)
                gr = _grade_hero_photo(cov, is_light, phase=1)
                bl = cv2.GaussianBlur(gr, (33, 33), 0)
                spec["hero"] = np.clip(bl.astype(np.float32) * (0.50 if not is_light else 0.78), 0, 255).astype(np.uint8)
            else:
                spec["hero"] = bg_infog

        elif vtype == "checklist_reveal":
            # Pre-render header + 3 crisp animated Vox clue cards separately so each pops in sequentially!
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            dh = ImageDraw.Draw(im_h)
            draw_centered_text(dh, sw // 2, 26, viz["title"], font("mono", 22), (*c["accent"], 255))
            spec["hdr"] = _rgba_to_masked(im_h)

            item_layers = []
            items = viz["items"][:3]
            y0 = 92
            ch = min(132, (sh - y0 - 44 - (max(1, len(items)) - 1) * 20) // max(1, len(items)))
            gap = 20
            for ii, (sym, head, sub, tone) in enumerate(items):
                im_i = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
                di = ImageDraw.Draw(im_i)
                cy = y0 + ii * (ch + gap)
                tcol = c["danger"] if tone == "danger" else (c["ok"] if tone == "ok" else c["accent"])
                di.rounded_rectangle([54, cy, sw - 54, cy + ch], radius=20, fill=(*c["card"], 242), outline=(*tcol, 210), width=3)
                # Left icon circle + crisp vector X / ✓ glyph (ZERO missing Unicode font boxes!)
                di.ellipse([78, cy + 24, 142, cy + 88], fill=(*tcol, 235))
                fg_sym = (255, 255, 255, 255) if (is_light or tone == "danger") else (16, 20, 28, 255)
                if sym in ("✗", "X", "x"):
                    di.line([(97, cy + 43), (123, cy + 69)], fill=fg_sym, width=6)
                    di.line([(123, cy + 43), (97, cy + 69)], fill=fg_sym, width=6)
                elif sym in ("✓", "V"):
                    di.line([(95, cy + 57), (106, cy + 69), (126, cy + 44)], fill=fg_sym, width=6)
                else:
                    draw_centered_text(di, 110, cy + 38, sym, font("display", 26), fg_sym)
                di.text((168, cy + 20), head, font=font("display", 28), fill=(*c["ink"], 255))
                di.text((168, cy + 60), sub, font=font("sans", 24), fill=(*c["muted"], 255))
                item_layers.append(_rgba_to_masked(im_i))
            spec["items"] = item_layers

        elif vtype == "split_compare":
            # Pre-render left card & right card separately for dramatic animated side-by-side reveal!
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            draw_centered_text(ImageDraw.Draw(im_h), sw // 2, 24, viz["title"], font("mono", 22), (*c["accent"], 255))
            spec["hdr"] = _rgba_to_masked(im_h)

            cw = (sw - 128) // 2
            y1, y2 = 76, sh - 34
            cards = []
            for side, (lx, lbl, val, sub, scol) in enumerate([
                (44, viz["left_label"], viz["left_val"], viz["left_sub"], viz["left_col"]),
                (sw - 44 - cw, viz["right_label"], viz["right_val"], viz["right_sub"], viz["right_col"]),
            ]):
                im_c = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
                dc = ImageDraw.Draw(im_c)
                dc.rounded_rectangle([lx, y1, lx + cw, y2], radius=24, fill=(*c["card"], 244), outline=(*scol, 230), width=4)
                cx_c = lx + cw // 2
                draw_centered_text(dc, cx_c, y1 + 26, lbl, font("mono", 22), (*scol, 255))
                # Stylized droplet / color orb
                dc.ellipse([cx_c - 54, y1 + 78, cx_c + 54, y1 + 186], fill=(*scol, 240), outline=(255, 255, 255, 190), width=3)
                dc.ellipse([cx_c - 22, y1 + 98, cx_c - 2, y1 + 118], fill=(255, 255, 255, 150))
                draw_centered_text(dc, cx_c, y1 + 210, val, font("display", 38), (*c["ink"], 255))
                draw_centered_text(dc, cx_c, y1 + 274, sub[:30], font("sans", 20), (*c["muted"], 255))
                cards.append(_rgba_to_masked(im_c))
            spec["cards"] = cards

        elif vtype == "xray_split":
            # Build TWO full canvases (left = surface illusion, right = hidden concrete/steel reality) wiped by live scanner!
            left_cv = bg_infog.copy()
            right_cv = bg_infog.copy()
            # Draw stylized wooden chalet wall + painted window on LEFT; armored steel/concrete grid on RIGHT!
            im_l = Image.fromarray(cv2.cvtColor(left_cv, cv2.COLOR_BGR2RGB)).convert("RGBA")
            dl = ImageDraw.Draw(im_l)
            draw_centered_text(dl, sw // 2, 24, viz["title"], font("mono", 22), (*c["accent"], 255))
            dl.rounded_rectangle([76, 76, sw - 76, sh - 44], radius=24, fill=(116, 78, 52, 240), outline=(*c["accent"], 220), width=4)
            # Painted cozy chalet window + red flower box
            dl.rounded_rectangle([sw // 2 - 120, 128, sw // 2 + 120, 318], radius=12, fill=(238, 224, 196, 255), outline=(68, 42, 26, 255), width=6)
            dl.line([(sw // 2, 128), (sw // 2, 318)], fill=(68, 42, 26, 255), width=6)
            dl.line([(sw // 2 - 120, 223), (sw // 2 + 120, 223)], fill=(68, 42, 26, 255), width=6)
            draw_centered_text(dl, sw // 2, 344, viz["left_tag"], font("mono", 20), (255, 218, 120, 255))
            draw_centered_text(dl, sw // 2, 374, viz["left_main"], font("display", 34), (255, 255, 255, 255))
            spec["left_img"] = cv2.cvtColor(np.asarray(im_l.convert("RGB")), cv2.COLOR_RGB2BGR)

            im_r = Image.fromarray(cv2.cvtColor(right_cv, cv2.COLOR_BGR2RGB)).convert("RGBA")
            dr = ImageDraw.Draw(im_r)
            draw_centered_text(dr, sw // 2, 24, viz["title"], font("mono", 22), (*c["accent"], 255))
            dr.rounded_rectangle([76, 76, sw - 76, sh - 44], radius=24, fill=(44, 52, 64, 248), outline=(*c["ok"], 220), width=4)
            # Concrete bunker steel reinforcement lines & rivets!
            for gy in range(110, 330, 36):
                dr.line([(96, gy), (sw - 96, gy)], fill=(78, 90, 108, 200), width=3)
            for gx in range(130, sw - 120, 72):
                dr.line([(gx, 96), (gx, 326)], fill=(78, 90, 108, 180), width=2)
                dr.ellipse([gx - 5, 110 - 5, gx + 5, 110 + 5], fill=(160, 175, 195, 220))
            draw_centered_text(dr, sw // 2, 344, viz["right_tag"], font("mono", 20), (*c["ok"], 255))
            draw_centered_text(dr, sw // 2, 374, viz["right_main"], font("display", 34), (255, 255, 255, 255))
            spec["right_img"] = cv2.cvtColor(np.asarray(im_r.convert("RGB")), cv2.COLOR_RGB2BGR)

        elif vtype == "count_up_stat":
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            dh = ImageDraw.Draw(im_h)
            draw_centered_text(dh, sw // 2, 32, viz["title"], font("mono", 22), (*c["accent"], 255))
            draw_centered_text(dh, sw // 2, sh - 66, viz["subtitle"], font("display", 28), (*c["ink"], 255))
            spec["hdr"] = _rgba_to_masked(im_h)
            # Pre-render 24 smooth odometer keyframes from 0 -> target (zero per-frame Pillow cost!)
            tgt = int(viz["target"])
            sfx = viz.get("suffix", "")
            frames_num = []
            for k in range(25):
                u = 1.0 - (1.0 - k / 24.0) ** 3
                val = int(round(tgt * u))
                txt = f"{val:,}".replace(",", ".") + sfx
                im_n = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
                dn = ImageDraw.Draw(im_n)
                fsz = 102 if len(txt) <= 4 else (84 if len(txt) <= 6 else 68)
                draw_centered_text(dn, sw // 2, sh // 2 - fsz // 2 - 12, txt, font("display", fsz), (*c["accent"], 255))
                frames_num.append(_rgba_to_masked(im_n))
            spec["num_frames"] = frames_num

        elif vtype == "multi_pulse":
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            dh = ImageDraw.Draw(im_h)
            draw_centered_text(dh, sw // 2, 26, viz["title"], font("mono", 22), (*c["accent"], 255))
            cores = viz["cores"]
            n_c = len(cores)
            cw = (sw - 88 - (n_c - 1) * 24) // n_c
            positions = []
            for ci, (lbl, sub, tone, active) in enumerate(cores):
                cx_i = 44 + ci * (cw + 24) + cw // 2
                cy_i = int(sh * 0.44)
                tcol = c["danger"] if tone == "danger" else (c["ok"] if tone == "ok" else c["accent"])
                dh.rounded_rectangle([cx_i - cw // 2, 78, cx_i + cw // 2, sh - 36], radius=22, fill=(*c["card"], 236), outline=(*tcol, 215), width=3)
                draw_centered_text(dh, cx_i, sh - 134, lbl, font("display", 26), (*c["ink"], 255))
                draw_centered_text(dh, cx_i, sh - 90, sub, font("mono", 20), (*tcol, 255))
                positions.append((cx_i, cy_i, tcol, active))
            spec["hdr"] = _rgba_to_masked(im_h)
            spec["cores"] = positions

        elif vtype == "radial_hub":
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            dh = ImageDraw.Draw(im_h)
            draw_centered_text(dh, sw // 2, 20, viz["title"], font("mono", 22), (*c["accent"], 255))
            draw_centered_text(dh, sw // 2, sh - 46, viz.get("footer", ""), font("mono", 20), (*c["ink"], 255))
            # Center label
            draw_centered_text(dh, sw // 2, sh // 2 - 12, viz.get("center_lbl", "MERKEZ"), font("display", 22), (16, 22, 28, 255) if not is_light else (255, 255, 255, 255))
            spec["hdr"] = _rgba_to_masked(im_h)

        elif vtype == "bar_compare":
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            dh = ImageDraw.Draw(im_h)
            draw_centered_text(dh, sw // 2, 28, viz["title"], font("mono", 22), (*c["accent"], 255))
            bars = viz["bars"]
            max_v = max(b[1] for b in bars) or 1
            by0 = 112
            step_y = 148 if len(bars) == 2 else 108
            bar_meta = []
            for bi, (lbl, val, val_txt, tone) in enumerate(bars):
                y_row = by0 + bi * step_y
                tcol = c["ok"] if tone == "ok" else (c["accent"] if tone == "accent" else c["muted"])
                dh.text((68, y_row), lbl, font=font("display", 26), fill=(*c["ink"], 255))
                tb = dh.textbbox((0, 0), val_txt, font=font("mono", 24))
                dh.text((sw - 68 - (tb[2] - tb[0]), y_row + 4), val_txt, font=font("mono", 24), fill=(*tcol, 255))
                bar_meta.append((y_row + 44, max(0.05, val / float(max_v)), tcol))
            spec["hdr"] = _rgba_to_masked(im_h)
            spec["bars"] = bar_meta

        elif vtype == "flow_steps":
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            draw_centered_text(ImageDraw.Draw(im_h), sw // 2, 32, viz["title"], font("mono", 22), (*c["accent"], 255))
            spec["hdr"] = _rgba_to_masked(im_h)
            steps = viz["steps"][:3]
            n_s = len(steps)
            cw = (sw - 80 - (n_s - 1) * 44) // n_s
            step_layers = []
            for si, (yr, desc) in enumerate(steps):
                im_s = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
                ds = ImageDraw.Draw(im_s)
                sx = 40 + si * (cw + 44)
                cy1, cy2 = 132, sh - 84
                is_last = (si == n_s - 1)
                bcol = c["ok"] if is_last else c["accent"]
                ds.rounded_rectangle([sx, cy1, sx + cw, cy2], radius=22, fill=(*c["card"], 244), outline=(*bcol, 235), width=4 if is_last else 2)
                draw_centered_text(ds, sx + cw // 2, cy1 + 44, yr, font("mono", 24), (*bcol, 255))
                # Wrap description neatly into 2 lines max
                words = desc.split()
                l1 = " ".join(words[:2]) if len(words) > 2 else desc
                l2 = " ".join(words[2:]) if len(words) > 2 else ""
                draw_centered_text(ds, sx + cw // 2, cy1 + 106, l1, font("display", 26), (*c["ink"], 255))
                if l2:
                    draw_centered_text(ds, sx + cw // 2, cy1 + 142, l2, font("display", 26), (*c["ink"], 255))
                step_layers.append(_rgba_to_masked(im_s))
            spec["step_layers"] = step_layers
            spec["step_geom"] = (n_s, cw)

        elif vtype == "swiss_bunker_open":
            im_h = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
            dh = ImageDraw.Draw(im_h)
            draw_centered_text(dh, sw // 2, 22, viz["title"], font("mono", 22), (*c["ok"], 255))
            draw_centered_text(dh, sw // 2, sh - 48, viz["badge"], font("display", 24), (*c["ink"], 255))
            spec["hdr"] = _rgba_to_masked(im_h)

        specs.append(spec)
    return specs


def render_vox_stage(spec: dict, sw: int, sh: int, lt: float, prog: float, is_light: bool, phase: int) -> np.ndarray:
    """Renders 1 ultra-smooth 60 FPS Vox/Kurzgesagt documentary + animated infographic frame."""
    vtype = spec["type"]
    c = spec["colors"]
    acc_bgr = (c["accent"][2], c["accent"][1], c["accent"][0])
    ok_bgr = (c["ok"][2], c["ok"][1], c["ok"][0])
    dng_bgr = (c["danger"][2], c["danger"][1], c["danger"][0])

    # 1) Verified Hero Photo / Reveal Proof / Question Blur (Ken Burns 60 FPS!)
    if vtype in ("photo_hero", "reveal_proof", "question_sonar"):
        hero = spec["hero"]
        oh, ow = hero.shape[:2]
        cam = (spec.get("viz") or {}).get("cam", "zoom_in")
        if vtype == "reveal_proof":
            snap = 1.0 - (1.0 - min(1.0, lt / 0.42)) ** 3
            scale = 1.15 - 0.10 * snap + 0.05 * prog
            tx = 0.0
        elif vtype == "question_sonar":
            scale = 1.02 + 0.025 * math.sin(lt * 0.8)
            tx = 0.0
        elif cam == "zoom_out":
            scale = 1.13 - 0.11 * prog
            tx = 0.0
        elif cam == "pan_right":
            scale = 1.07 + 0.03 * prog
            tx = -24.0 + 48.0 * prog
        elif cam == "pan_left":
            scale = 1.07 + 0.03 * prog
            tx = 24.0 - 48.0 * prog
        else:
            scale = 1.01 + 0.11 * prog
            tx = -12.0 + 24.0 * prog
        M = np.array([[scale, 0.0, sw * 0.5 - (ow * 0.5 + tx) * scale],
                      [0.0, scale, sh * 0.5 - (oh * 0.5) * scale]], dtype=np.float32)
        frame = cv2.warpAffine(hero, M, (sw, sh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

        if vtype == "reveal_proof" and lt < 0.30:
            fl = (1.0 - lt / 0.30) ** 2 * 0.55
            frame = np.clip(frame.astype(np.float32) * (1.0 - fl) + np.array([185.0, 255.0, 215.0]) * fl, 0, 255).astype(np.uint8)
        if vtype == "question_sonar":
            for ri in range(3):
                rr = int(44 + ((lt * 90 + ri * 72) % 210))
                a_r = max(0.0, 1.0 - rr / 220.0) * 0.65
                cv2.circle(frame, (sw // 2, sh // 2), rr, tuple(int(v * a_r) for v in acc_bgr), 3, cv2.LINE_AA)
        if "hud" in spec:
            _blend_masked(frame, *spec["hud"])
        cv2.line(frame, (18, sh - 8), (int(18 + (sw - 36) * min(1.0, prog)), sh - 8), acc_bgr, 3, cv2.LINE_AA)
        return frame

    # 2) Vox Animated Infographics over Verified Blurred Subject Canvas!
    frame = spec["bg"].copy()

    if vtype == "checklist_reveal":
        _blend_masked(frame, *spec["hdr"])
        for ii, layer in enumerate(spec["items"]):
            appear_t = ii * 0.65
            alpha = max(0.0, min(1.0, (lt - appear_t) / 0.35))
            if alpha > 0.01:
                _blend_masked(frame, *layer, mult=alpha)

    elif vtype == "split_compare":
        _blend_masked(frame, *spec["hdr"])
        a_l = min(1.0, lt / 0.35)
        a_r = max(0.0, min(1.0, (lt - 0.55) / 0.35))
        _blend_masked(frame, *spec["cards"][0], mult=a_l)
        _blend_masked(frame, *spec["cards"][1], mult=a_r)
        # Animated pulsing VS badge in center
        if a_r > 0.2:
            r_vs = int(28 + 3 * math.sin(lt * 5.0))
            cv2.circle(frame, (sw // 2, sh // 2 + 16), r_vs, acc_bgr, -1, cv2.LINE_AA)
            cv2.circle(frame, (sw // 2, sh // 2 + 16), r_vs, (255, 255, 255), 2, cv2.LINE_AA)

    elif vtype == "xray_split":
        # Smooth sweeping vertical X-Ray scanner revealing Concrete underneath Painted Wood!
        sweep = 0.50 + 0.34 * math.sin(lt * 1.45 - 0.9)
        sx = int(76 + (sw - 152) * sweep)
        frame = spec["left_img"].copy()
        frame[:, sx:] = spec["right_img"][:, sx:]
        # Glowing vertical X-ray laser line
        cv2.line(frame, (sx, 62), (sx, sh - 32), ok_bgr, 6, cv2.LINE_AA)
        cv2.line(frame, (sx, 62), (sx, sh - 32), (255, 255, 255), 2, cv2.LINE_AA)
        cv2.circle(frame, (sx, sh // 2), 14, ok_bgr, -1, cv2.LINE_AA)
        cv2.circle(frame, (sx, sh // 2), 8, (255, 255, 255), -1, cv2.LINE_AA)

    elif vtype == "count_up_stat":
        _blend_masked(frame, *spec["hdr"])
        e = min(1.0, lt / 1.65)
        cx, cy = sw // 2, sh // 2 - 6
        cv2.circle(frame, (cx, cy), 148, (70, 78, 92) if not is_light else (200, 206, 214), 10, cv2.LINE_AA)
        cv2.ellipse(frame, (cx, cy), (148, 148), -90, 0, int(360 * (1.0 - (1.0 - e) ** 3)), acc_bgr, 12, cv2.LINE_AA)
        fi_n = min(len(spec["num_frames"]) - 1, int(e * (len(spec["num_frames"]) - 1)))
        _blend_masked(frame, *spec["num_frames"][fi_n])

    elif vtype == "multi_pulse":
        _blend_masked(frame, *spec["hdr"])
        for ci, (cx_i, cy_i, rgb_col, active) in enumerate(spec["cores"]):
            bgr_c = (rgb_col[2], rgb_col[1], rgb_col[0])
            if active:
                beat = abs(math.sin(lt * 3.8 + ci * 0.9)) ** 3
                r_core = int(42 + 14 * beat)
                cv2.circle(frame, (cx_i, cy_i), int(58 + 20 * beat), bgr_c, 3, cv2.LINE_AA)
                cv2.circle(frame, (cx_i, cy_i), r_core, bgr_c, -1, cv2.LINE_AA)
                cv2.circle(frame, (cx_i, cy_i), int(r_core * 0.45), (255, 255, 255), -1, cv2.LINE_AA)
            else:
                # Visually STOPS / pauses with dramatic pause bars (||) when octopus swims!
                pulse_stop = max(0.0, 1.0 - lt / 1.4)
                r_core = int(42 + 10 * pulse_stop * abs(math.sin(lt * 4.5)))
                cv2.circle(frame, (cx_i, cy_i), r_core, bgr_c, -1, cv2.LINE_AA)
                # Crisp Pause symbol (||) showing heart stops!
                cv2.rectangle(frame, (cx_i - 16, cy_i - 18), (cx_i - 5, cy_i + 18), (255, 255, 255), -1)
                cv2.rectangle(frame, (cx_i + 5, cy_i - 18), (cx_i + 16, cy_i + 18), (255, 255, 255), -1)

    elif vtype == "radial_hub":
        cx, cy = sw // 2, sh // 2 + 2
        n_nodes = int(spec["viz"].get("n_nodes", 8))
        rx, ry = 285, 148
        # Draw 8 curved tentacles/nerve arms radiating from center brain + live electrical pulses!
        for ni in range(n_nodes):
            ang = -math.pi / 2 + (2 * math.pi * ni / n_nodes)
            nx = int(cx + math.cos(ang) * rx)
            ny = int(cy + math.sin(ang) * ry)
            # Gentle organic octopus-arm wave
            mx = int((cx + nx) * 0.5 + math.cos(ang + 1.57) * 18 * math.sin(lt * 2.5 + ni))
            my = int((cy + ny) * 0.5 + math.sin(ang + 1.57) * 18 * math.sin(lt * 2.5 + ni))
            cv2.polylines(frame, [np.array([[cx, cy], [mx, my], [nx, ny]], np.int32)], False, ok_bgr, 5, cv2.LINE_AA)
            # Electric nerve impulse travelling along each independent arm!
            u = (lt * 0.9 + ni * 0.19) % 1.0
            px = int((1 - u) ** 2 * cx + 2 * (1 - u) * u * mx + u ** 2 * nx)
            py = int((1 - u) ** 2 * cy + 2 * (1 - u) * u * my + u ** 2 * ny)
            cv2.circle(frame, (px, py), 7, (255, 255, 255), -1, cv2.LINE_AA)
            # Independent mini-brain node at tip of each arm!
            r_n = int(20 + 5 * math.sin(lt * 5.0 + ni * 0.8))
            cv2.circle(frame, (nx, ny), r_n + 7, ok_bgr, 2, cv2.LINE_AA)
            cv2.circle(frame, (nx, ny), r_n, ok_bgr, -1, cv2.LINE_AA)
            cv2.circle(frame, (nx, ny), 7, (255, 255, 255), -1, cv2.LINE_AA)
        # Main central brain orb
        r_c = int(52 + 5 * math.sin(lt * 3.0))
        cv2.circle(frame, (cx, cy), r_c + 12, acc_bgr, 3, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), r_c, ok_bgr, -1, cv2.LINE_AA)
        _blend_masked(frame, *spec["hdr"])

    elif vtype == "bar_compare":
        _blend_masked(frame, *spec["hdr"])
        e = 1.0 - (1.0 - min(1.0, lt / 1.25)) ** 3
        bx0, bx1 = 68, sw - 68
        bw_max = bx1 - bx0
        track_col = (212, 218, 226) if is_light else (46, 54, 70)
        for y_bar, frac, rgb_col in spec["bars"]:
            bgr_c = (rgb_col[2], rgb_col[1], rgb_col[0])
            cv2.rectangle(frame, (bx0, y_bar), (bx1, y_bar + 48), track_col, -1)
            fill_w = max(16, int(bw_max * frac * e))
            cv2.rectangle(frame, (bx0, y_bar), (bx0 + fill_w, y_bar + 48), bgr_c, -1)
            cv2.rectangle(frame, (bx0, y_bar), (bx0 + fill_w, y_bar + 48), (255, 255, 255), 2)

    elif vtype == "flow_steps":
        _blend_masked(frame, *spec["hdr"])
        n_s, cw = spec["step_geom"]
        for si, layer in enumerate(spec["step_layers"]):
            al = max(0.0, min(1.0, (lt - si * 0.65) / 0.38))
            if al > 0.01:
                _blend_masked(frame, *layer, mult=al)
            if si < n_s - 1 and al > 0.5:
                ax1 = 40 + (si + 1) * cw + si * 44 + 6
                ax2 = ax1 + 32
                ay = sh // 2 + 24
                cv2.arrowedLine(frame, (ax1, ay), (ax2, ay), ok_bgr, 4, cv2.LINE_AA, tipLength=0.35)

    elif vtype == "swiss_bunker_open":
        _blend_masked(frame, *spec["hdr"])
        cx, cy = sw // 2, sh // 2 + 12
        open_p = 1.0 - (1.0 - min(1.0, max(0.0, (lt - 0.35) / 1.35))) ** 3
        bx1, by1, bx2, by2 = cx - 190, cy - 64, cx + 190, cy + 130
        # Armored dark concrete fortress interior
        cv2.rectangle(frame, (bx1, by1), (bx2, by2), (62, 68, 78), -1)
        cv2.rectangle(frame, (bx1, by1), (bx2, by2), ok_bgr, 3)
        # Anti-tank artillery barrel extending smoothly out!
        barrel_len = int(45 + open_p * 170)
        cv2.line(frame, (cx - 20, cy + 28), (cx - 20 + barrel_len, cy + 28 - int(open_p * 28)), (190, 200, 215), 18, cv2.LINE_AA)
        cv2.circle(frame, (cx - 20 + barrel_len, cy + 28 - int(open_p * 28)), 10, ok_bgr, -1, cv2.LINE_AA)
        # Sliding camouflaged chalet wooden facade walls opening left & right!
        slide = int(open_p * 155)
        cv2.rectangle(frame, (bx1 - slide, by1), (cx - slide, by2), (68, 102, 148), -1)
        cv2.rectangle(frame, (cx + slide, by1), (bx2 + slide, by2), (68, 102, 148), -1)
        cv2.rectangle(frame, (bx1 - slide + 46, by1 + 40), (bx1 - slide + 116, by1 + 112), (242, 224, 192), -1)
        cv2.rectangle(frame, (cx + slide + 68, by1 + 40), (cx + slide + 138, by1 + 112), (242, 224, 192), -1)
        roof = np.array([[bx1 - 44, by1 + 8], [cx, by1 - 86], [bx2 + 44, by1 + 8]], np.int32)
        cv2.fillPoly(frame, [roof], (52, 64, 142))

    # Crisp bottom progress rule
    cv2.line(frame, (18, sh - 8), (int(18 + (sw - 36) * min(1.0, prog)), sh - 8), acc_bgr, 3, cv2.LINE_AA)
    return frame
