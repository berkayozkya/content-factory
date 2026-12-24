"""
Vox / Johnny Harris Style 60 FPS Documentary Visual Engine (Channel 4 — 100% Free, Keyless & VPS/CPU-Friendly!)
(content-factory/channels/mystery_quiz/doc_visuals.py)

Replaces abstract geometric shapes with REAL, high-resolution, sentence-matched documentary photography
automatically fetched from keyless Openverse (Creative Commons) + Wikipedia REST Media-List APIs,
cached locally on disk, and animated at 60 FPS with:
  - Subpixel-smooth Ken Burns cinematic camera motion (zoom-in, zoom-out, pan-left, pan-right, tilt)
  - Noir / Dossier editorial color grading & documentary vignette
  - Google Fonts Vox-style live stat badges & archival film callouts (ZERO cv2.putText!)
  - Strict Phase-1 Anti-Spoiler image separation (mystery clue photos before reveal -> REAL proof photos after reveal!)
  - Strict ZERO-REPEAT guarantee (no photo URL is ever reused inside the same video)
"""
import hashlib
import math
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
CACHE_ROOT = FACTORY_DIR / "assets" / "mystery_photos"
CACHE_ROOT.mkdir(parents=True, exist_ok=True)

if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))

from pro_ui import draw_centered_text, font

HTTP_HEADERS = {
    "User-Agent": "ContentFactoryDocEngine/2.0 (https://github.com/local-content-factory; educational-automation)"
}

