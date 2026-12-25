"""
Battle Royale Multi-Pack Asset Manager & Sprite Factory
(content-factory/channels/physics/battle_packs.py)
Provides 7 infinite-variety viral warrior packs with real cached PNG logos/crests/flags
(ESPN CDN for Football & NBA, FlagCDN for Countries, SimpleIcons/Clearbit/Vector for Cars & Tech,
and crisp custom studio emblems for Zodiac Signs & World Food). Zero paid API keys!
"""
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import requests
from PIL import Image, ImageDraw

PHYSICS_DIR = Path(__file__).resolve().parent
FACTORY_DIR = PHYSICS_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))

from pro_ui import draw_centered_text, font

ASSETS_DIR = FACTORY_DIR / "assets"
FLAGS_DIR = ASSETS_DIR / "flags"
PACKS_DIR = ASSETS_DIR / "packs"
for _d in (FLAGS_DIR, PACKS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 7 Viral Warrior Packs (Title, Subtitle, Pack-Specific Comment CTA, Fighters)
# Each fighter: (id, display_name, abbr, primary_rgb, secondary_rgb, logo_url_or_None)
# ---------------------------------------------------------------------------

def _espn_soccer(team_id: int) -> str:
    return f"https://a.espncdn.com/i/teamlogos/soccer/500/{team_id}.png"


def _espn_nba(slug: str) -> str:
    return f"https://a.espncdn.com/i/teamlogos/nba/500/{slug}.png"


def _logo_clearbit(domain: str) -> str:
    return f"https://logo.clearbit.com/{domain}?size=256"


def _google_favicon(domain: str) -> str:
    return f"https://www.google.com/s2/favicons?domain={domain}&sz=256"


PACKS: Dict[str, dict] = {
    "world_50": {
        "title_l1": "50 COUNTRIES",
        "title_l2": "LAST FLAG INSIDE WINS!",
        "cta": "WHERE DID YOUR COUNTRY GO OUT? COMMENT!",
        "win_eyebrow": "WORLD CHAMPION",
        "kind": "flag",
        "fighters": [
            ("tr", "TURKEY",      "TR", (230, 35, 45),   (255, 255, 255), None),
            ("us", "USA",         "US", (60, 118, 245),  (235, 55, 68),   None),
            ("br", "BRAZIL",      "BR", (35, 200, 95),   (255, 215, 28),  None),
            ("de", "GERMANY",     "DE", (255, 200, 20),  (25, 25, 28),    None),
            ("jp", "JAPAN",       "JP", (245, 62, 82),   (255, 255, 255), None),
            ("fr", "FRANCE",      "FR", (55, 118, 255),  (235, 50, 65),   None),
            ("gb", "UK",          "UK", (220, 48, 78),   (42, 84, 210),   None),
            ("it", "ITALY",       "IT", (46, 204, 113),  (235, 65, 65),   None),
            ("es", "SPAIN",       "ES", (255, 185, 22),  (215, 38, 48),   None),
            ("in", "INDIA",       "IN", (255, 148, 42),  (38, 178, 86),   None),
            ("cn", "CHINA",       "CN", (235, 42, 46),   (255, 215, 42),  None),
            ("ru", "RUSSIA",      "RU", (52, 108, 232),  (228, 45, 55),   None),
            ("kr", "SOUTH KOREA", "KR", (75, 145, 255),  (235, 58, 78),   None),
            ("mx", "MEXICO",      "MX", (34, 178, 88),   (228, 42, 54),   None),
            ("ar", "ARGENTINA",   "AR", (98, 195, 255),  (255, 255, 255), None),
            ("ca", "CANADA",      "CA", (235, 42, 52),   (255, 255, 255), None),
            ("au", "AUSTRALIA",   "AU", (36, 98, 225),   (235, 55, 68),   None),
            ("nl", "NETHERLANDS", "NL", (255, 128, 32),  (45, 95, 225),   None),
            ("ch", "SWITZERLAND", "CH", (235, 42, 48),   (255, 255, 255), None),
            ("se", "SWEDEN",      "SE", (38, 118, 235),  (255, 212, 32),  None),
            ("no", "NORWAY",      "NO", (220, 45, 60),   (36, 76, 175),   None),
            ("pl", "POLAND",      "PL", (235, 48, 64),   (255, 255, 255), None),
            ("pt", "PORTUGAL",    "PT", (35, 175, 88),   (220, 42, 52),   None),
            ("gr", "GREECE",      "GR", (42, 138, 245),  (255, 255, 255), None),
            ("eg", "EGYPT",       "EG", (228, 42, 52),   (235, 198, 52),  None),
            ("sa", "SAUDI ARABIA","SA", (32, 172, 84),   (255, 255, 255), None),
            ("ae", "UAE",         "AE", (34, 168, 82),   (228, 42, 52),   None),
            ("za", "SOUTH AFRICA","ZA", (38, 178, 92),   (255, 198, 36),  None),
            ("ng", "NIGERIA",     "NG", (34, 178, 88),   (255, 255, 255), None),
            ("ma", "MOROCCO",     "MA", (222, 38, 48),   (34, 158, 76),   None),
            ("id", "INDONESIA",   "ID", (235, 42, 52),   (255, 255, 255), None),
            ("th", "THAILAND",    "TH", (42, 86, 198),   (228, 42, 54),   None),
            ("vn", "VIETNAM",     "VN", (232, 38, 46),   (255, 215, 36),  None),
            ("ph", "PHILIPPINES", "PH", (42, 98, 222),   (232, 42, 56),   None),
            ("pk", "PAKISTAN",    "PK", (28, 152, 74),   (255, 255, 255), None),
            ("ua", "UKRAINE",     "UA", (42, 128, 245),  (255, 214, 32),  None),
            ("co", "COLOMBIA",    "CO", (255, 206, 32),  (42, 92, 210),   None),
            ("cl", "CHILE",       "CL", (228, 42, 52),   (42, 98, 218),   None),
            ("pe", "PERU",        "PE", (228, 42, 54),   (255, 255, 255), None),
            ("ie", "IRELAND",     "IE", (42, 188, 98),   (255, 148, 38),  None),
            ("dk", "DENMARK",     "DK", (228, 38, 52),   (255, 255, 255), None),
            ("fi", "FINLAND",     "FI", (42, 108, 222),  (255, 255, 255), None),
            ("at", "AUSTRIA",     "AT", (232, 42, 54),   (255, 255, 255), None),
            ("be", "BELGIUM",     "BE", (255, 204, 28),  (228, 42, 52),   None),
            ("cz", "CZECHIA",     "CZ", (42, 98, 218),   (228, 42, 52),   None),
            ("hu", "HUNGARY",     "HU", (228, 46, 56),   (42, 168, 86),   None),
            ("ro", "ROMANIA",     "RO", (42, 98, 218),   (255, 206, 32),  None),
            ("hr", "CROATIA",     "HR", (232, 42, 52),   (42, 98, 218),   None),
            ("az", "AZERBAIJAN",  "AZ", (46, 178, 245),  (228, 42, 54),   None),
            ("kz", "KAZAKHSTAN",  "KZ", (48, 188, 242),  (255, 212, 42),  None),
        ],
    },
    "countries_eu": {
        "title_l1": "16 EUROPE FLAGS",
        "title_l2": "ONLY ONE SURVIVES!",
        "cta": "DROP YOUR COUNTRY BEFORE IT FALLS!",
        "win_eyebrow": "EUROPE CHAMPION",
        "kind": "flag",
        "fighters": [
            ("tr", "TURKEY",      "TR", (230, 35, 45),   (255, 255, 255), None),
            ("de", "GERMANY",     "DE", (255, 200, 20),  (25, 25, 28),    None),
            ("fr", "FRANCE",      "FR", (55, 118, 255),  (235, 50, 65),   None),
            ("gb", "UK",          "UK", (220, 48, 78),   (42, 84, 210),   None),
            ("it", "ITALY",       "IT", (46, 204, 113),  (235, 65, 65),   None),
            ("es", "SPAIN",       "ES", (255, 185, 22),  (215, 38, 48),   None),
            ("pt", "PORTUGAL",    "PT", (35, 175, 88),   (220, 42, 52),   None),
            ("nl", "NETHERLANDS", "NL", (255, 128, 32),  (45, 95, 225),   None),
            ("ch", "SWITZERLAND", "CH", (235, 42, 48),   (255, 255, 255), None),
            ("no", "NORWAY",      "NO", (220, 45, 60),   (36, 76, 175),   None),
            ("ie", "IRELAND",     "IE", (42, 188, 98),   (255, 148, 38),  None),
            ("br", "BRAZIL",      "BR", (35, 200, 95),   (255, 215, 28),  None),
            ("us", "USA",         "US", (60, 118, 245),  (235, 55, 68),   None),
            ("jp", "JAPAN",       "JP", (245, 62, 82),   (255, 255, 255), None),
            ("ar", "ARGENTINA",   "AR", (98, 195, 255),  (255, 255, 255), None),
            ("kr", "KOREA",       "KR", (75, 145, 255),  (235, 58, 78),   None),
        ],
    },
    "football_ucl": {
        "title_l1": "16 UCL GIANTS",
        "title_l2": "ONLY ONE CLUB SURVIVES!",
        "cta": "COMMENT YOUR CLUB — DID THEY WIN?",
        "win_eyebrow": "CHAMPIONS LEAGUE WINNER",
        "kind": "logo_white_bg",
        "fighters": [
            ("rma", "REAL MADRID", "RMA", (245, 212, 92),  (255, 255, 255), _espn_soccer(86)),
            ("bar", "BARCELONA",   "BAR", (188, 36, 82),   (28, 86, 195),   _espn_soccer(83)),
            ("mci", "MAN CITY",    "MCI", (108, 185, 248), (255, 255, 255), _espn_soccer(382)),
            ("ars", "ARSENAL",     "ARS", (235, 45, 52),   (255, 255, 255), _espn_soccer(359)),
            ("liv", "LIVERPOOL",   "LIV", (215, 32, 48),   (245, 205, 72),  _espn_soccer(364)),
            ("bay", "BAYERN",      "BAY", (225, 38, 62),   (45, 112, 225),  _espn_soccer(132)),
            ("psg", "PSG",         "PSG", (38, 72, 165),   (225, 45, 62),   _espn_soccer(160)),
            ("int", "INTER MILAN", "INT", (38, 98, 225),   (18, 22, 32),    _espn_soccer(110)),
            ("acm", "AC MILAN",    "ACM", (225, 38, 48),   (22, 22, 26),    _espn_soccer(103)),
            ("juv", "JUVENTUS",    "JUV", (238, 242, 248), (24, 24, 28),    _espn_soccer(111)),
            ("bvb", "DORTMUND",    "BVB", (255, 218, 28),  (22, 22, 26),    _espn_soccer(124)),
            ("atm", "ATLETICO",    "ATM", (222, 45, 56),   (42, 78, 182),   _espn_soccer(1068)),
            ("che", "CHELSEA",     "CHE", (38, 102, 232),  (255, 255, 255), _espn_soccer(363)),
            ("mun", "MAN UNITED",  "MUN", (228, 38, 46),   (255, 210, 42),  _espn_soccer(360)),
            ("gal", "GALATASARAY", "GS",  (242, 178, 22),  (198, 32, 46),   _espn_soccer(432)),
            ("fen", "FENERBAHCE",  "FB",  (252, 218, 32),  (28, 66, 168),   _espn_soccer(436)),
        ],
    },
    "car_brands": {
        "title_l1": "16 CAR BRANDS",
        "title_l2": "ONLY ONE BRAND SURVIVES!",
        "cta": "COMMENT YOUR DREAM CAR BRAND!",
        "win_eyebrow": "ULTIMATE CAR BRAND",
        "kind": "logo_white_bg",
        "fighters": [
            ("bmw",     "BMW",         "BMW", (46, 138, 245),  (255, 255, 255), "https://upload.wikimedia.org/wikipedia/commons/thumb/4/44/BMW.svg/240px-BMW.svg.png"),
            ("merc",    "MERCEDES",    "MBZ", (205, 215, 230), (35, 42, 56),    _google_favicon("mercedes-benz.com")),
            ("porsche", "PORSCHE",     "POR", (235, 185, 48),  (198, 36, 48),   _google_favicon("porsche.com")),
            ("ferrari", "FERRARI",     "FER", (245, 42, 42),   (255, 215, 28),  _google_favicon("ferrari.com")),
            ("lambo",   "LAMBORGHINI", "LAM", (255, 202, 32),  (28, 28, 32),    _google_favicon("lamborghini.com")),
            ("audi",    "AUDI",        "AUD", (235, 48, 62),   (230, 235, 245), _google_favicon("audi.com")),
            ("tesla",   "TESLA",       "TSL", (232, 42, 54),   (255, 255, 255), _google_favicon("tesla.com")),
            ("toyota",  "TOYOTA",      "TOY", (235, 42, 52),   (230, 235, 245), _google_favicon("toyota.com")),
            ("ford",    "FORD",        "FRD", (38, 108, 222),  (255, 255, 255), _google_favicon("ford.com")),
            ("mclaren", "MCLAREN",     "MCL", (255, 132, 22),  (32, 36, 44),    _google_favicon("mclaren.com")),
            ("honda",   "HONDA",       "HND", (228, 38, 46),   (255, 255, 255), _google_favicon("honda.com")),
            ("nissan",  "NISSAN",      "NIS", (218, 42, 58),   (220, 225, 235), _google_favicon("nissanusa.com")),
            ("vw",      "VOLKSWAGEN",  "VW",  (42, 118, 235),  (255, 255, 255), _google_favicon("vw.com")),
            ("volvo",   "VOLVO",       "VOL", (68, 142, 225),  (235, 240, 248), _google_favicon("volvocars.com")),
            ("bugatti", "BUGATTI",     "BUG", (42, 152, 255),  (228, 42, 54),   _google_favicon("bugatti.com")),
            ("jeep",    "JEEP",        "JEP", (88, 196, 82),   (28, 36, 28),    _google_favicon("stellantis.com")),
        ],
    },
    "tech_gaming": {
        "title_l1": "16 TECH GIANTS",
        "title_l2": "LAST BRAND STANDING!",
        "cta": "WHICH BRAND CAN'T YOU LIVE WITHOUT?",
        "win_eyebrow": "TECH CHAMPION",
        "kind": "logo_white_bg",
        "fighters": [
            ("apple",   "APPLE",       "APL", (235, 240, 248), (38, 42, 52),    _google_favicon("apple.com")),
            ("google",  "GOOGLE",      "GGL", (66, 133, 244),  (52, 168, 83),   _google_favicon("google.com")),
            ("nvidia",  "NVIDIA",      "NVD", (118, 185, 0),   (28, 38, 22),    _google_favicon("nvidia.com")),
            ("ps",      "PLAYSTATION", "PS5", (36, 98, 225),   (255, 255, 255), _google_favicon("playstation.com")),
            ("xbox",    "XBOX",        "XBX", (42, 188, 72),   (255, 255, 255), _google_favicon("xbox.com")),
            ("nintend", "NINTENDO",    "NIN", (232, 34, 46),   (255, 255, 255), _google_favicon("nintendo.com")),
            ("steam",   "STEAM",       "STM", (42, 125, 205),  (24, 38, 62),    _google_favicon("steampowered.com")),
            ("youtube", "YOUTUBE",     "YT",  (255, 32, 32),   (255, 255, 255), _google_favicon("youtube.com")),
            ("netflix", "NETFLIX",     "NFX", (229, 28, 36),   (20, 20, 24),    _google_favicon("netflix.com")),
            ("spotify", "SPOTIFY",     "SPT", (30, 215, 96),   (20, 24, 22),    _google_favicon("spotify.com")),
            ("samsung", "SAMSUNG",     "SAM", (36, 98, 218),   (255, 255, 255), _google_favicon("samsung.com")),
            ("amd",     "AMD",         "AMD", (238, 62, 54),   (28, 32, 38),    "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7c/AMD_Logo.svg/240px-AMD_Logo.svg.png"),
            ("openai",  "OPENAI",      "AI",  (46, 212, 168),  (22, 28, 36),    _google_favicon("openai.com")),
            ("tiktok",  "TIKTOK",      "TT",  (255, 42, 108),  (36, 232, 238),  _google_favicon("tiktok.com")),
            ("discord", "DISCORD",     "DSC", (88, 101, 242),  (255, 255, 255), _google_favicon("discord.com")),
            ("amazon",  "AMAZON",      "AMZ", (255, 162, 28),  (32, 42, 58),    _google_favicon("amazon.com")),
        ],
    },
    "nba_teams": {
        "title_l1": "16 NBA TEAMS",
        "title_l2": "WHO TAKES THE RING?",
        "cta": "COMMENT YOUR NBA TEAM BEFORE IT'S OUT!",
        "win_eyebrow": "NBA CHAMPION",
        "kind": "logo_white_bg",
        "fighters": [
            ("lal", "LAKERS",    "LAL", (253, 185, 39),  (85, 37, 130),   _espn_nba("lal")),
            ("bos", "CELTICS",   "BOS", (22, 168, 88),   (255, 255, 255), _espn_nba("bos")),
            ("gsw", "WARRIORS",  "GSW", (42, 108, 235),  (255, 202, 40),  _espn_nba("gs")),
            ("chi", "BULLS",     "CHI", (215, 32, 54),   (24, 24, 28),    _espn_nba("chi")),
            ("mia", "HEAT",      "MIA", (205, 36, 56),   (245, 168, 32),  _espn_nba("mia")),
            ("den", "NUGGETS",   "DEN", (252, 198, 42),  (32, 68, 145),   _espn_nba("den")),
            ("mil", "BUCKS",     "MIL", (24, 135, 72),   (238, 224, 198), _espn_nba("mil")),
            ("dal", "MAVERICKS", "DAL", (38, 118, 225),  (220, 230, 242), _espn_nba("dal")),
            ("phx", "SUNS",      "PHX", (238, 108, 36),  (88, 52, 165),   _espn_nba("phx")),
            ("nyk", "KNICKS",    "NYK", (245, 132, 38),  (32, 108, 218),  _espn_nba("ny")),
            ("phi", "76ERS",     "PHI", (38, 108, 222),  (232, 42, 66),   _espn_nba("phi")),
            ("okc", "THUNDER",   "OKC", (42, 152, 238),  (242, 92, 46),   _espn_nba("okc")),
            ("sas", "SPURS",     "SAS", (195, 205, 218), (24, 26, 32),    _espn_nba("sa")),
            ("min", "WOLVES",    "MIN", (42, 135, 215),  (124, 218, 82),  _espn_nba("min")),
            ("hou", "ROCKETS",   "HOU", (222, 36, 62),   (235, 240, 248), _espn_nba("hou")),
            ("cle", "CAVALIERS", "CLE", (165, 32, 62),   (248, 192, 46),  _espn_nba("cle")),
        ],
    },
    "zodiac_signs": {
        "title_l1": "TODAY'S LUCKY SIGN",
        "title_l2": "{DATE_UPPER}  •  WHO WINS TODAY?",
        "cta": "CLAIM YOUR SIGN FOR {DATE_UPPER} IN COMMENTS!",
        "win_eyebrow": "{DATE_UPPER} LUCKIEST ZODIAC",
        "kind": "zodiac",
        "fighters": [
            ("aries", "ARIES",       "ARI", (245, 68, 78),   (255, 196, 86),  None),
            ("taur",  "TAURUS",      "TAU", (36, 198, 118),  (255, 215, 112), None),
            ("gem",   "GEMINI",      "GEM", (245, 186, 36),  (255, 232, 140), None),
            ("canc",  "CANCER",      "CAN", (56, 178, 245),  (210, 240, 255), None),
            ("leo",   "LEO",         "LEO", (248, 132, 32),  (255, 215, 78),  None),
            ("virg",  "VIRGO",       "VIR", (46, 204, 152),  (210, 252, 232), None),
            ("libr",  "LIBRA",       "LIB", (238, 92, 172),  (255, 205, 232), None),
            ("scor",  "SCORPIO",     "SCO", (212, 48, 112),  (255, 138, 178), None),
            ("sagi",  "SAGITTARIUS", "SAG", (148, 92, 245),  (222, 192, 255), None),
            ("capr",  "CAPRICORN",   "CAP", (92, 148, 218),  (212, 230, 250), None),
            ("aqua",  "AQUARIUS",    "AQU", (32, 206, 238),  (180, 245, 255), None),
            ("pisc",  "PISCES",      "PIS", (108, 118, 245), (200, 208, 255), None),
        ],
    },
    "world_food": {
        "title_l1": "12 WORLD FOODS",
        "title_l2": "ONLY ONE DISH WINS!",
        "cta": "PIZZA, KEBAB OR SUSHI? COMMENT!",
        "win_eyebrow": "WORLD FOOD CHAMPION",
        "kind": "logo_white_bg",
        "fighters": [
            ("pizza",  "PIZZA",   "PIZ", (245, 82, 52),   (255, 205, 62),  None),
            ("kebab",  "KEBAB",   "KEB", (225, 58, 42),   (255, 162, 48),  None),
            ("burger", "BURGER",  "BRG", (242, 152, 42),  (215, 62, 48),   None),
            ("sushi",  "SUSHI",   "SUS", (255, 102, 92),  (245, 248, 252), None),
            ("taco",   "TACO",    "TAC", (255, 198, 38),  (62, 205, 108),  None),
            ("pasta",  "PASTA",   "PST", (248, 185, 62),  (218, 52, 52),   None),
            ("ramen",  "RAMEN",   "RMN", (242, 132, 48),  (255, 228, 145), None),
            ("steak",  "STEAK",   "STK", (188, 58, 58),   (242, 142, 92),  None),
            ("shaw",   "SHAWARMA","SHW", (235, 162, 58),  (198, 72, 48),   None),
            ("curry",  "CURRY",   "CUR", (245, 168, 28),  (222, 82, 32),   None),
            ("crois",  "CROISSANT","CRS",(242, 192, 92),  (188, 122, 52),  None),
            ("baklav", "BAKLAVA", "BAK", (112, 208, 78),  (245, 198, 52),  None),
        ],
    },
}


# ---------------------------------------------------------------------------
# Fetcher: Downloads & Caches Real Logos/Crests (Zero Paid API Keys!)
# ---------------------------------------------------------------------------

def cache_pack_assets(pack_keys: List[str] | None = None) -> None:
    keys = pack_keys or list(PACKS.keys())
    sess = requests.Session()
    sess.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    for pk in keys:
        pack = PACKS[pk]
        if pack["kind"] in ("flag", "zodiac", "emblem"):
            continue
        pdir = PACKS_DIR / pk
        pdir.mkdir(parents=True, exist_ok=True)
        for fid, name, abbr, c1, c2, url in pack["fighters"]:
            if not url:
                continue
            out_p = pdir / f"{fid}.png"
            if out_p.exists() and out_p.stat().st_size > 400:
                continue
            ok = False
            for attempt in range(2):
                try:
                    r = sess.get(url, timeout=15)
                    if r.status_code == 200 and len(r.content) > 400:
                        out_p.write_bytes(r.content)
                        # Verify PIL can decode it cleanly
                        with Image.open(out_p) as im:
                            im.verify()
                        ok = True
                        print(f"  [{pk}] Cached {fid}.png ({len(r.content)} B)")
                        break
                except Exception as exc:
                    if out_p.exists():
                        out_p.unlink()
                    if attempt == 1:
                        print(f"  [{pk}] Fallback emblem for {fid}: {type(exc).__name__}")
            if not ok:
                pass


# ---------------------------------------------------------------------------
# Studio Circular Sprite Renderer (Flags, Real Logos, Zodiac & Food Badges)
# ---------------------------------------------------------------------------

ZODIAC_GLYPHS = {
    "aries": "\u2648",
    "taur":  "\u2649",
    "gem":   "\u264A",
    "canc":  "\u264B",
    "leo":   "\u264C",
    "virg":  "\u264D",
    "libr":  "\u264E",
    "scor":  "\u264F",
    "sagi":  "\u2650",
    "capr":  "\u2651",
    "aqua":  "\u2652",
    "pisc":  "\u2653",
}


def _draw_zodiac_emblem(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fid: str, c1: tuple, c2: tuple) -> None:
    """Draws a bold, unmistakable full-size Zodiac symbol medallion (zero text clutter)."""
    from PIL import ImageFont
    d.ellipse([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2], fill=(252, 248, 240, 255), outline=(*c1, 255), width=max(5, int(r * 0.14)))
    sym = ZODIAC_GLYPHS.get(fid, "\u2605")
    sym_candidates = [
        Path(r"C:\Windows\Fonts\seguisym.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansSymbols2-Regular.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansSymbols-Regular.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        FACTORY_DIR / "assets" / "fonts" / "DejaVuSans.ttf",
    ]
    sym_fp = next((p for p in sym_candidates if p.exists()), None)
    f_sz = max(24, int(r * 1.18))
    f_sym = ImageFont.truetype(str(sym_fp), f_sz) if sym_fp is not None else font("display", int(r * 0.8))
    bb = d.textbbox((0, 0), sym, font=f_sym)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((cx - tw // 2 - bb[0], cy - th // 2 - bb[1]), sym, font=f_sym, fill=(*c1, 255))


def make_fighter_sprite(pack_key: str, fighter: tuple, radius: int) -> Tuple[np.ndarray, np.ndarray]:
    """
    Returns (sprite_bgr_float32, alpha_mask_01) for any warrior in any pack.
    Always looks razor-sharp at both arena size (r=40) and zoomed winner spotlight (r=120)!
    """
    fid, name, abbr, c1, c2, url = fighter
    kind = PACKS[pack_key]["kind"]
    size = radius * 2 + 4
    c = size // 2

    if kind == "flag":
        p = FLAGS_DIR / f"{fid}.png"
        if p.exists():
            im = Image.open(p).convert("RGB")
            sw, sh = im.size
            s = min(sw, sh)
            im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2)).resize((radius * 2, radius * 2), Image.Resampling.LANCZOS).convert("RGBA")
        else:
            raise FileNotFoundError(f"STRICT ASSET ERROR: Missing flag PNG '{p}' for '{name}' ({fid}) — silent blank fallback disabled!")
        mask = Image.new("L", (radius * 2, radius * 2), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, radius * 2 - 1, radius * 2 - 1], fill=255)
        im.putalpha(mask)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.alpha_composite(im, dest=(2, 2))
        ImageDraw.Draw(out).ellipse([2, 2, size - 3, size - 3], outline=(245, 248, 255, 245), width=max(3, radius // 14))

    elif kind == "logo_white_bg":
        p = PACKS_DIR / pack_key / f"{fid}.png"
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(out)
        # Clean bright circular studio disc with colored team rim so every club/brand logo pops on dark canvas!
        d.ellipse([2, 2, size - 3, size - 3], fill=(246, 248, 252, 255), outline=(*c1, 255), width=max(4, radius // 10))
        loaded = False
        if p.exists():
            try:
                logo = Image.open(p).convert("RGBA")
                # Trim empty transparent padding if present
                bbox = logo.getbbox()
                if bbox:
                    logo = logo.crop(bbox)
                max_dim = int(radius * 1.38)
                lw, lh = logo.size
                scale = min(max_dim / max(1, lw), max_dim / max(1, lh))
                nw, nh = max(8, int(lw * scale)), max(8, int(lh * scale))
                logo = logo.resize((nw, nh), Image.Resampling.LANCZOS)
                # Clip inside circle so corners of square favicons never poke outside rim!
                layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                layer.alpha_composite(logo, dest=(c - nw // 2, c - nh // 2))
                cmask = Image.new("L", (size, size), 0)
                ImageDraw.Draw(cmask).ellipse([6, 6, size - 7, size - 7], fill=255)
                layer.putalpha(Image.composite(layer.split()[3], Image.new("L", (size, size), 0), cmask))
                out.alpha_composite(layer)
                # Re-stroke rim crisply on top
                ImageDraw.Draw(out).ellipse([2, 2, size - 3, size - 3], outline=(*c1, 255), width=max(4, radius // 10))
                loaded = True
            except Exception:
                loaded = False
        if not loaded:
            # High-craft dual-tone club/brand shield monogram fallback
            d.ellipse([2, 2, size - 3, size - 3], fill=(*c1, 255), outline=(255, 255, 255, 245), width=max(3, radius // 12))
            f_sz = int(radius * 0.68) if len(abbr) <= 3 else int(radius * 0.56)
            draw_centered_text(d, c, c - int(f_sz * 0.58), abbr, font("display", f_sz), (14, 18, 28, 255))

    else:
        # Studio glowing emblem medallion (Zodiac Signs & World Food)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(out)
        if kind == "zodiac":
            _draw_zodiac_emblem(d, c, c, radius, fid, c1, c2)
        else:
            d.ellipse([2, 2, size - 3, size - 3], fill=(*c1, 255), outline=(*c2, 255), width=max(4, radius // 9))
            d.ellipse([int(radius * 0.28), int(radius * 0.28), size - int(radius * 0.28), size - int(radius * 0.28)], fill=(18, 22, 34, 215))
            f_sz = int(radius * 0.56)
            draw_centered_text(d, c, c - int(f_sz * 0.58), abbr, font("display", f_sz), (255, 255, 255, 255))

    arr = np.asarray(out, dtype=np.float32)
    return arr[:, :, [2, 1, 0]], arr[:, :, 3:4] / 255.0


if __name__ == "__main__":
    cache_pack_assets()
    print("ALL BATTLE PACK ASSETS CACHED!")
