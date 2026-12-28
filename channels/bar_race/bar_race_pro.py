"""
PRO Turkish Bar Chart Race Engine v2 (content-factory/channels/bar_race/bar_race_pro.py)
Supports locked-in PRO Brand Themes:
  - 'vox'      (Theme B: Vox Editorial Light — Warm cream paper, Economist crimson masthead, Playfair Serif)
  - 'terminal' (Theme D: Terminal Blueprint — Deep blueprint grid, Bebas Neue, live YoY / Trophy deltas, amber leader card)
  - 'random'   (Randomly picks between Theme B and Theme D for automated daily variety!)

v2 Upgrades:
  1. Unobscured bold Year Pill in top masthead + clean subtle watermark behind bars (ZERO cream-wipe cutoffs!)
  2. True Turkish uppercase (`tr_upper` -> SÜPER LİG, İNGİLTERE, İSTANBUL) + smart Trophy Delta (`+1 KUPA` instead of `+4.3%`)
  3. Dynamic row height & crest scaling for <8 entities (6-club Süper Lig fills stage cleanly, zero 240px gap!)
  4. Rich documentary rhythmic pulse + overtake chimes + Final-Year Champion Fanfare & golden bar shimmer!
  5. 5-6x faster 60 FPS rendering via pre-baked NumPy backdrop, pre-cached Google Fonts label sprites & ROI compositing!
  6. Supports all 50 datasets: 46 World Bank + Süper Lig + Şampiyonlar Ligi + Türkiye Şehirleri + En Değerli Markalar!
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
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
if str(FACTORY_DIR / "design") not in sys.path:
    sys.path.insert(0, str(FACTORY_DIR / "design"))

from pro_ui import draw_centered_text, font, make_studio_canvas

DATASETS_DIR = FACTORY_DIR / "assets" / "datasets"
FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
PACKS_DIR = FACTORY_DIR / "assets" / "packs"
OUTPUT_DIR = FACTORY_DIR / "output" / "bar_race_pro"
WORK_DIR = FACTORY_DIR / "work" / "bar_race_pro"
STATE_FILE = WORK_DIR / "bar_race_history.json"
for _d in (OUTPUT_DIR, WORK_DIR):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

# Symmetrically Centered Optical-Balance Safe-Zone (x=104..976 -> cx=540 exact, y=220..1504, clears right icons!)
SAFE_L, SAFE_R = 104, 976
SAFE_W = SAFE_R - SAFE_L
CHART_Y0, CHART_H = 432, 816
LDR_Y1, LDR_Y2 = 1268, 1400
CTA_Y1, CTA_Y2 = 1422, 1504


def tr_upper(s: str) -> str:
    """True Turkish uppercase preserving dotted İ and dotless I (fixes SÜPER LIG -> SÜPER LİG!)."""
    return str(s).replace("i", "İ").replace("ı", "I").upper()


# Custom non-World-Bank Turkish viral datasets (excluded from COUNTRY_TR check & regional ISO filters)
CUSTOM_LOCAL_DATASETS = {
    "super_lig_champions",
    "champions_league",
    "turkey_cities",
    "top_brands",
}

# 100% Turkish Localization for All 50 Datasets (Günlük Bilgi Arenası — TR!)
DATASET_TR: Dict[str, Tuple[str, str]] = {
    "super_lig_champions": ("Süper Lig Şampiyonluk Yarışı", "Toplam Şampiyonluk Sayısı (Kupa)"),
    "champions_league": ("Şampiyonlar Ligi Kupaları", "Toplam Şampiyonlar Ligi Şampiyonluğu (Kupa)"),
    "turkey_cities": ("Türkiye'nin En Kalabalık Şehirleri", "İl Nüfusu (Milyon Kişi — TÜİK)"),
    "top_brands": ("Dünyanın En Değerli Markaları", "Küresel Marka Değeri (Milyar $)"),
    "aging_nations": ("En Hızlı Yaşlanan Ülkeler", "65+ Yaş Nüfus Oranı (%)"),
    "agriculture_output": ("Tarım Devleri", "Tarımsal Üretim Değeri (Milyar $)"),
    "air_freight": ("En Büyük Hava Kargo Ülkeleri", "Hava Yük Taşımacılığı"),
    "air_passengers": ("Dünyanın En Yoğun Gökyüzü", "Yıllık Hava Yolcusu (Milyon)"),
    "arable_land": ("En Geniş Tarım Arazileri", "Ekilebilir Arazi Alanı"),
    "armed_forces": ("En Büyük Ordular", "Aktif Askeri Personel"),
    "birth_rates": ("En Yüksek Doğum Oranları", "1.000 Kişide Doğum Sayısı"),
    "broadband_subs": ("Sabit İnternet Devleri", "Genişbant Abone Sayısı (Milyon)"),
    "capital_invest": ("En Çok Yatırım Yapan Ülkeler", "Sermaye Yatırımı (Milyar $)"),
    "cereal_production": ("Tahıl Süper Güçleri", "Yıllık Tahıl Üretimi (Milyon Ton)"),
    "co2_emissions": ("En Çok Karbon Salan Ülkeler", "Yıllık CO2 Emisyonu"),
    "consumer_markets": ("En Büyük Tüketim Pazarları", "Hanehalkı Harcaması (Milyar $)"),
    "container_ports": ("En Yoğun Liman Ülkeleri", "Konteyner Liman Trafiği"),
    "electricity_pc": ("Kişi Başı Elektrik Tüketimi", "Yıllık Kişi Başı kWh"),
    "exports": ("İhracat Devleri", "Yıllık Mal ve Hizmet İhracatı (Milyar $)"),
    "fdi_inflows": ("En Çok Yabancı Yatırım Çekenler", "Doğrudan Yabancı Yatırım (Milyar $)"),
    "forest_area": ("En Büyük Orman Ülkeleri", "Toplam Orman Alanı"),
    "gdp_nominal": ("Dünyanın En Büyük Ekonomileri", "Nominal GSYH (Trilyon $)"),
    "gdp_per_capita": ("Kişi Başı En Zengin Ülkeler", "Kişi Başı GSYH ($)"),
    "gdp_ppp": ("Alım Gücüne Göre Ekonomiler", "GSYH — Satın Alma Gücü"),
    "gdp_ppp_pc": ("Alım Gücünde En Zenginler", "Kişi Başı Satın Alma Gücü ($)"),
    "gov_spending": ("En Büyük Devlet Bütçeleri", "Kamu Harcamaları (Milyar $)"),
    "health_spending": ("Kişi Başı Sağlık Harcaması", "Yıllık Sağlık Harcaması ($)"),
    "high_tech_exports": ("Yüksek Teknoloji İhracatı", "Teknoloji İhracatı (Milyar $)"),
    "imports": ("Dünyanın En Büyük İthalatçıları", "Yıllık İthalat (Milyar $)"),
    "industry_power": ("Sanayi Süper Güçleri", "Sanayi Katma Değeri (Milyar $)"),
    "internet_pct": ("İnternet Kullanım Yarışı", "İnternet Erişim Oranı (%)"),
    "life_expectancy": ("En Uzun Yaşayan Ülkeler", "Ortalama Yaşam Süresi (Yıl)"),
    "manufacturing": ("Dünyanın En Büyük Fabrikaları", "İmalat Sanayi Üretimi (Milyar $)"),
    "methane_emissions": ("En Yüksek Metan Salımı", "Yıllık Metan Emisyonu"),
    "military_pct_gdp": ("Savunmaya En Çok Pay Ayıranlar", "Askeri Harcama / GSYH (%)"),
    "military_spend": ("En Büyük Askeri Bütçeler", "Savunma Harcamaları (Milyar $)"),
    "mobile_subs": ("Mobil Hat Patlaması", "Cep Telefonu Abonesi (Milyon)"),
    "patent_apps": ("İnovasyon Süper Güçleri", "Yıllık Patent Başvurusu"),
    "population": ("En Kalabalık Ülkeler", "Toplam Nüfus (Milyon)"),
    "rd_spending": ("Ar-Ge Yatırım Liderleri", "Ar-Ge Harcaması / GSYH (%)"),
    "remittances": ("En Çok Döviz Gönderilen Ülkeler", "Göçmen Döviz Girişi (Milyar $)"),
    "renewable_pct": ("En Yeşil Enerji Liderleri", "Yenilenebilir Enerji Payı (%)"),
    "reserves_gold": ("Altın ve Döviz Rezervleri", "Toplam Rezervler (Milyar $)"),
    "science_papers": ("Bilimsel Yayın Liderleri", "Yıllık Bilimsel Makale"),
    "services_economy": ("En Büyük Hizmet Ekonomileri", "Hizmet Sektörü (Milyar $)"),
    "stock_market": ("Dünyanın En Büyük Borsaları", "Borsa Piyasa Değeri (Trilyon $)"),
    "tourism_arrivals": ("En Çok Turist Çeken Ülkeler", "Yıllık Turist Sayısı (Milyon)"),
    "tourism_receipts": ("Turizmden En Çok Kazananlar", "Yıllık Turizm Geliri (Milyar $)"),
    "trade_openness": ("Dış Ticarette En Açık Ülkeler", "Ticaret / GSYH Oranı (%)"),
    "urban_population": ("En Büyük Şehir Nüfusları", "Kentsel Nüfus (Milyon)"),
}

COUNTRY_TR: Dict[str, Tuple[str, str]] = {
    "USA": ("ABD", "ABD"), "CHN": ("ÇİN", "Çin"), "JPN": ("JAPONYA", "Japonya"),
    "DEU": ("ALMANYA", "Almanya"), "GBR": ("İNGİLTERE", "İngiltere"), "FRA": ("FRANSA", "Fransa"),
    "ITA": ("İTALYA", "İtalya"), "IND": ("HİNDİSTAN", "Hindistan"), "BRA": ("BREZİLYA", "Brezilya"),
    "RUS": ("RUSYA", "Rusya"), "CAN": ("KANADA", "Kanada"), "KOR": ("G. KORE", "Güney Kore"),
    "ESP": ("İSPANYA", "İspanya"), "AUS": ("AVUSTRALYA", "Avustralya"), "MEX": ("MEKSİKA", "Meksika"),
    "IDN": ("ENDONEZYA", "Endonezya"), "NLD": ("HOLLANDA", "Hollanda"), "SAU": ("S. ARABİSTAN", "Suudi Arabistan"),
    "TUR": ("TÜRKİYE", "Türkiye"), "CHE": ("İSVİÇRE", "İsviçre"), "POL": ("POLONYA", "Polonya"),
    "SWE": ("İSVEÇ", "İsveç"), "BEL": ("BELÇİKA", "Belçika"), "THA": ("TAYLAND", "Tayland"),
    "AUT": ("AVUSTURYA", "Avusturya"), "NOR": ("NORVEÇ", "Norveç"), "ARE": ("BAE", "BAE"),
    "SGP": ("SİNGAPUR", "Singapur"), "IRL": ("İRLANDA", "İrlanda"), "DNK": ("DANİMARKA", "Danimarka"),
    "FIN": ("FİNLANDİYA", "Finlandiya"), "GRC": ("YUNANİSTAN", "Yunanistan"), "PRT": ("PORTEKİZ", "Portekiz"),
    "LUX": ("LÜKSEMBURG", "Lüksemburg"), "ISR": ("İSRAİL", "İsrail"), "HKG": ("HONG KONG", "Hong Kong"),
    "QAT": ("KATAR", "Katar"), "MYS": ("MALEZYA", "Malezya"), "VNM": ("VİETNAM", "Vietnam"),
    "PHL": ("FİLİPİNLER", "Filipinler"), "PAK": ("PAKİSTAN", "Pakistan"), "BGD": ("BANGLADEŞ", "Bangladeş"),
    "EGY": ("MISIR", "Mısır"), "IRN": ("İRAN", "İran"), "ZAF": ("G. AFRİKA", "Güney Afrika"),
    "ARG": ("ARJANTİN", "Arjantin"), "COL": ("KOLOMBİYA", "Kolombiya"), "CHL": ("ŞİLİ", "Şili"),
    "NGA": ("NİJERYA", "Nijerya"), "UKR": ("UKRAYNA", "Ukrayna"), "KAZ": ("KAZAKİSTAN", "Kazakistan"),
    "AZE": ("AZERBAYCAN", "Azerbaycan"), "CZE": ("ÇEKYA", "Çekya"), "ROU": ("ROMANYA", "Romanya"),
    "HUN": ("MACARİSTAN", "Macaristan"), "NZL": ("Y. ZELANDA", "Yeni Zelanda"), "PER": ("PERU", "Peru"),
    "MAR": ("FAS", "Fas"), "DZA": ("CEZAYİR", "Cezayir"), "IRQ": ("IRAK", "Irak"),
    "KWT": ("KUVEYT", "Kuveyt"), "OMN": ("UMMAN", "Umman"), "ETH": ("ETİYOPYA", "Etiyopya"),
}

VOX_PALETTE = [
    (28, 86, 178), (212, 54, 48), (218, 152, 22), (222, 108, 34),
    (104, 62, 182), (22, 148, 96), (192, 42, 62), (24, 134, 174),
    (52, 118, 168), (168, 72, 128), (112, 148, 42), (66, 78, 104),
]

TERM_PALETTE = [
    (56, 152, 255), (255, 86, 116), (255, 196, 54), (255, 142, 52),
    (168, 125, 255), (46, 229, 157), (245, 72, 92), (56, 217, 255),
    (92, 196, 255), (232, 110, 210), (142, 240, 82), (138, 162, 210),
]

# Signature iconic brand / club / city colors (RGB)
ENTITY_COLORS_RGB: Dict[str, Tuple[int, int, int]] = {
    # Süper Lig
    "GS": (218, 36, 42), "FB": (236, 186, 22), "BJK": (74, 82, 96),
    "TS": (148, 28, 66), "BUR": (28, 166, 78), "IBK": (236, 112, 28),
    # Champions League
    "RMA": (218, 164, 32), "ACM": (208, 36, 44), "BAY": (214, 32, 56),
    "LIV": (200, 28, 42), "BAR": (32, 74, 168), "AJX": (222, 48, 54),
    "INT": (24, 92, 194), "MUN": (212, 36, 36), "JUV": (72, 80, 96),
    "BEN": (216, 42, 46), "CHE": (26, 98, 198), "POR": (32, 114, 204),
    "BVB": (238, 192, 24), "MCI": (78, 174, 232), "PSG": (28, 66, 148),
    # Turkey Cities
    "IST": (214, 38, 52), "ANK": (32, 98, 194), "IZM": (24, 154, 184),
    "BRS": (26, 156, 86), "ANT": (236, 122, 26), "KON": (46, 142, 76),
    "ADA": (216, 84, 36), "URF": (194, 136, 32), "GZT": (182, 38, 62),
    "KOC": (36, 138, 108), "MRS": (42, 124, 196), "DIY": (142, 62, 178),
    # Global Brands
    "AAPL": (72, 86, 108), "MSFT": (24, 132, 214), "AMZN": (238, 138, 24),
    "GOOG": (56, 132, 238), "SAMS": (26, 84, 196), "NVDA": (96, 184, 34),
    "TOYO": (212, 42, 48), "KO": (218, 32, 42), "MERC": (92, 106, 124),
    "MCD": (234, 172, 20), "IBM": (36, 102, 186), "DIS": (46, 92, 196),
    "TSLA": (214, 34, 48), "META": (34, 118, 234),
    # Turkey highlight on global races
    "TUR": (222, 36, 46),
}

CLUB_BADGE_SPECS = {
    "club_gs":  ("GS",  (214, 24, 34),  (248, 198, 22), "halves",  (255, 255, 255)),
    "club_fb":  ("FB",  (16, 48, 132),  (248, 206, 24), "stripes", (255, 255, 255)),
    "club_bjk": ("BJK", (18, 20, 26),   (242, 245, 250), "stripes", (255, 255, 255)),
    "club_ts":  ("TS",  (138, 18, 56),  (58, 176, 242), "halves",  (255, 255, 255)),
    "club_bur": ("BUR", (18, 142, 66),  (244, 248, 245), "stripes", (255, 255, 255)),
    "club_ibk": ("İBK", (236, 108, 22), (18, 42, 98),   "halves",  (255, 255, 255)),
}


def resolve_badge_source(code: str) -> Tuple[str, Path]:
    """Resolves any entity badge code -> (mode, PNG path). Modes: 'full_circle' or 'logo_disc'."""
    lc = code.lower()
    if lc.startswith("club_"):
        return "logo_disc", PACKS_DIR / "super_lig" / f"{lc}.png"
    if lc.startswith("ucl_"):
        return "logo_disc", PACKS_DIR / "football_ucl" / f"{lc[4:]}.png"
    if lc.startswith("brand_"):
        slug = lc[6:]
        # Full-bleed colorful icon tiles look best edge-to-edge; transparent wordmarks/symbols sit on crisp white disc!
        mode = "full_circle" if slug in ("amazon", "samsung") else "logo_disc"
        return mode, PACKS_DIR / "global_brands" / f"{slug}.png"
    if lc.startswith("city_"):
        return "full_circle", PACKS_DIR / "tr_cities" / f"{lc}.png"
    return "full_circle", FLAGS_DIR / f"{lc}.png"


def _pil_to_premul_bgr(im_rgba: Image.Image) -> Tuple[np.ndarray, np.ndarray]:
    """Converts RGBA PIL image -> (premultiplied_bgr_f32, inv_alpha_f32) for blazing-fast NumPy blitting!"""
    arr = np.asarray(im_rgba, dtype=np.float32)
    a = arr[:, :, 3:4] / 255.0
    bgr_pre = arr[:, :, [2, 1, 0]] * a
    return bgr_pre, 1.0 - a


def _blit_premul(frame: np.ndarray, sprite: Tuple[np.ndarray, np.ndarray], x0: int, y0: int) -> None:
    """Blits a pre-multiplied NumPy BGR sprite cleanly with bounds clipping."""
    fg_pre, inv_a = sprite
    sh, sw = fg_pre.shape[:2]
    fh, fw = frame.shape[:2]
    dx1, dy1 = max(0, x0), max(0, y0)
    dx2, dy2 = min(fw, x0 + sw), min(fh, y0 + sh)
    if dx2 <= dx1 or dy2 <= dy1:
        return
    sx1, sy1 = dx1 - x0, dy1 - y0
    sx2, sy2 = sx1 + (dx2 - dx1), sy1 + (dy2 - dy1)
    roi = frame[dy1:dy2, dx1:dx2].astype(np.float32)
    frame[dy1:dy2, dx1:dx2] = np.clip(roi * inv_a[sy1:sy2, sx1:sx2] + fg_pre[sy1:sy2, sx1:sx2], 0, 255).astype(np.uint8)


def _blit_sparse_rgba(frame: np.ndarray, im_rgba: Image.Image, x0: int, y0: int) -> None:
    """Blits a sparse PIL RGBA text overlay blending ONLY non-transparent pixels (~20x faster than full ROI float blend!)."""
    arr = np.asarray(im_rgba)
    sh, sw = arr.shape[:2]
    fh, fw = frame.shape[:2]
    dx1, dy1 = max(0, x0), max(0, y0)
    dx2, dy2 = min(fw, x0 + sw), min(fh, y0 + sh)
    if dx2 <= dx1 or dy2 <= dy1:
        return
    sx1, sy1 = dx1 - x0, dy1 - y0
    sub = arr[sy1 : sy1 + (dy2 - dy1), sx1 : sx1 + (dx2 - dx1)]
    m = sub[:, :, 3] > 0
    if not np.any(m):
        return
    roi = frame[dy1:dy2, dx1:dx2]
    a = (sub[m, 3:4].astype(np.float32)) / 255.0
    fg = sub[m][:, [2, 1, 0]].astype(np.float32)
    roi[m] = np.clip(roi[m].astype(np.float32) * (1.0 - a) + fg * a, 0, 255).astype(np.uint8)


def preload_badge_sprites(codes: List[str], diameter: int, rim_col=(255, 255, 255, 235)) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    """Pre-renders razor-sharp circular badges as premultiplied NumPy sprites (ZERO silent fallbacks!)."""
    out = {}
    for code in sorted(set(codes)):
        mode, p = resolve_badge_source(code)
        if not p.exists():
            raise FileNotFoundError(f"STRICT ASSET ERROR: Missing badge PNG for '{code}' ({p})")
        if mode == "logo_disc":
            im = Image.new("RGBA", (diameter, diameter), (250, 251, 254, 255))
            logo = Image.open(p).convert("RGBA")
            bb = logo.getbbox()
            if bb:
                logo = logo.crop(bb)
            max_d = int(diameter * 0.76)
            lw, lh = logo.size
            sc = min(max_d / max(1, lw), max_d / max(1, lh))
            nw, nh = max(8, int(lw * sc)), max(8, int(lh * sc))
            logo = logo.resize((nw, nh), Image.Resampling.LANCZOS)
            im.alpha_composite(logo, dest=((diameter - nw) // 2, (diameter - nh) // 2))
        else:
            raw = Image.open(p).convert("RGBA")
            bg_c = Image.new("RGBA", raw.size, (250, 251, 254, 255))
            bg_c.alpha_composite(raw)
            im = bg_c.convert("RGB")
            sw, sh = im.size
            s = min(sw, sh)
            im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2))
            im = im.resize((diameter, diameter), Image.Resampling.LANCZOS).convert("RGBA")

        mask = Image.new("L", (diameter, diameter), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, diameter - 1, diameter - 1], fill=255)
        im.putalpha(mask)
        rim = Image.new("RGBA", (diameter + 6, diameter + 6), (0, 0, 0, 0))
        ImageDraw.Draw(rim).ellipse([0, 0, diameter + 5, diameter + 5], outline=rim_col, width=3)
        rim.alpha_composite(im, dest=(3, 3))
        out[code] = _pil_to_premul_bgr(rim)
    return out


def make_text_sprite(text: str, fnt, fill_rgba: Tuple[int, int, int, int]) -> Tuple[Tuple[np.ndarray, np.ndarray], int, int]:
    """Pre-renders a static Google Fonts text string once as a tight premultiplied NumPy sprite."""
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = probe.textbbox((0, 0), text, font=fnt)
    tw = max(4, bb[2] - bb[0] + 6)
    th = max(4, bb[3] - bb[1] + 8)
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((3 - bb[0], 3 - bb[1]), text, font=fnt, fill=fill_rgba)
    return _pil_to_premul_bgr(im), tw, th


def draw_rounded_bar_bgr(img: np.ndarray, x1: int, y1: int, x2: int, y2: int, r: int, bgr: Tuple[int, int, int], outline_bgr=None, outline_w: int = 0) -> None:
    """Draws a crisp rounded rectangle bar directly onto BGR NumPy array (fast OpenCV C++!)."""
    if x2 <= x1 or y2 <= y1:
        return
    r = max(0, min(r, (x2 - x1) // 2, (y2 - y1) // 2))
    if r <= 1:
        cv2.rectangle(img, (x1, y1), (x2, y2), bgr, -1)
    else:
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), bgr, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), bgr, -1)
        cv2.circle(img, (x1 + r, y1 + r), r, bgr, -1, cv2.LINE_AA)
        cv2.circle(img, (x2 - r, y1 + r), r, bgr, -1, cv2.LINE_AA)
        cv2.circle(img, (x1 + r, y2 - r), r, bgr, -1, cv2.LINE_AA)
        cv2.circle(img, (x2 - r, y2 - r), r, bgr, -1, cv2.LINE_AA)
    if outline_bgr is not None and outline_w > 0:
        if r <= 1:
            cv2.rectangle(img, (x1, y1), (x2, y2), outline_bgr, outline_w, cv2.LINE_AA)
        else:
            cv2.line(img, (x1 + r, y1), (x2 - r, y1), outline_bgr, outline_w, cv2.LINE_AA)
            cv2.line(img, (x1 + r, y2), (x2 - r, y2), outline_bgr, outline_w, cv2.LINE_AA)
            cv2.line(img, (x1, y1 + r), (x1, y2 - r), outline_bgr, outline_w, cv2.LINE_AA)
            cv2.line(img, (x2, y1 + r), (x2, y2 - r), outline_bgr, outline_w, cv2.LINE_AA)
            cv2.ellipse(img, (x1 + r, y1 + r), (r, r), 180, 0, 90, outline_bgr, outline_w, cv2.LINE_AA)
            cv2.ellipse(img, (x2 - r, y1 + r), (r, r), 270, 0, 90, outline_bgr, outline_w, cv2.LINE_AA)
            cv2.ellipse(img, (x1 + r, y2 - r), (r, r), 90, 0, 90, outline_bgr, outline_w, cv2.LINE_AA)
            cv2.ellipse(img, (x2 - r, y2 - r), (r, r), 0, 0, 90, outline_bgr, outline_w, cv2.LINE_AA)


def make_paper_canvas(base_rgb=(247, 243, 235), grain=1.8, seed=22) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.full((H, W, 3), base_rgb, dtype=np.float32)
    arr += rng.normal(0.0, grain, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def draw_soft_card_light(canvas: Image.Image, box, radius=18, fill=(255, 255, 255), border=(210, 204, 194), shadow_a=28):
    x1, y1, x2, y2 = box
    pad = 40
    sh = Image.new("RGBA", ((x2 - x1) + pad * 2, (y2 - y1) + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 12, pad + (x2 - x1), pad + (y2 - y1) + 12], radius=radius, fill=(20, 18, 15, shadow_a))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(sh, dest=(x1 - pad, y1 - pad))
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=radius, fill=(*fill, 255), outline=(*border, 255), width=2)
    canvas.alpha_composite(ov)


def fmt_val(val: float, meta: dict) -> str:
    dec = int(meta.get("decimals", 1))
    pre = meta.get("prefix", "")
    suf = meta.get("suffix", "")
    if dec == 0:
        return f"{pre}{int(round(val)):,}{suf}"
    return f"{pre}{val:,.{dec}f}{suf}"


def fmt_tick(val: float, meta: dict) -> str:
    pre = meta.get("prefix", "")
    suf = meta.get("suffix", "")
    if val <= 0.001:
        return f"{pre}0{suf}"
    if val >= 10 or int(meta.get("decimals", 1)) == 0:
        return f"{pre}{int(round(val))}{suf}"
    return f"{pre}{val:.1f}{suf}"


def fit_font(role: str, start_size: int, text: str, max_w: int, min_size: int = 24):
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    sz = start_size
    while sz > min_size:
        f = font(role, sz)
        bb = probe.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 2
    return font(role, min_size)


def _source_label(ds_key: str, meta: dict) -> str:
    if meta.get("source_label"):
        return tr_upper(meta["source_label"])
    if ds_key == "super_lig_champions":
        return "TFF RESMİ ARŞİV"
    if ds_key == "champions_league":
        return "UEFA RESMİ ARŞİV"
    if ds_key == "turkey_cities":
        return "TÜİK RESMİ VERİ"
    if ds_key == "top_brands":
        return "INTERBRAND KÜRESEL"
    return "DÜNYA BANKASI CANLI"


def build_static_backdrop_bgr(theme: str, ds_key: str, meta: dict, y_start: int, y_end: int, top_k: int, row_pitch: float, bar_h: int, seed: int) -> np.ndarray:
    """Pre-renders Universal Safe-Zone Turkish studio background ONCE as NumPy BGR (y=130..1422!)."""
    src_lbl = _source_label(ds_key, meta)

    if theme == "vox":
        c = make_paper_canvas((247, 243, 235), grain=1.8, seed=seed)
        ink = (20, 22, 28)
        muted = (108, 104, 98)
        crimson = (212, 46, 46)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle([SAFE_L, 220, SAFE_L + 84, 234], fill=(*crimson, 255))
        d.line([(SAFE_L, 244), (SAFE_R, 244)], fill=(*ink, 235), width=3)
        d.text((SAFE_L, 256), f"VERİ ARENASI  //  {src_lbl}", font=font("mono", 20), fill=(*crimson, 255))
        f_title = fit_font("serif", 58, meta["title"], SAFE_W - 18, min_size=34)
        d.text((SAFE_L, 290), meta["title"], font=f_title, fill=(*ink, 255))
        sub_txt = f"{meta['subtitle']}  •  {y_start}–{y_end}"
        f_sub = fit_font("ui_semi", 24, sub_txt, SAFE_W - 18, min_size=17)
        d.text((SAFE_L, 364), sub_txt, font=f_sub, fill=(*muted, 255))
        d.line([(SAFE_L, 402), (SAFE_R, 402)], fill=(*ink, 45), width=2)
        c.alpha_composite(ov)

        # Safe-Zone Leader Card (y=1178..1310)
        draw_soft_card_light(c, (SAFE_L, LDR_Y1, SAFE_R, LDR_Y2), radius=20, fill=(255, 255, 255), border=(210, 204, 194))
        ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov2).rectangle([SAFE_L, LDR_Y1, SAFE_L + 14, LDR_Y2], fill=(*crimson, 255))
        c.alpha_composite(ov2)
        return np.asarray(c.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()

    else:
        c = make_studio_canvas(W, H, orb1_rgb=(0, 180, 255), orb2_rgb=(255, 168, 36), dot_grid=False, seed=seed)
        cyan = (56, 217, 255)
        amber = (255, 196, 54)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for gx in range(0, W, 60):
            d.line([(gx, 0), (gx, H)], fill=(56, 217, 255, 14), width=1)
        for gy in range(0, H, 60):
            d.line([(0, gy), (W, gy)], fill=(56, 217, 255, 14), width=1)

        d.rectangle([SAFE_L, 220, SAFE_R, 270], fill=(10, 28, 52, 225), outline=(*cyan, 160), width=2)
        d.text((SAFE_L + 20, 232), f"VERİ TERMİNALİ // {src_lbl}", font=font("mono", 19), fill=(*cyan, 255))

        t_up = tr_upper(meta["title"])
        f_tt = fit_font("display", 56, t_up, SAFE_W - 12, min_size=32)
        d.text((SAFE_L, 284), t_up, font=f_tt, fill=(255, 255, 255, 255))
        sub_up = f"{tr_upper(meta['subtitle'])}  |  {y_start}–{y_end}"
        f_ts = fit_font("mono", 19, sub_up, SAFE_W - 12, min_size=14)
        d.text((SAFE_L, 362), sub_up, font=f_ts, fill=(*amber, 235))

        # Subtle guide slots behind moving Terminal lane cards (each entity glides as its own solid card!)
        lane_h = int(row_pitch - 12)
        for slot_i in range(top_k):
            sy1 = int(CHART_Y0 + slot_i * row_pitch)
            d.rounded_rectangle([SAFE_L, sy1, SAFE_R, sy1 + lane_h], radius=12, fill=(7, 17, 34, 130), outline=(56, 217, 255, 28), width=1)

        # Safe-Zone Leader Card (y=1178..1310)
        d.rounded_rectangle([SAFE_L, LDR_Y1, SAFE_R, LDR_Y2], radius=16, fill=(8, 24, 46, 228), outline=(*amber, 195), width=2)
        c.alpha_composite(ov)
        return np.asarray(c.convert("RGB"), dtype=np.uint8)[:, :, ::-1].copy()


# ---------------------------------------------------------------------------
# Rich Documentary Data-Race Audio (120 BPM Pulse + Marimba + Overtake + Champion Fanfare!)
# ---------------------------------------------------------------------------

def synth_soft_tick(freq: float = 540.0, dur: float = 0.085) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 480.0)) * np.exp(-t * 40.0)
    return (0.72 * np.sin(2 * np.pi * freq * t) + 0.28 * np.sin(2 * np.pi * freq * 2.0 * t)) * env


def synth_overtake_chime(freq: float = 659.25) -> np.ndarray:
    dur = 0.52
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 260.0)) * np.exp(-t * 7.2)
    return (
        0.52 * np.sin(2 * np.pi * freq * t)
        + 0.30 * np.sin(2 * np.pi * (freq * 1.25) * t)
        + 0.18 * np.sin(2 * np.pi * (freq * 1.5) * t)
    ) * env


def synth_champion_fanfare(dur: float = 2.6) -> np.ndarray:
    """Triumphant warm documentary brass/chime major-9th swell on final year champion reveal!"""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    # Rising C-G-E-B-D warm chord + crisp sub hit
    sub = np.sin(2 * np.pi * (92.0 * np.exp(-t * 0.9) + 48.0) * t) * np.exp(-t * 2.4) * 0.45
    notes = [(261.63, 0.00, 0.30), (329.63, 0.06, 0.26), (392.00, 0.12, 0.24), (523.25, 0.18, 0.24), (587.33, 0.24, 0.18)]
    chord = np.zeros(n, dtype=np.float64)
    for f, delay, w in notes:
        mask = t >= delay
        td = np.maximum(0.0, t - delay)
        env = (1.0 - np.exp(-td * 48.0)) * np.exp(-td * 1.65)
        sig = (0.70 * np.sin(2 * np.pi * f * td) + 0.22 * np.sin(2 * np.pi * f * 2.0 * td) + 0.08 * np.sin(2 * np.pi * f * 3.0 * td))
        chord += np.where(mask, sig * env * w, 0.0)
    return sub + chord


def synth_documentary_bed(duration: float, race_dur: float, seed: int) -> np.ndarray:
    """Airy 120 BPM documentary data-race soundtrack: crisp marimba arpeggio + light upper-mid pluck chords (ZERO sub-bass hum!)."""
    n = int((duration + 0.6) * SR)
    chords = [
        (293.66, 349.23, 440.00, 523.25),  # Dm7 (mid-high airy voicing >= 293 Hz!)
        (233.08, 293.66, 349.23, 440.00),  # Bbmaj7
        (261.63, 329.63, 392.00, 493.88),  # Cmaj7
        (220.00, 261.63, 329.63, 392.00),  # Am7
    ]
    out = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(seed + 19)
    seg_len = 4.0

    # 1) Soft plucked upper-register Rhodes chord accents on bar starts (ZERO continuous sine drone!)
    for ci in range(int(math.ceil(duration / seg_len))):
        t0 = ci * seg_len
        s0 = int(t0 * SR)
        cn = min(n - s0, int(1.8 * SR))
        if cn <= 0:
            break
        ts = np.linspace(0, cn / SR, cn, endpoint=False)
        ch = chords[(ci + seed) % len(chords)]
        seg = np.zeros(cn, dtype=np.float64)
        for ni, nf in enumerate(ch):
            d_off = ni * 0.025
            td = np.maximum(0.0, ts - d_off)
            m = ts >= d_off
            env = (1.0 - np.exp(-td * 120.0)) * np.exp(-td * 2.1)
            seg += np.where(m, (0.80 * np.sin(2 * np.pi * nf * td) + 0.20 * np.sin(2 * np.pi * nf * 2.0 * td) * np.exp(-td * 9.0)) * env * 0.055, 0.0)
        out[s0 : s0 + cn] += seg

    # 2) Crisp muted marimba 8th-note data-race arpeggio (0.25s grid = 120 BPM!)
    step = 0.25
    n_steps = int(race_dur / step)
    arp_idx = [0, 1, 2, 3, 2, 1, 3, 1]
    for si in range(n_steps):
        t0 = si * step
        ch = chords[(int(t0 // seg_len) + seed) % len(chords)]
        f_note = ch[arp_idx[si % len(arp_idx)]] * (2.0 if (si % 8 in (3, 7)) else 1.0)
        m_dur = 0.19
        mn = int(m_dur * SR)
        tm = np.linspace(0, m_dur, mn, endpoint=False)
        menv = (1.0 - np.exp(-tm * 320.0)) * np.exp(-tm * 18.0)
        vel = 0.125 if (si % 2 == 0) else 0.075
        clip = (0.78 * np.sin(2 * np.pi * f_note * tm) + 0.22 * np.sin(2 * np.pi * f_note * 2.0 * tm)) * menv * vel
        s0 = int(t0 * SR)
        s1 = min(n, s0 + mn)
        if s0 < n:
            out[s0:s1] += clip[: s1 - s0]

        # Crisp light wood-rim pulse on beats 0, 2, 4, 6 (clean mid-frequency, zero low-end rumble!)
        if si % 2 == 0:
            kn = int(0.045 * SR)
            tk = np.linspace(0, 0.045, kn, endpoint=False)
            k_sig = np.sin(2 * np.pi * (260.0 * np.exp(-tk * 55.0) + 165.0) * tk) * np.exp(-tk * 58.0) * 0.095
            ks1 = min(n, s0 + kn)
            if s0 < n:
                out[s0:ks1] += k_sig[: ks1 - s0]
        else:
            # Tiny brushed shaker click on off-beats
            hn = int(0.032 * SR)
            th = np.linspace(0, 0.032, hn, endpoint=False)
            h_sig = rng.normal(0.0, 1.0, hn) * np.exp(-th * 120.0) * 0.034
            hs1 = min(n, s0 + hn)
            if s0 < n:
                out[s0:hs1] += h_sig[: hs1 - s0]

    return out


def next_episode(dataset_key: str, theme_arg: str) -> Tuple[int, int, str, str]:
    state = {}
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            state = {}
    ep = int(state.get(dataset_key, 0)) + 1
    state[dataset_key] = ep
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    resolved = theme_arg if theme_arg in ("vox", "terminal") else random.choice(["vox", "terminal"])
    seed = ep * 733 + sum(ord(c) for c in dataset_key) * 23
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return ep, seed, ts, resolved


REGION_FILTERS = {
    "global": {"label": "", "codes": None},
    "europe": {
        "label": "Avrupa: ",
        "term_prefix": "AVRUPA // ",
        "codes": {
            "DEU", "GBR", "FRA", "ITA", "ESP", "NLD", "TUR", "CHE", "SWE", "POL",
            "BEL", "AUT", "NOR", "IRL", "DNK", "GRC", "PRT", "FIN", "LUX", "RUS",
        },
    },
    "asia": {
        "label": "Asya: ",
        "term_prefix": "ASYA // ",
        "codes": {
            "CHN", "JPN", "IND", "KOR", "IDN", "SAU", "TUR", "ARE", "SGP", "THA",
            "VNM", "MYS", "PHL", "PAK", "BGD", "HKG", "QAT", "ISR", "RUS",
        },
    },
}


# High-curiosity viral Bar Race dataset pool for automated daily selection
# (Filters out low-interest datasets like air_freight / arable_land / cereal_production from auto-rotation!)
VIRAL_DATASETS_PRIORITY = {
    "super_lig_champions",
    "turkey_cities",
    "champions_league",
    "top_brands",
    "gdp_nominal",
    "gdp_per_capita",
    "gdp_ppp",
    "population",
    "military_spend",
    "armed_forces",
    "reserves_gold",
    "tourism_arrivals",
    "tourism_receipts",
    "stock_market",
    "life_expectancy",
    "high_tech_exports",
    "exports",
    "co2_emissions",
    "birth_rates",
    "patent_apps",
}


def available_datasets() -> List[str]:
    return sorted(p.stem[3:] for p in DATASETS_DIR.glob("wb_*.json") if p.stat().st_size > 200)


def pick_balanced_combo(region_arg: str) -> Tuple[str, str]:
    all_keys = available_datasets()
    assert all_keys, f"No wb_*.json datasets found in {DATASETS_DIR}. Run fetch_worldbank.py first."
    keys = [k for k in all_keys if k in VIRAL_DATASETS_PRIORITY] or all_keys
    regions = [region_arg] if region_arg in REGION_FILTERS else ["global", "europe"]
    state = {}
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            state = {}
    combos = []
    for k in keys:
        if k in CUSTOM_LOCAL_DATASETS:
            combos.append((k, "global"))
        else:
            for r in sorted(set(regions)):
                combos.append((k, r))
    min_cnt = min(int(state.get(f"{k}_{r}", 0)) for k, r in combos)
    least_used = [c for c in combos if int(state.get(f"{c[0]}_{c[1]}", 0)) == min_cnt]
    # Favor signature Turkish/global flagship datasets when tied at minimum play count
    flagship_least = [c for c in least_used if c[0] in CUSTOM_LOCAL_DATASETS]
    if flagship_least and random.random() < 0.45:
        return random.choice(flagship_least)
    return random.choice(least_used)


def _unused_resolve_smooth_slots_placeholder():
    """Kept intentionally empty — true Flourish-style smooth vertical gliding uses direct spring row_pos with Z-ordered opaque cards!"""
    pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="random", help="Dataset key or 'random'")
    parser.add_argument("--region", choices=["global", "europe", "asia", "random"], default="random")
    parser.add_argument("--theme", choices=["vox", "terminal", "random"], default="random")
    args = parser.parse_args()

    if args.dataset in ("random", "auto"):
        ds_key, region_key = pick_balanced_combo(args.region)
    else:
        ds_key = args.dataset
        region_key = args.region if args.region in REGION_FILTERS else "global"

    ds_path = DATASETS_DIR / f"wb_{ds_key}.json"
    if not ds_path.exists():
        raise FileNotFoundError(f"Dataset not cached yet: {ds_path}. Run fetch_worldbank.py first.")

    doc = json.loads(ds_path.read_text(encoding="utf-8"))
    meta = dict(doc["meta"])
    years: List[int] = doc["years"]
    all_countries: dict = doc["countries"]
    data: dict = doc["data"]

    if ds_key in DATASET_TR:
        meta["title"], meta["subtitle"] = DATASET_TR[ds_key]
    for iso3, cinfo in all_countries.items():
        if iso3 in COUNTRY_TR and ds_key not in CUSTOM_LOCAL_DATASETS:
            cinfo["short"], cinfo["full"] = COUNTRY_TR[iso3]

    rcfg = REGION_FILTERS[region_key]
    if ds_key not in CUSTOM_LOCAL_DATASETS and rcfg["codes"] is not None and any(k in rcfg["codes"] for k in all_countries):
        countries = {k: v for k, v in all_countries.items() if k in rcfg["codes"]}
        meta["title"] = f"{rcfg['label']}{meta['title']}"
    else:
        countries = all_countries
        region_key = "global"

    ep, seed, ts, theme = next_episode(f"{ds_key}_{region_key}", args.theme)
    n_yrs = len(years)
    duration = round(max(35.0, min(42.0, 32.0 + n_yrs * 0.14)), 1)
    hold_end = 3.2
    race_dur = duration - hold_end
    n_frames = int(duration * FPS)
    top_k = min(8, len(countries))
    is_discrete = bool(meta.get("discrete_delta")) or (int(meta.get("decimals", 1)) == 0 and "kupa" in str(meta.get("suffix", "")).lower())

    # Dynamic vertical geometry (6-club Süper Lig scales up to fill chart cleanly with huge crests!)
    row_pitch = CHART_H / float(top_k)
    bar_h = min(98, int(row_pitch * 0.74))
    badge_diam = min(72, max(44, bar_h - 14))
    lane_h = int(row_pitch - 12)

    pal = VOX_PALETTE if theme == "vox" else TERM_PALETTE
    iso3_list = sorted(countries.keys())
    col_map_rgb = {
        iso3: ENTITY_COLORS_RGB.get(iso3, pal[i % len(pal)])
        for i, iso3 in enumerate(iso3_list)
    }
    col_map_bgr = {k: (v[2], v[1], v[0]) for k, v in col_map_rgb.items()}
    tur_ci = iso3_list.index("TUR") if "TUR" in iso3_list else -1

    rim_c = (255, 255, 255, 235) if theme == "terminal" else (255, 255, 255, 248)
    row_badges = preload_badge_sprites([info["iso2"] for info in countries.values()], diameter=badge_diam, rim_col=rim_c)
    ldr_badges = preload_badge_sprites([info["iso2"] for info in countries.values()], diameter=68, rim_col=(255, 206, 72, 245))
    bg_bgr = build_static_backdrop_bgr(theme, ds_key, meta, years[0], years[-1], top_k, row_pitch, bar_h, seed=seed)

    # Pre-build dense numeric matrix
    mat = np.zeros((n_yrs, len(iso3_list)), dtype=np.float64)
    for yi, y in enumerate(years):
        yd = data.get(str(y), {})
        for ci, c in enumerate(iso3_list):
            mat[yi, ci] = float(yd.get(c, 0.0))

    row_pos = {ci: float(top_k) for ci in range(len(iso3_list))}
    order0 = np.argsort(-mat[0])
    for rk, ci in enumerate(order0):
        row_pos[int(ci)] = float(rk if rk < top_k else top_k)

    smooth_scale = float(max(1e-6, np.max(mat[0]) * 1.06))
    prev_leader = int(order0[0])
    prev_yr_int = years[0]
    sound_events = []

    # Pre-cache static entity row label sprites ONCE (huge speedup — zero per-frame PIL re-rasterizing!)
    f_lbl_vox = font("ui_bold", 25 if top_k <= 6 else 23)
    f_lbl_term = font("mono", 23 if top_k <= 6 else 20)
    f_val_vox = font("mono", 27 if top_k <= 6 else 24)
    f_val_term = font("mono", 26 if top_k <= 6 else 23)
    f_dlt_term = font("mono", 18)
    f_tick = font("mono", 18)
    f_yr_vox = font("display", 32)
    f_yr_term = font("mono", 24)
    f_wm_big = font("condensed", 152)
    f_ldr_eyebrow = font("mono", 20)
    f_ldr_name = font("serif", 44) if theme == "vox" else font("display", 46)
    f_ldr_val = font("mono", 48)
    f_tr_pill = font("ui_bold", 25)

    label_sprites: Dict[int, Tuple[Tuple[np.ndarray, np.ndarray], int, int]] = {}
    for ci, iso3 in enumerate(iso3_list):
        txt_s = tr_upper(countries[iso3]["short"])[:12]
        is_tr = (iso3 == "TUR")
        if theme == "vox":
            col_l = (212, 34, 44, 255) if is_tr else (20, 22, 28, 255)
            label_sprites[ci] = make_text_sprite(txt_s, f_lbl_vox, col_l)
        else:
            col_l = (255, 215, 70, 255) if is_tr else (240, 248, 255, 255)
            label_sprites[ci] = make_text_sprite(txt_s, f_lbl_term, col_l)

    # Pre-cache subtle year watermark + top-right year pill sprites per unique integer year (<=75 years!)
    yr_pill_cache: Dict[int, Tuple[np.ndarray, np.ndarray]] = {}
    yr_wm_cache: Dict[int, Tuple[np.ndarray, np.ndarray]] = {}
    for y_val in range(years[0], years[-1] + 1):
        if theme == "vox":
            im_p = Image.new("RGBA", (158, 46), (0, 0, 0, 0))
            dp = ImageDraw.Draw(im_p)
            dp.rounded_rectangle([0, 0, 157, 45], radius=22, fill=(212, 46, 46, 255))
            draw_centered_text(dp, 79, 5, str(y_val), f_yr_vox, (255, 255, 255, 255))
            yr_pill_cache[y_val] = _pil_to_premul_bgr(im_p)

            im_w = Image.new("RGBA", (320, 170), (0, 0, 0, 0))
            ImageDraw.Draw(im_w).text((12, 0), str(y_val), font=f_wm_big, fill=(20, 22, 28, 28))
            yr_wm_cache[y_val] = _pil_to_premul_bgr(im_w)
        else:
            im_p = Image.new("RGBA", (174, 40), (0, 0, 0, 0))
            dp = ImageDraw.Draw(im_p)
            dp.rounded_rectangle([0, 0, 173, 39], radius=8, fill=(255, 196, 54, 34), outline=(255, 196, 54, 215), width=2)
            draw_centered_text(dp, 87, 7, f"YIL: {y_val}", f_yr_term, (255, 206, 72, 255))
            yr_pill_cache[y_val] = _pil_to_premul_bgr(im_p)

    # Pre-cache static CTA pill if Turkey live rank isn't active
    static_cta_text = meta.get("cta") or (
        "SENİN TAKIMIN HANGİSİ? YORUMA YAZ!" if ds_key in ("super_lig_champions", "champions_league")
        else "EN ÇOK HANGİ ÜLKE ŞAŞIRTTI? YORUMA YAZ!"
    )
    cta_cache: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}

    def get_cta_sprite(txt: str) -> Tuple[np.ndarray, np.ndarray]:
        txt = tr_upper(txt)
        if txt not in cta_cache:
            im_c = Image.new("RGBA", (SAFE_W, CTA_Y2 - CTA_Y1), (0, 0, 0, 0))
            dc = ImageDraw.Draw(im_c)
            if theme == "vox":
                dc.rounded_rectangle([0, 0, SAFE_W - 1, CTA_Y2 - CTA_Y1 - 1], radius=41, fill=(212, 36, 46, 248))
            else:
                dc.rounded_rectangle([0, 0, SAFE_W - 1, CTA_Y2 - CTA_Y1 - 1], radius=41, fill=(212, 36, 46, 240), outline=(255, 215, 70, 225), width=2)
            f_c = fit_font("ui_bold", 25, txt, SAFE_W - 44, min_size=18)
            draw_centered_text(dc, SAFE_W // 2, (CTA_Y2 - CTA_Y1 - f_c.size) // 2 - 2, txt, f_c, (255, 255, 255, 255))
            cta_cache[txt] = _pil_to_premul_bgr(im_c)
        return cta_cache[txt]

    # Pre-generate deterministic subtle gold winner sparks for final hold
    rng_sp = np.random.default_rng(seed + 77)
    sparks = [
        (rng_sp.uniform(SAFE_L + 24, SAFE_R - 24), rng_sp.uniform(LDR_Y1 + 12, LDR_Y2 - 12), rng_sp.uniform(0.0, 6.28), rng_sp.uniform(2.5, 5.5))
        for _ in range(18)
    ]

    from vps_codec import get_vcodec_args
    raw_mp4 = WORK_DIR / f"race_{ds_key}_{theme}_ep{ep}_raw.mp4"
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

    # Lightweight LRU-style caches for per-row numeric value & delta text sprites (blazing fast + exact Z-order!)
    dyn_txt_cache: Dict[Tuple[str, str, Tuple[int, int, int, int]], Tuple[Tuple[np.ndarray, np.ndarray], int, int]] = {}

    def get_dyn_sprite(text: str, fnt, fkey: str, col_rgba: Tuple[int, int, int, int]):
        k = (fkey, text, col_rgba)
        spr = dyn_txt_cache.get(k)
        if spr is None:
            if len(dyn_txt_cache) > 4000:
                dyn_txt_cache.clear()
            spr = make_text_sprite(text, fnt, col_rgba)
            dyn_txt_cache[k] = spr
        return spr

    # Compact header-tick & leader-card ROI only (row values blit per-row in exact Z-order!)
    LDR_BOX_X0, LDR_BOX_Y0 = SAFE_L + 104, LDR_Y1
    LDR_BOX_W, LDR_BOX_H = (SAFE_R - LDR_BOX_X0) + 4, (LDR_Y2 - LDR_Y1) + 4
    TICK_X0, TICK_Y0 = SAFE_L, 404
    TICK_W, TICK_H = SAFE_W + 40, 28

    left_x = 290 if theme == "vox" else 284
    max_w = 468 if theme == "vox" else 454

    # Track smooth vertical velocity for subtle silky spring glide (Flourish / DataIsBeautiful feel!)
    row_vel = {ci: 0.0 for ci in range(len(iso3_list))}

    print(f"[Bar Race PRO v2 TR | {ds_key} | {theme.upper()}] Rendering 60 FPS Ep #{ep} ({years[0]}-{years[-1]}, {duration:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i / float(FPS)
            in_hold = t_sec >= race_dur
            hold_t = max(0.0, t_sec - race_dur)
            u = min(1.0, t_sec / race_dur)
            u_eased = u if u >= 1.0 else (0.15 * u + 0.85 * (u * u * (3.0 - 2.0 * u)))
            yf = u_eased * (n_yrs - 1)
            yi0 = min(n_yrs - 2, int(yf))
            frac = yf - yi0
            vals = mat[yi0] * (1.0 - frac) + mat[yi0 + 1] * frac

            prev_vals = mat[max(0, yi0 - 1)] * (1.0 - frac) + mat[yi0] * frac
            cur_yr = int(round(years[0] + u_eased * (years[-1] - years[0])))

            if cur_yr != prev_yr_int:
                prev_yr_int = cur_yr
                pitch = 400.0 + 280.0 * u_eased
                sound_events.append((t_sec, "tick", pitch))

            order = np.argsort(-vals)
            leader_ci = int(order[0])
            if leader_ci != prev_leader and t_sec > 0.5:
                prev_leader = leader_ci
                sound_events.append((t_sec, "overtake", 659.25))

            # Critically-damped spring vertical interpolation -> silky, unmistakable ~0.45s rank glides!
            # (Zero min_gap teleportation — crossing bars glide smoothly past one another in exact Z-order!)
            dt_f = 1.0 / float(FPS)
            omega = 10.5  # Natural spring frequency (~0.45s smooth settle with zero overshoot)
            for rk, ci in enumerate(order):
                ci_i = int(ci)
                target_r = float(rk) if rk < top_k else float(top_k + 0.18)
                err_r = target_r - row_pos[ci_i]
                acc_r = (omega * omega) * err_r - (2.0 * omega) * row_vel[ci_i]
                row_vel[ci_i] += acc_r * dt_f
                row_pos[ci_i] += row_vel[ci_i] * dt_f
                if rk >= top_k and row_pos[ci_i] > top_k + 0.22:
                    row_pos[ci_i] = float(top_k + 0.22)
                    row_vel[ci_i] = 0.0

            # Include both current top_k AND any exiting bar still visibly gliding out below slot top_k-1
            vis_order = [int(ci) for ci in order[:top_k]]
            exiting = [int(ci) for ci in order[top_k:] if row_pos[int(ci)] < float(top_k - 0.05)]
            draw_order = exiting + list(reversed(vis_order))  # Falling/lower ranks drawn first; rising/higher ranks glide cleanly ON TOP!

            target_scale = max(1e-6, float(vals[leader_ci]) * 1.05)
            smooth_scale += (target_scale - smooth_scale) * 0.14

            frame = bg_bgr.copy()

            # 1) Unobscured Top-Right Live Year Pill + Subtle Watermark + Vox Gridlines
            if theme == "vox":
                _blit_premul(frame, yr_pill_cache[cur_yr], SAFE_R - 158, 248)
                _blit_premul(frame, yr_wm_cache[cur_yr], SAFE_R - 308, CHART_Y0 + CHART_H - 168)
                tick_ov = Image.new("RGBA", (TICK_W, TICK_H), (0, 0, 0, 0))
                tkd = ImageDraw.Draw(tick_ov)
                for frac_g in (0.0, 0.5, 1.0):
                    gx = int(left_x + max_w * frac_g)
                    cv2.line(frame, (gx, CHART_Y0), (gx, CHART_Y0 + CHART_H - 6), (222, 218, 210), 2)
                    draw_centered_text(tkd, gx - TICK_X0, 2, fmt_tick(smooth_scale * frac_g, meta), f_tick, (108, 104, 98, 255))
                _blit_sparse_rgba(frame, tick_ov, TICK_X0, TICK_Y0)
            else:
                _blit_premul(frame, yr_pill_cache[cur_yr], SAFE_R - 184, 225)

            tot_top8 = float(np.sum(vals[order[:top_k]])) + 1e-6

            # 2) Z-Ordered Smoothly Gliding Rows (each row glides as a clean self-contained card!)
            chart_clip_bottom = LDR_Y1 - 6
            for ci in draw_order:
                slot = row_pos[ci]
                if slot > float(top_k + 0.05):
                    continue
                val = float(vals[ci])
                pval = float(prev_vals[ci])
                iso3 = iso3_list[ci]
                cinfo = countries[iso3]
                bgr_c = col_map_bgr[iso3]
                is_tr = (iso3 == "TUR")
                is_leader_bar = (ci == leader_ci)
                bspr = row_badges[cinfo["iso2"]]
                bh_s, bw_s = bspr[0].shape[:2]
                bw = max(bw_s + 16, int(max_w * min(1.0, val / smooth_scale)))
                val_str = fmt_val(val, meta)

                if theme == "vox":
                    y1 = int(round(CHART_Y0 + 6 + slot * row_pitch))
                    y2 = y1 + bar_h
                    if y2 > chart_clip_bottom:
                        continue
                    yc = (y1 + y2) // 2

                    val_col = (212, 34, 44, 255) if is_tr else (20, 22, 28, 255)
                    vspr, vw, vh = get_dyn_sprite(val_str, f_val_vox, "vox_v", val_col)
                    lspr, lw, lh = label_sprites[ci]

                    # Crisp cream backing card anchored at SAFE_L so overtaking rows cleanly mask labels sliding behind!
                    card_x1 = SAFE_L
                    card_x2 = min(SAFE_R, left_x + bw + 24 + vw)
                    draw_rounded_bar_bgr(frame, card_x1, y1 - 4, card_x2, y2 + 4, 14, (235, 243, 247), (218, 224, 230), 1)

                    outline_c = (48, 198, 255) if (is_leader_bar and in_hold) else ((52, 206, 255) if is_tr else None)
                    outline_w = 4 if (is_leader_bar and in_hold) else (3 if is_tr else 0)
                    draw_rounded_bar_bgr(frame, left_x, y1, left_x + bw, y2, 12, bgr_c, outline_c, outline_w)

                    if is_leader_bar and in_hold:
                        sweep_x = int(left_x + ((hold_t * 1.15) % 1.35) * bw)
                        sx1, sx2 = max(left_x + 4, sweep_x - 36), min(left_x + bw - 4, sweep_x + 36)
                        if sx2 > sx1:
                            roi_s = frame[y1 + 2 : y2 - 2, sx1:sx2].astype(np.float32)
                            frame[y1 + 2 : y2 - 2, sx1:sx2] = np.clip(roi_s * 0.72 + np.array([150.0, 230.0, 255.0]) * 0.28, 0, 255).astype(np.uint8)

                    _blit_premul(frame, lspr, left_x - 16 - lw, yc - lh // 2)
                    _blit_premul(frame, bspr, left_x + bw - bw_s - 6, yc - bh_s // 2)
                    _blit_premul(frame, vspr, left_x + bw + 14, yc - vh // 2)

                else:
                    y1 = int(round(CHART_Y0 + slot * row_pitch))
                    y2 = y1 + lane_h
                    if y2 > chart_clip_bottom:
                        continue
                    yc = (y1 + y2) // 2
                    by1 = yc - bar_h // 2
                    by2 = by1 + bar_h

                    # Opaque sliding Terminal card per moving row -> crossing bars glide smoothly IN FRONT OF each other!
                    lane_border = (72, 212, 255) if (is_leader_bar and in_hold) else ((118, 92, 255) if is_tr else (110, 88, 36))
                    lane_bw = 3 if (is_leader_bar and in_hold) else (2 if is_tr else 1)
                    draw_rounded_bar_bgr(frame, SAFE_L, y1, SAFE_R, y2, 12, (42, 22, 9), lane_border, lane_bw)

                    out_b = (86, 224, 255) if (is_leader_bar and in_hold) else ((240, 248, 255) if is_tr else (180, 200, 225))
                    draw_rounded_bar_bgr(frame, left_x, by1, left_x + bw, by2, 8, bgr_c, out_b, 2)

                    if is_leader_bar and in_hold:
                        sweep_x = int(left_x + ((hold_t * 1.15) % 1.35) * bw)
                        sx1, sx2 = max(left_x + 4, sweep_x - 36), min(left_x + bw - 4, sweep_x + 36)
                        if sx2 > sx1:
                            roi_s = frame[by1 + 2 : by2 - 2, sx1:sx2].astype(np.float32)
                            frame[by1 + 2 : by2 - 2, sx1:sx2] = np.clip(roi_s * 0.70 + np.array([150.0, 232.0, 255.0]) * 0.30, 0, 255).astype(np.uint8)

                    lspr, lw, lh = label_sprites[ci]
                    _blit_premul(frame, lspr, SAFE_L + 14, yc - lh // 2)
                    _blit_premul(frame, bspr, left_x + bw - bw_s - 6, yc - bh_s // 2)

                    if is_discrete:
                        gain_i = int(round(val)) - int(round(pval))
                        if gain_i > 0:
                            dlt_s = f"+{gain_i} KUPA"
                            dlt_c = (46, 229, 157, 255)
                        else:
                            share = 100.0 * val / tot_top8
                            dlt_s = f"PAY %{share:.0f}" if val > 0 else "—"
                            dlt_c = (128, 178, 214, 220)
                    else:
                        pct_yoy = ((val - pval) / max(1e-6, pval)) * 100.0 if pval > 1e-6 else 0.0
                        pct_yoy = max(-45.0, min(95.0, pct_yoy))
                        dlt_s = f"{pct_yoy:+.1f}%"
                        dlt_c = (46, 229, 157, 255) if pct_yoy >= 0 else (255, 92, 118, 255)

                    vspr, vw, vh = get_dyn_sprite(val_str, f_val_term, "term_v", (255, 255, 255, 255))
                    dspr, dw, dh = get_dyn_sprite(dlt_s, f_dlt_term, "term_d", dlt_c)
                    _blit_premul(frame, vspr, left_x + bw + 14, yc - vh - 1)
                    _blit_premul(frame, dspr, left_x + bw + 14, yc + 3)

            # 3) Safe-Zone Leader Card (y=1178..1310) + Live #1 Badge + Champion Hold Celebration!
            l_info = countries[iso3_list[leader_ci]]
            l_val_s = fmt_val(float(vals[leader_ci]), meta)
            dom_pct = 100.0 * float(vals[leader_ci]) / tot_top8

            if in_hold:
                pulse_g = 0.65 + 0.35 * math.sin(hold_t * 7.0)
                g_bgr = (int(52 * pulse_g + 24), int(196 * pulse_g + 30), 255)
                cv2.rectangle(frame, (SAFE_L, LDR_Y1), (SAFE_R, LDR_Y2), g_bgr, 4, cv2.LINE_AA)
                for sx_p, sy_p, ph_p, rad_p in sparks:
                    twk = max(0.0, math.sin(hold_t * 6.0 + ph_p))
                    if twk > 0.3:
                        rr = max(1, int(rad_p * twk))
                        cv2.circle(frame, (int(sx_p), int(sy_p)), rr, (80, 224, 255), -1, cv2.LINE_AA)

            lbspr = ldr_badges[l_info["iso2"]]
            lbh, lbw = lbspr[0].shape[:2]
            _blit_premul(frame, lbspr, SAFE_L + 30, (LDR_Y1 + LDR_Y2) // 2 - lbh // 2)

            ldr_ov = Image.new("RGBA", (LDR_BOX_W, LDR_BOX_H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(ldr_ov)
            ldr_x_txt = 10
            if theme == "vox":
                eyebrow = f"#1 FİNAL ŞAMPİYONU ({years[-1]})" if in_hold else "ZİRVE LİDERİ"
                ey_col = (204, 134, 18, 255) if in_hold else (212, 46, 46, 255)
                ld.text((ldr_x_txt, 18), eyebrow, font=f_ldr_eyebrow, fill=ey_col)
                ld.text((ldr_x_txt, 52), l_info["full"][:16], font=f_ldr_name, fill=(20, 22, 28, 255))
                vbb = ld.textbbox((0, 0), l_val_s, font=f_ldr_val)
                ld.text((LDR_BOX_W - 32 - (vbb[2] - vbb[0]), 48), l_val_s, font=f_ldr_val, fill=(20, 22, 28, 255))
            else:
                share_lbl = "ŞAMPİYONLUK PAYI" if is_discrete else "İLK-8 PAYI"
                eyebrow = f"#1 FİNAL ŞAMPİYONU ({years[-1]})  //  {share_lbl} %{dom_pct:.1f}" if in_hold else f"ZİRVE LİDERİ  //  {share_lbl} %{dom_pct:.1f}"
                ld.text((ldr_x_txt, 18), eyebrow, font=f_ldr_eyebrow, fill=(255, 206, 72, 255))
                ld.text((ldr_x_txt, 54), tr_upper(l_info["full"])[:16], font=f_ldr_name, fill=(255, 255, 255, 255))
                vbb = ld.textbbox((0, 0), l_val_s, font=f_ldr_val)
                v_col = (255, 212, 74, 255) if in_hold else (56, 217, 255, 255)
                ld.text((LDR_BOX_W - 32 - (vbb[2] - vbb[0]), 50), l_val_s, font=f_ldr_val, fill=v_col)

            _blit_sparse_rgba(frame, ldr_ov, LDR_BOX_X0, LDR_BOX_Y0)

            # 4) Live Turkey Rank Badge / Viral CTA Pill (cached sprite — near-zero cost!)
            tur_rank = (int(np.where(order == tur_ci)[0][0]) + 1) if tur_ci >= 0 else 0
            tur_val = float(vals[tur_ci]) if tur_ci >= 0 else 0.0
            if tur_ci >= 0 and tur_val > 0:
                cta_txt = f"TÜRKİYE: #{tur_rank}. SIRA  •  {fmt_val(tur_val, meta)}"
            else:
                cta_txt = static_cta_text
            _blit_premul(frame, get_cta_sprite(cta_txt), SAFE_L, CTA_Y1)

            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Audio mix: rich 120 BPM documentary pulse + year ticks + overtake chimes + Final Champion Fanfare!
    audio = synth_documentary_bed(duration, race_dur, seed=seed)
    for ev_t, kind, freq in sound_events:
        clip = synth_overtake_chime(freq) if kind == "overtake" else synth_soft_tick(freq)
        gain = 0.62 if kind == "overtake" else 0.24
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    # Mix triumphant Final Champion Fanfare right when final year locks in!
    fanfare = synth_champion_fanfare(2.8)
    fs0 = int(race_dur * SR)
    fs1 = min(len(audio), fs0 + len(fanfare))
    if fs0 < len(audio):
        audio[fs0:fs1] += fanfare[: fs1 - fs0] * 0.72

    peak = float(np.max(np.abs(audio))) + 1e-9
    norm = np.clip((audio / peak) * 0.88 * 32767.0, -32768, 32767).astype(np.int16)
    wav_path = WORK_DIR / f"race_{ds_key}_{theme}_ep{ep}.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(norm.tobytes())

    out_mp4 = OUTPUT_DIR / f"bar_race_{ds_key}_{region_key}_{theme}_ep{ep:02d}_{ts}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-loglevel", "error",
            "-i", str(raw_mp4), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{duration:.2f}",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )

    # Dynamic viral Turkish title + caption per dataset
    if ds_key == "super_lig_champions":
        dyn_title = f"Süper Lig Şampiyonluk Yarışı ({years[0]}–{years[-1]}) — Zirvede Kim Var? #shorts"[:96]
        dyn_caption = (
            f"1959'dan günümüze Süper Lig şampiyonluk yarışı! "
            f"Senin takımın hangisi? Arkadaşına gönder ve yoruma yaz!\n\n"
            f"#shorts #süperlig #galatasaray #fenerbahçe #beşiktaş"
        )
    elif ds_key == "champions_league":
        dyn_title = f"Şampiyonlar Ligi Kupaları ({years[0]}–{years[-1]}) — Avrupa'nın Kralı! #shorts"[:96]
        dyn_caption = (
            f"1956'dan 2025'e UEFA Şampiyonlar Ligi şampiyonluk yarışı! "
            f"Sence Avrupa'nın en büyük kulübü hangisi? Yorumlara yaz!\n\n"
            f"#shorts #şampiyonlarligi #futbol #realmadrid #veriyarışı"
        )
    elif ds_key == "turkey_cities":
        dyn_title = f"Türkiye'nin En Kalabalık Şehirleri ({years[0]}–{years[-1]}) — Plakan Kaçıncı? #shorts"[:96]
        dyn_caption = (
            f"Resmi TÜİK verileriyle 1965'ten 2025'e Türkiye'nin en kalabalık illeri! "
            f"Senin şehrin kaçıncı sırada? Plakanı yorumlara yaz!\n\n"
            f"#shorts #türkiye #istanbul #ankara #izmir #istatistik"
        )
    elif ds_key == "top_brands":
        dyn_title = f"Dünyanın En Değerli Markaları ({years[0]}–{years[-1]}) — Devler Yarışı! #shorts"[:96]
        dyn_caption = (
            f"2000'den 2025'e dünyanın en değerli markalarının zirve yarışı! "
            f"En çok hangi markanın yükselişi seni şaşırttı? Yorumlara yaz!\n\n"
            f"#shorts #markalar #apple #nvidia #ekonomi #veriyarışı"
        )
    else:
        dyn_title = f"{meta['title']} ({years[0]}–{years[-1]}) — Türkiye Kaçıncı Sırada? #shorts"[:96]
        dyn_caption = (
            f"Resmi Dünya Bankası verileriyle {meta['title']} ({years[0]}–{years[-1]})! "
            f"Türkiye'nin sırası seni şaşırttı mı? Arkadaşına gönder ve yoruma yaz!\n\n"
            f"#shorts #veriyarışı #istatistik #türkiye #ekonomi"
        )

    out_mp4.with_suffix(".meta.json").write_text(
        json.dumps({"title": dyn_title, "caption": dyn_caption, "dataset": ds_key, "region": region_key, "theme": theme}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[Bar Race PRO v2 TR | {ds_key} | {theme.upper()}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