# ---------------------------------------------------------------------------
# Curated Beat-by-Beat Documentary Photo Queries for ALL 50 Stories!
# Tuple of 7 queries per story:
#   [0] Hook (Phase 1 — Spoiler-Free!)
#   [1] Phase 1 Beat 1 (Spoiler-Free!)
#   [2] Phase 1 Beat 2 (Spoiler-Free!)
#   [3] Phase 1 Beat 3 (Spoiler-Free!)
#   [4] Phase 2 Reveal + Beat 1 (REAL PROOF!)
#   [5] Phase 2 Beat 2 (Aftermath / Science)
#   [6] Phase 2 Beat 3 (Legacy / Today)
#   [7] Optional extra Phase 2 Reveal photo (if distinct from Beat 1)
# Note: Question beat reuses Hook/Beat photo smoothly blurred behind 3-2-1 radar!
# ---------------------------------------------------------------------------
STORY_PHOTO_QUERIES: Dict[str, List[str]] = {
    "titanic_baker": [
        "RMS Titanic 1912 ship", "North Atlantic iceberg ocean night",
        "Titanic lifeboat rescue ocean", "Titanic stern sinking ship deck",
        "whisky glass bottle dark", "ocean wave cold water swimmer",
        "ship deck railing sea sunset", "RMS Titanic historical crew",
    ],
    "airplane_window_hole": [
        "airplane window clouds view inside", "commercial airliner cabin windows",
        "passenger jet flying high altitude clouds", "aircraft wing sky flight clouds",
        "airplane window close up glass", "aircraft cabin window glass",
        "frosted icy airplane window sky", "commercial airplane flying blue sky",
    ],
    "swiss_fake_houses": [
        "Swiss Alps wooden chalet village", "traditional wooden alpine chalet Switzerland",
        "Swiss chalet window architecture", "Swiss Alps mountain pass road",
        "National Redoubt Switzerland bunker", "Fort de Chillon Switzerland artillery",
        "Albula railway viaduct Switzerland bridge", "underground bunker tunnel vault",
    ],
    "bull_red_color": [
        "Spanish bullfighting arena matador", "charging bull stadium Spain",
        "red cape matador arena", "Spanish bull close up horns",
        "matador red muleta bullfight", "bull eyes cattle close up",
        "historic Spanish bullring Seville", "bull running movement arena",
    ],
    "ww2_bomber_bias": [
        "World War 2 B-17 bomber aircraft", "WW2 military aircraft flying formation",
        "WW2 bomber airplane damaged wing", "WW2 aircraft cockpit radar crew",
        "WW2 bomber engine propeller close up", "aircraft mechanic inspecting airplane engine",
        "World War 2 military aviation hangar", "vintage warplane cockpit instruments",
    ],
    "eiffel_summer_height": [
        "Eiffel Tower Paris architecture", "Eiffel Tower iron lattice structure",
        "Eiffel Tower winter snow Paris", "Eiffel Tower summer sunny sky Paris",
        "iron steel bridge expansion joint heat", "Eiffel Tower top spire Paris",
        "Paris sunset Eiffel Tower silhouette", "Eiffel Tower steel beams close up",
    ],
    "mona_lisa_theft": [
        "Louvre museum Paris gallery", "Mona Lisa painting frame museum",
        "Louvre museum empty gallery corridor", "historic newspaper 1911 Paris",
        "Mona Lisa Louvre crowd tourists", "Italian art museum Florence",
        "Louvre glass pyramid Paris night", "renaissance portrait painting museum",
    ],
    "shark_older_than_trees": [
        "great white shark underwater ocean", "ocean shark swimming blue water",
        "ancient dense forest tall trees", "prehistoric fossil stone museum",
        "shark dorsal fin underwater", "greenland shark deep sea",
        "Milky Way galaxy night sky stars", "ancient fossilized shark tooth",
    ],
    "elevator_mirrors": [
        "modern hotel elevator lobby doors", "skyscraper city skyline New York",
        "elevator buttons panel interior", "people waiting elevator lobby",
        "elevator interior mirror reflection", "luxury skyscraper glass elevator",
        "modern office building architecture", "hotel lobby mirror architecture",
    ],
    "watch_10_10": [
        "luxury mechanical wristwatch close up", "vintage swiss watch dial hands",
        "watchmaker shop display luxury watches", "chronograph watch macro gear",
        "classic wristwatch 10 10 dial", "watch brand logo dial macro",
        "modern smartphone lock screen clock", "Swiss watchmaking precision workshop",
    ],
    "point_nemo": [
        "vast empty Pacific ocean horizon", "remote deep blue ocean aerial",
        "open ocean empty waves sunset", "International Space Station orbit Earth",
        "satellite reentry atmosphere space", "spacecraft capsule ocean recovery",
        "International Space Station space", "iceberg calving Antarctica ocean",
    ],
    "blood_falls": [
        "Antarctica white glacier ice cliff", "Antarctica frozen glacier valley",
        "glacier ice crevasse Antarctica", "polar expedition scientists Antarctica",
        "red iron oxide rust water rock", "frozen saltwater glacier ice",
        "Mars red planet surface crater", "Antarctica Taylor Glacier ice",
    ],
    "tunguska_1908": [
        "Siberian taiga pine forest aerial", "fallen forest trees storm devastation",
        "bright night sky glowing horizon", "dense Siberian wilderness trees",
        "asteroid fireball meteor night sky", "forest trees vertical trunks woods",
        "Saint Petersburg historic city aerial", "NASA asteroid telescope space observatory",
    ],
    "ea_nasir_tablet": [
        "ancient Mesopotamia ruins Iraq", "Sumerian cuneiform clay tablet museum",
        "ancient archaeological excavation ruins", "cuneiform writing clay close up",
        "copper ingots metal bars raw", "ancient clay tablet artifact",
        "British Museum London hall", "ancient Mesopotamian pottery museum",
    ],
    "forget_dreams": [
        "person sleeping peaceful night bedroom", "starry dreamlike night sky clouds",
        "morning alarm clock bedside sunlight", "human brain neurology glowing scan",
        "sleep laboratory EEG brain waves", "human memory neural connections",
        "notebook pen morning coffee desk", "night moon clouds silhouette",
    ],
    "shortest_war": [
        "Zanzibar historic stone town coast", "19th century British Royal Navy warship",
        "historic coastal palace Zanzibar", "naval cannon ship deck historic",
        "vintage pocket watch clock face", "wooden sailing ship harbor sea",
        "historic European embassy building", "antique artillery cannonballs museum",
    ],
    "cold_welding": [
        "astronaut spacewalk International Space Station", "polished steel metal bars close up",
        "Galileo spacecraft Jupiter NASA", "satellite antenna dish space",
        "metal welding sparks steel texture", "metallic crystal lattice close up",
        "astronaut wrench tools spacewalk", "planet Jupiter NASA space photo",
    ],
    "most_timezones": [
        "world map time zones globe", "Russia Trans-Siberian snow landscape",
        "Beijing China city clock skyline", "world clock wall airports",
        "France Paris Eiffel skyline", "Tahiti French Polynesia tropical island",
        "Amazon rainforest Brazil river border", "sunny tropical island ocean aerial",
    ],
    "immortal_honey": [
        "ancient Egyptian pharaoh tomb pyramids", "golden natural honey jar wooden dipper",
        "honeycomb bees golden macro", "pure honey pouring spoon light",
        "honeybees working hive comb", "bee honeycomb hexagonal cells macro",
        "natural raw honey glass jars", "ancient Egyptian pottery amphora",
    ],
    "chess_vs_atoms": [
        "chess board wooden pieces dramatic", "chess player thinking hand piece",
        "chess knight king macro board", "tournament chess match hall",
        "deep space Hubble galaxy cluster", "chess grandmaster board strategy",
        "supercomputer server room glowing", "classic chess pieces dramatic lighting",
    ],
    "olympic_gold_medal": [
        "Olympic gold medal ribbon podium", "Olympic stadium torch ceremony",
        "gold bullion bars vault bank", "athlete biting Olympic medal",
        "sterling silver metal bars shine", "precious gold bullion coins",
        "modern Olympic medal close up", "ancient Olympia Greece stadium ruins",
    ],
    "venus_acid_rain": [
        "planet Venus space NASA", "thick sulfuric clouds atmosphere planet",
        "volcanic surface lava landscape", "stormy golden clouds sky",
        "Venus surface Magellan radar NASA", "Mercury cratered planet space",
        "spacecraft lander desert test", "golden sunset clouds horizon",
    ],
    "db_cooper": [
        "Boeing 727 classic jet airliner", "vintage 1970s airport terminal night",
        "Pacific Northwest dark pine forest", "suitcase cash dollar bills",
        "airplane rear airstair stairs jet", "FBI investigation file documents",
        "Columbia River forest Washington", "vintage 20 dollar bills weathered",
    ],
    "strongest_muscle": [
        "human anatomy silhouette fitness", "athlete weightlifting gym strength",
        "human jaw skull anatomy sculpture", "human face profile side shadow",
        "human skull jawbone museum anatomy", "human heart anatomical model",
        "runner legs marathon track", "ancient Greek marble athlete statue",
    ],
    # --- Stories #25-#50 ---
    "hiroo_onoda": [
        "dense tropical jungle Philippines", "World War 2 Japanese soldier historic",
        "military aircraft flying over jungle", "tropical rainforest mountain trail",
        "old Japanese bookstore vintage", "vintage military rifle uniform museum",
        "katana sword historic museum", "Brazil green cattle ranch farm",
    ],
    "octopus_hearts": [
        "octopus underwater ocean coral reef", "blue ocean underwater light rays macro",
        "octopus camouflage coral reef underwater", "octopus swimming deep blue sea",
        "giant Pacific octopus underwater close up", "octopus underwater swimming ocean",
        "octopus tentacles suction cups close up", "coral reef underwater marine life",
    ],
    "self_surgery_antarctica": [
        "Antarctica snow research station winter", "Antarctica blizzard ice storm",
        "medical surgeon operating room instruments", "Antarctica polar research camp",
        "surgical mirror medical lamp clinic", "medical stethoscope operating light",
        "Antarctic expedition team historic", "Antarctica sunrise snow station",
    ],
    "venus_day_year": [
        "planet Venus glowing NASA space", "golden sunrise clouds desert horizon",
        "slow rotating globe space stars", "solar system planets orbit NASA",
        "Venus clouds ultraviolet NASA", "hot molten volcanic rock glow",
        "deep space planetary collision nebula", "Soviet Venera space probe museum",
    ],
    "olbers_paradox": [
        "deep starry night sky Milky Way", "Hubble deep field galaxies NASA",
        "dense pine forest dark tree trunks", "astronomy observatory night sky dome",
        "expanding universe galaxy clusters NASA", "distant galaxies deep space telescope",
        "infrared space telescope nebula", "Big Bang cosmic microwave night sky",
    ],
    "most_pyramids": [
        "Great Pyramids of Giza Egypt desert", "Egypt pyramid sphinx desert sunset",
        "desert sand dunes ancient ruins", "ancient stone pyramid ruins",
        "Meroe pyramids Sudan desert", "Nubian steep pyramids Sudan",
        "ancient Nubia Nile river temple", "Great Pyramid of Cholula Mexico hill",
    ],
    "rubber_ducks_ocean": [
        "container cargo ship stormy ocean", "shipping containers stacked ocean vessel",
        "yellow rubber duck floating water", "Alaska rocky coastline sea",
        "world ocean currents map Earth", "oceanographic research buoy sea",
        "Arctic sea ice floes ocean", "beach shoreline waves drift",
    ],
    "banana_dna": [
        "fresh yellow bananas bunch market", "microscopic biological cell structure",
        "chimpanzee portrait jungle close up", "DNA double helix science visual",
        "DNA molecular strand glowing science", "microscope plant cells biology",
        "fresh ripe banana macro texture", "science laboratory DNA research",
    ],
    "hate_own_voice": [
        "person listening smartphone voice message", "smartphone audio recording microphone",
        "studio condenser microphone close up", "human ear acoustic sound wave",
        "human skull acoustic resonance anatomy", "radio broadcaster studio microphone",
        "smartphone speaker microphone macro", "happy friends laughing talking cafe",
    ],
    "expensive_spice": [
        "colorful spices market bowls", "gold bullion coins luxury watch",
        "purple crocus saffron flowers field", "spice merchant glass jars market",
        "red saffron spice threads close up", "saffron flower stigma hand harvest",
        "Safranbolu historic Ottoman houses Turkey", "golden yellow saffron tea glass",
    ],
    "alcatraz_escape": [
        "Alcatraz Island San Francisco Bay", "Alcatraz prison cell bars corridor",
        "Alcatraz cell bed iron bars", "old metal spoon concrete wall",
        "yellow rubber raincoat vintage", "vintage accordion musical instrument",
        "San Francisco Bay foggy ocean currents", "Alcatraz prison museum historic",
    ],
    "mauna_kea_tallest": [
        "Mount Everest snow peak Himalayas", "Mount Everest summit mountain ridge",
        "volcanic island ocean aerial Pacific", "snowy volcano mountain peak sky",
        "Mauna Kea Hawaii volcano peak", "deep ocean underwater mountain volcano",
        "Chimborazo volcano snow Ecuador", "Mauna Kea astronomical observatories night",
    ],
    "qwerty_keyboard": [
        "modern computer keyboard keys close up", "antique vintage 1890s typewriter",
        "vintage typewriter metal hammers keys", "old mechanical typewriter desk",
        "QWERTY typewriter keyboard layout close up", "typewriter paper keys macro",
        "vintage typing competition office", "modern laptop smartphone keyboard",
    ],
    "cheetah_sprint": [
        "cheetah running fast African savanna", "cheetah sprinting full speed grass",
        "cheetah portrait close up savanna", "African savanna grassland horizon",
        "cheetah resting panting savanna shade", "cheetah breathless grass plains",
        "African lions hyenas savanna wildlife", "marathon runners endurance race road",
    ],
    "skyscraper_windows": [
        "glass skyscraper tower city view", "modern skyscraper high floor window view",
        "windy tall skyscraper clouds city", "glass facade high rise office building",
        "skyscraper atrium architecture airflow", "modern elevator doors office building",
        "commercial HVAC building rooftop units", "tall city skyscrapers aerial wind",
    ],
    "canada_lakes": [
        "Banff mountain turquoise lake Canada", "aerial view forest lakes wilderness",
        "glacier lake mountains melting ice", "northern wilderness lake canoe",
        "Canada turquoise mountain lakes aerial", "Moraine Lake Canada crystal water",
        "aerial lake island inside lake", "rocky ocean coastline Canada aerial",
    ],
    "why_planes_white": [
        "white commercial airliners airport tarmac", "white Boeing passenger plane runway",
        "airplane aircraft painting hangar", "aircraft engineer inspecting airplane wing",
        "white passenger airplane sunlight reflection", "airplane fuselage maintenance technician",
        "sunny airport apron passenger jet", "birds flying sky near airport",
    ],
    "first_computer_bug": [
        "computer code screen software developer", "1940s vintage room size mainframe computer",
        "vintage electrical relay switch wires", "historic computer logbook engineering",
        "moth insect macro wings close up", "antique laboratory notebook handwritten",
        "vintage computer scientist woman historic", "Smithsonian history museum exhibition",
    ],
    "everest_boiling": [
        "Mount Everest climbers snow ridge", "boiling water pot steam stove",
        "boiling water bubbles thermometer pot", "high altitude Himalayan peaks clouds",
        "camping stove mountain snow expedition", "egg boiling kitchen pot water",
        "stainless steel pressure cooker kitchen", "ice crystals frost space macro",
    ],
    "mariana_trench": [
        "deep dark Pacific ocean underwater", "deep ocean abyss blue light fading",
        "deep sea submersible submarine exploration", "deep ocean floor abyssal creatures",
        "ocean bathyscaphe submarine research", "Apollo astronaut walking on Moon",
        "underwater ocean plastic pollution deep", "ocean seafloor sonar mapping research",
    ],
    "pink_flamingos": [
        "flock of pink flamingos shallow lake", "grey baby flamingo chick nature",
        "flamingos standing shallow salt lake", "flamingo feeding beak water lake",
        "brine shrimp macro algae water", "fresh orange carrots beta carotene",
        "bright pink flamingo feathers close up", "colorful pink flamingos lake reflection",
    ],
    "sunlight_time": [
        "bright Sun shining Earth space NASA", "Earth and Sun solar system space",
        "laser light beam speed physics", "golden sunbeams through dark clouds",
        "solar flare glowing Sun NASA", "Earth orbit blue marble space",
        "deep space distant stars nebula", "Sun surface plasma granulation NASA",
    ],
    "paper_folding_moon": [
        "white sheet of paper folded desk", "stack of crisp white paper macro",
        "tall skyscraper looking up sky", "full Moon bright night sky",
        "Earth to Moon space distance NASA", "origami folded white paper geometry",
        "giant roll of white paper factory", "deep space observable universe galaxies",
    ],
    "most_native_speakers": [
        "world map languages flags culture", "London Big Ben red bus UK",
        "Madrid Spain historic plaza architecture", "bustling city crowd Asia street",
        "Beijing Forbidden City China architecture", "Chinese calligraphy brush ink characters",
        "traditional Chinese newspaper text", "Istanbul Bosphorus Turkey skyline",
    ],
    "why_ocean_salty": [
        "ocean waves crashing rocky shore", "mountain freshwater river waterfall valley",
        "clear river water flowing over rocks", "ocean mist sunlight evaporation clouds",
        "sun evaporating sea water rain clouds", "mountain rain clouds water cycle",
        "white sea salt crystals harvest piles", "Dead Sea floating person salt water",
    ],
    "brain_energy": [
        "human brain glowing neural network", "human head profile brain concept",
        "glowing biological neurons synapses", "electricity lightning energy spark",
        "glowing 20 watt light bulb dark", "warm LED light bulb filament",
        "huge data center server racks glowing", "chess grandmasters tournament match",
    ],
}


def _extract_metric(text: str) -> str:
    """Extracts a striking real number/year/unit from Turkish sentence for Vox-style stat badges."""
    patterns = [
        r"-?\d+(?:[.,]\d+)?\s*(?:derece|°C|cm|santimetre|metre|km|kilometre|ton|milyon|milyar|bin|saat|dakika|dk|yıl|gün|kat|%|kalp|beyin)",
        r"%\d+(?:[.,]\d+)?",
        r"\b1[5-9]\d{2}\b|\b20[0-3]\d\b",
        r"\b\d+(?:[.,]\d+)+\b",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            s = m.group(0).strip()
            s = re.sub(r"derece", "°C", s, flags=re.IGNORECASE)
            s = re.sub(r"santimetre", "CM", s, flags=re.IGNORECASE)
            s = re.sub(r"kilometre", "KM", s, flags=re.IGNORECASE)
            s = re.sub(r"dakika", "DK", s, flags=re.IGNORECASE)
            s = re.sub(r"metre", "M", s, flags=re.IGNORECASE)
            return s.upper()[:16]
    return ""


_OPENVERSE_RATE_LIMITED = False


def _openverse_search(query: str, used_urls: Set[str], limit: int = 10) -> List[str]:
    """Keyless, 100% free Openverse (Creative Commons) landscape high-res photo search."""
    global _OPENVERSE_RATE_LIMITED
    if _OPENVERSE_RATE_LIMITED:
        return []
    try:
        r = requests.get(
            "https://api.openverse.org/v1/images/",
            params={"q": query, "page_size": limit, "aspect_ratio": "wide", "size": "medium,large"},
            headers=HTTP_HEADERS,
            timeout=10,
        )
        if r.status_code == 429:
            _OPENVERSE_RATE_LIMITED = True
            return []
        if r.status_code != 200:
            return []
        out = []
        for it in r.json().get("results", []):
            url = it.get("url") or ""
            w, h = int(it.get("width") or 0), int(it.get("height") or 0)
            if not url or url in used_urls:
                continue
            low = url.lower()
            if any(ext in low for ext in (".svg", ".gif", ".tif", ".pdf")):
                continue
            if w >= 600 and h >= 360 and (w / max(1, h)) >= 1.05:
                out.append(url)
        return out
    except Exception:
        return []


def _wiki_fulltext_search(query: str, used_urls: Set[str], limit: int = 12) -> List[str]:
    """
    100% Keyless, zero-rate-limit Wikipedia Full-Text Search (pageimages + REST media-list)!
    Finds REAL encyclopedia-curated documentary photos for ANY topic reliably on any VPS!
    """
    out: List[str] = []
    seen_local: Set[str] = set()
    bad_kw = (".svg", ".ogg", ".ogv", ".webm", ".gif", ".pdf", "icon", "logo", "flag_of", "coat_of_arms", "locator_map", "commons-logo", "question_book", "ambox")
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query", "generator": "search", "gsrsearch": query, "gsrlimit": 6,
                "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 1200, "format": "json",
            },
            headers=HTTP_HEADERS,
            timeout=10,
        )
        if r.status_code != 200:
            return []
        pages = list(r.json().get("query", {}).get("pages", {}).values())
        pages.sort(key=lambda p: p.get("index", 999))
        # 1) Prefer crisp landscape pageimages directly!
        for p in pages:
            th = p.get("thumbnail") or {}
            src = th.get("source", "")
            w, h = int(th.get("width") or 0), int(th.get("height") or 0)
            low = src.lower()
            if src and src not in used_urls and src not in seen_local and not any(b in low for b in bad_kw):
                if w >= 550 and h >= 320 and (w / max(1, h)) >= 0.85:
                    seen_local.add(src)
                    out.append(src)
        # 2) Also harvest rich curated photos from the top 3 matching Wikipedia articles' REST media-list!
        for p in pages[:3]:
            title = (p.get("title") or "").replace(" ", "_")
            if not title:
                continue
            mr = requests.get(
                f"https://en.wikipedia.org/api/rest_v1/page/media-list/{title}",
                headers=HTTP_HEADERS,
                timeout=10,
            )
            if mr.status_code != 200:
                continue
            for it in mr.json().get("items", []):
                if it.get("type") != "image":
                    continue
                t_low = (it.get("title") or "").lower()
                if any(b in t_low for b in bad_kw):
                    continue
                srcset = it.get("srcset") or []
                src = srcset[-1].get("src", "") if srcset else ""
                if src.startswith("//"):
                    src = "https:" + src
                if src and src not in used_urls and src not in seen_local:
                    seen_local.add(src)
                    out.append(src)
                    if len(out) >= limit:
                        return out
        return out
    except Exception:
        return out


def _download_valid_photo(url: str, dest: Path) -> Optional[np.ndarray]:
    try:
        r = requests.get(url, headers=HTTP_HEADERS, timeout=14)
        if r.status_code != 200 or len(r.content) < 8000:
            return None
        arr = np.frombuffer(r.content, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return None
        h, w = img.shape[:2]
        if w < 460 or h < 280:
            return None
        if (w / float(h)) > 3.2 or (h / float(w)) > 1.85:
            return None
        if float(img.std()) < 14.0:
            return None
        dest.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(dest), img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
        return img
    except Exception:
        return None


def _fit_overscan_cover(img: np.ndarray, target_w: int, target_h: int, overscan: float = 1.18) -> np.ndarray:
    """Resizes & center-crops real photo to overscanned canvas so 60 FPS Ken Burns pan/zoom has ZERO borders."""
    ow = int(round(target_w * overscan))
    oh = int(round(target_h * overscan))
    ih, iw = img.shape[:2]
    scale = max(ow / float(iw), oh / float(ih))
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC)
    x0 = max(0, (nw - ow) // 2)
    y0 = max(0, (nh - oh) // 2)
    return resized[y0:y0 + oh, x0:x0 + ow].copy()


def _editorial_grade(img: np.ndarray, is_light: bool, phase: int) -> np.ndarray:
    """Applies subtle Vox/Johnny Harris editorial documentary color grading + cinematic edge vignette."""
    f = img.astype(np.float32)
    if is_light:
        # Clean warm archival editorial contrast (Dossier)
        f = np.clip((f - 128.0) * 1.07 + 129.0, 0, 255)
        f[:, :, 0] *= 0.96  # gentle warm cream balance
        f[:, :, 2] *= 1.03
    else:
        # Moody cinema Noir documentary grade
        f = np.clip((f - 120.0) * 1.14 + 114.0, 0, 255)
        if phase == 1:
            f[:, :, 0] *= 0.90  # warm suspense shadows
            f[:, :, 2] *= 1.05
        else:
            f[:, :, 0] *= 0.96
            f[:, :, 1] *= 1.05  # emerald clarity post-reveal
    # Soft corner vignette (draws eye directly to subject!)
    h, w = f.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * 0.5) / (w * 0.55)
    dy = (yy - h * 0.5) / (h * 0.55)
    rad2 = dx * dx + dy * dy
    vig = np.clip(1.0 - (0.38 if not is_light else 0.18) * np.maximum(0.0, rad2 - 0.35), 0.50, 1.0)
    f *= vig[:, :, None]
    return np.clip(f, 0, 255).astype(np.uint8)


def _fetch_photo_for_slot(story_id: str, slot_idx: int, query: str, used_urls: Set[str], backup_queries: List[str]) -> Optional[np.ndarray]:
    q_hash = hashlib.md5(query.encode("utf-8")).hexdigest()[:8]
    cache_path = CACHE_ROOT / story_id / f"slot_{slot_idx:02d}_{q_hash}.jpg"
    if cache_path.exists():
        img = cv2.imread(str(cache_path))
        if img is not None and img.shape[1] >= 480:
            return img

    # Primary: Wikipedia Full-Text Search (zero rate limits, curated encyclopedia documentary photos!)
    # Secondary: Openverse Creative Commons search (if not rate-limited)
    short_q = " ".join(query.split()[:3])
    q_list = [query]
    if short_q != query:
        q_list.append(short_q)
    q_list.extend(backup_queries)

    for q in q_list:
        for url in _wiki_fulltext_search(q, used_urls):
            used_urls.add(url)
            img = _download_valid_photo(url, cache_path)
            if img is not None:
                return img
        for url in _openverse_search(q, used_urls):
            used_urls.add(url)
            img = _download_valid_photo(url, cache_path)
            if img is not None:
                return img
        time.sleep(0.08)
    return None


def _pre_render_doc_hud(sw: int, sh: int, tag_txt: str, stat_txt: str, headline_txt: str, is_light: bool, phase: int, kind: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Pre-renders crisp Google Fonts Vox/Johnny Harris editorial overlays ONCE per segment:
      - Top-left sleek archival badge pill (e.g. 'İPUCU 01 • ALPLER')
      - Bottom-right animated stat callout pill (only if beat has a striking real number!)
      - Crisp corner camera viewfinder brackets
    """
    im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    if is_light:
        pill_bg = (22, 24, 30, 212)
        pill_txt = (250, 246, 238, 255)
        acc_rgb = (196, 52, 46) if phase == 1 else (28, 128, 92)
    else:
        pill_bg = (14, 18, 28, 212)
        pill_txt = (246, 248, 255, 255)
        acc_rgb = (255, 198, 72) if phase == 1 else (74, 242, 168)

    # Subtle documentary corner camera brackets
    br_col = (*acc_rgb, 185)
    m, bl = 18, 24
    for (x1, y1, x2, y2, x3, y3) in [
        (m, m + bl, m, m, m + bl, m),
        (sw - m - bl, m, sw - m, m, sw - m, m + bl),
        (m, sh - m - bl, m, sh - m, m + bl, sh - m),
        (sw - m - bl, sh - m, sw - m, sh - m, sw - m, sh - m - bl),
    ]:
        d.line([(x1, y1), (x2, y2), (x3, y3)], fill=br_col, width=3)

    # Top-left archival/evidence tag pill (skip on question beat so 3-2-1 radar stays ultra clean)
    if kind != "question" and tag_txt:
        lbl = ("GERÇEK KANIT" if kind == "reveal" else tag_txt.upper())[:22]
        f_tag = font("mono", 20)
        tb = d.textbbox((0, 0), lbl, font=f_tag)
        pw = (tb[2] - tb[0]) + 42
        ph = 38
        px, py = 32, 30
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=10, fill=pill_bg, outline=(*acc_rgb, 210), width=2)
        d.ellipse([px + 12, py + 13, px + 24, py + 25], fill=(*acc_rgb, 255))
        d.text((px + 32, py + 8), lbl, font=f_tag, fill=pill_txt)

    # Bottom-right Vox stat badge ONLY when beat has an actual number/metric!
    if kind not in ("question", "reveal") and stat_txt:
        f_st = font("display", 32)
        sb = d.textbbox((0, 0), stat_txt, font=f_st)
        sw_b = (sb[2] - sb[0]) + 40
        sh_b = 54
        bx1 = sw - 32 - sw_b
        by1 = sh - 30 - sh_b
        d.rounded_rectangle([bx1, by1, bx1 + sw_b, by1 + sh_b], radius=12, fill=(*acc_rgb, 238))
        st_fg = (18, 22, 30, 255) if (not is_light) else (255, 255, 255, 255)
        draw_centered_text(d, bx1 + sw_b // 2, by1 + 9, stat_txt, f_st, st_fg)

    arr = np.asarray(im, dtype=np.float32)
    bgr = arr[:, :, [2, 1, 0]]
    a = arr[:, :, 3:4] / 255.0
    mask = a[:, :, 0] > 0.01
    return mask, bgr[mask], a[mask]


def build_doc_story_specs(story: dict, segments: List[dict], sw: int, sh: int, is_light: bool) -> List[dict]:
    """
    Fetches & prepares REAL documentary photography for every single segment of a story!
    100% spoiler-free in Phase 1, 100% zero-repeat, cached on disk for instant re-renders.
    """
    sid = story["id"]
    queries = STORY_PHOTO_QUERIES.get(sid)
    if not queries:
        # Automatic fallback for any future newly-added story!
        base = story.get("title", "history science documentary")
        queries = [base] * 8

    used_urls: Set[str] = set()
    # Map segment index (0..8) to query index in STORY_PHOTO_QUERIES:
    # 0=Hook(q0), 1=B1(q1), 2=B2(q2), 3=B3(q3), 4=Question(reuses Hook blurred!),
    # 5=Reveal(q4), 6=P2-B1(q5), 7=P2-B2(q6), 8=P2-B3(q7)
    slot_map = {0: 0, 1: 1, 2: 2, 3: 3, 5: 4, 6: 5, 7: 6, 8: 7}
    # Diverse Ken Burns camera motions so adjacent beats ALWAYS feel alive & dynamic!
    cam_modes = ["zoom_in", "pan_right", "zoom_out", "pan_left", "hold_blur", "reveal_snap", "pan_right", "zoom_in", "zoom_out"]

    fetched: Dict[int, np.ndarray] = {}
    specs: List[dict] = []

    for idx, seg in enumerate(segments):
        kind = seg["kind"]
        phase = seg["phase"]

        if kind == "question":
            # Reuse iconic Hook photo (already spoiler-free!) softly blurred for 3-2-1 countdown suspense!
            src_img = fetched.get(0)
            if src_img is None:
                src_img = np.full((sh, sw, 3), (28, 32, 42) if not is_light else (228, 224, 215), dtype=np.uint8)
            base_cov = _fit_overscan_cover(src_img, sw, sh, overscan=1.06)
            graded = _editorial_grade(base_cov, is_light, phase=1)
            blurred = cv2.GaussianBlur(graded, (31, 31), 0)
            # Darken softly for dramatic 3-2-1 countdown legibility
            blurred = np.clip(blurred.astype(np.float32) * (0.52 if not is_light else 0.78), 0, 255).astype(np.uint8)
            hud_m, hud_bgr, hud_a = _pre_render_doc_hud(sw, sh, "", "", "", is_light, phase, kind)
            specs.append({
                "kind": kind,
                "photo": blurred,
                "cam": "hold_blur",
                "hud_m": hud_m, "hud_bgr": hud_bgr, "hud_a": hud_a,
            })
            continue

        qi = slot_map.get(idx, idx % len(queries))
        q_str = queries[qi % len(queries)]
        # Backup queries stay strictly within the SAME phase (never leak Phase-2 query into Phase 1!)
        phase_backups = queries[0:4] if phase == 1 else queries[4:8]
        raw_img = _fetch_photo_for_slot(sid, qi, q_str, used_urls, phase_backups)
        if raw_img is None:
            # Ultimate safety net: use an earlier photo from the SAME phase if network is offline
            same_phase = [fetched[k] for k in sorted(fetched) if (k < 4 if phase == 1 else k >= 5)]
            raw_img = same_phase[-1] if same_phase else np.full((sh, sw, 3), (32, 36, 48), dtype=np.uint8)

        fetched[idx] = raw_img
        overscan_img = _fit_overscan_cover(raw_img, sw, sh, overscan=1.18)
        graded = _editorial_grade(overscan_img, is_light, phase)

        text_all = f"{seg.get('headline', '')} {seg.get('body', '')}"
        stat_txt = _extract_metric(text_all)
        # Strict Phase-1 anti-spoiler check on stat badge
        if phase == 1 and stat_txt:
            rev_low = story["part2"]["reveal_title"].lower()
            if len(stat_txt) >= 4 and stat_txt.lower() in rev_low:
                stat_txt = ""

        hud_m, hud_bgr, hud_a = _pre_render_doc_hud(
            sw, sh, seg.get("tag", ""), stat_txt, seg.get("headline", ""), is_light, phase, kind
        )
        specs.append({
            "kind": kind,
            "photo": graded,
            "cam": cam_modes[idx % len(cam_modes)],
            "hud_m": hud_m, "hud_bgr": hud_bgr, "hud_a": hud_a,
        })

    return specs


def render_doc_stage(spec: dict, sw: int, sh: int, lt: float, prog: float, is_light: bool, phase: int) -> np.ndarray:
    """
    Renders 1 ultra-smooth 60 FPS frame of the real documentary photo with subpixel Ken Burns camera motion
    + Vox/Johnny Harris editorial HUD + dramatic reveal flash + live question sonar!
    """
    photo = spec["photo"]
    oh, ow = photo.shape[:2]
    cam = spec["cam"]
    e = prog  # smooth linear-ease cinematic dolly (no abrupt stops!)

    if cam == "zoom_in":
        scale = 1.00 + 0.13 * e
        tx = 0.0
        ty = -6.0 * e
    elif cam == "zoom_out":
        scale = 1.14 - 0.12 * e
        tx = 0.0
        ty = 6.0 * (1.0 - e)
    elif cam == "pan_right":
        scale = 1.07 + 0.04 * e
        tx = -26.0 + 52.0 * e
        ty = 0.0
    elif cam == "pan_left":
        scale = 1.07 + 0.04 * e
        tx = 26.0 - 52.0 * e
        ty = 0.0
    elif cam == "reveal_snap":
        # Punchy documentary snap-zoom right on "Yazdıysan, cevabı veriyorum!"
        snap = 1.0 - (1.0 - min(1.0, lt / 0.45)) ** 3
        scale = 1.17 - 0.11 * snap + 0.05 * e
        tx = 0.0
        ty = 0.0
    else:  # hold_blur (Question beat)
        scale = 1.02 + 0.03 * math.sin(lt * 0.7)
        tx = 0.0
        ty = 0.0

    # Subpixel affine warp from overscanned photo center -> exact (sw, sh) stage (ZERO jitter!)
    cx_src, cy_src = ow * 0.5 + tx, oh * 0.5 + ty
    M = np.array([
        [scale, 0.0, sw * 0.5 - cx_src * scale],
        [0.0, scale, sh * 0.5 - cy_src * scale],
    ], dtype=np.float32)
    frame = cv2.warpAffine(photo, M, (sw, sh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    # Reveal beat dramatic emerald/white camera flash in first 0.30s!
    if spec["kind"] == "reveal" and lt < 0.32:
        fl = (1.0 - lt / 0.32) ** 2 * 0.55
        flash_col = np.array([185.0, 255.0, 215.0], dtype=np.float32)
        frame = np.clip(frame.astype(np.float32) * (1.0 - fl) + flash_col * fl, 0, 255).astype(np.uint8)

    # Question beat pulsing concentric sonar rings over blurred backdrop!
    if spec["kind"] == "question":
        acc_bgr = (46, 52, 196) if is_light else (72, 198, 255)
        scx, scy = sw // 2, sh // 2
        for ri in range(3):
            rr = int(42 + ((lt * 88 + ri * 72) % 215))
            alpha_r = max(0.0, 1.0 - rr / 225.0) * 0.62
            col_r = tuple(int(c * alpha_r) for c in acc_bgr)
            cv2.circle(frame, (scx, scy), rr, col_r, 3, cv2.LINE_AA)

    # Subtle bottom-edge animated documentary timeline accent line inside stage
    acc_bgr = (46, 52, 196) if (is_light and phase == 1) else ((92, 128, 28) if is_light else ((72, 198, 255) if phase == 1 else (168, 242, 74)))
    cv2.line(frame, (18, sh - 10), (int(18 + (sw - 36) * min(1.0, prog)), sh - 10), acc_bgr, 3, cv2.LINE_AA)

    # Composite pre-rendered Google Fonts archival pills & Vox stat badge ONLY on active pixels!
    hud_m = spec["hud_m"]
    if spec["hud_a"].size > 0:
        a_m = spec["hud_a"]
        frame[hud_m] = (frame[hud_m].astype(np.float32) * (1.0 - a_m) + spec["hud_bgr"] * a_m).astype(np.uint8)

    return frame
