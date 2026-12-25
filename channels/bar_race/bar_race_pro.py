"""
PRO Bar Chart Race Engine (content-factory/channels/bar_race/bar_race_pro.py)
Supports locked-in PRO Brand Themes:
  - 'vox'      (Theme B: Vox Editorial Light — Warm cream paper, Economist crimson masthead, Playfair Serif)
  - 'terminal' (Theme D: Terminal Blueprint — Deep blueprint grid, Bebas Neue, live YoY % deltas, amber leader card)
  - 'random'   (Randomly picks between Theme B and Theme D for automated daily variety!)
Global English | 60 FPS | Live World Bank Open Data API | Circular FlagCDN Sprites | Zero cv2.putText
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
from typing import Dict, List, Tuple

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
OUTPUT_DIR = FACTORY_DIR / "output" / "bar_race_pro"
WORK_DIR = FACTORY_DIR / "work" / "bar_race_pro"
STATE_FILE = WORK_DIR / "bar_race_history.json"
for _d in (OUTPUT_DIR, WORK_DIR):
    _d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 60
SR = 44100

# 100% Turkish Localization for All 46 World Bank Datasets & Country Names (Günlük Bilgi Arenası — TR!)
DATASET_TR: Dict[str, Tuple[str, str]] = {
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

# Curated high-contrast country colors (distinct per nation, matched to Vox Light & Terminal Blueprint)
VOX_PALETTE = [
    (28, 86, 178),   # Cobalt
    (212, 54, 48),   # Crimson
    (218, 152, 22),  # Ochre Gold
    (222, 108, 34),  # Burnt Orange
    (104, 62, 182),  # Royal Purple
    (22, 148, 96),   # Emerald
    (192, 42, 62),   # Ruby
    (24, 134, 174),  # Teal
    (52, 118, 168),  # Steel Blue
    (168, 72, 128),  # Plum
    (112, 148, 42),  # Olive
    (66, 78, 104),   # Slate
]

TERM_PALETTE = [
    (56, 152, 255),  # Electric Blue
    (255, 86, 116),  # Coral Rose
    (255, 196, 54),  # Amber Gold
    (255, 142, 52),  # Neon Orange
    (168, 125, 255), # Violet
    (46, 229, 157),  # Emerald Mint
    (245, 72, 92),   # Red Laser
    (56, 217, 255),  # Cyan
    (92, 196, 255),  # Sky
    (232, 110, 210), # Orchid
    (142, 240, 82),  # Lime
    (138, 162, 210), # Ice Slate
]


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


CLUB_BADGE_SPECS = {
    "club_gs":  ("GS",  (214, 24, 34),  (248, 198, 22), "halves",  (255, 255, 255)),
    "club_fb":  ("FB",  (16, 48, 132),  (248, 206, 24), "stripes", (255, 255, 255)),
    "club_bjk": ("BJK", (18, 20, 26),   (242, 245, 250), "stripes", (255, 255, 255)),
    "club_ts":  ("TS",  (138, 18, 56),  (58, 176, 242), "halves",  (255, 255, 255)),
    "club_bur": ("BUR", (18, 142, 66),  (244, 248, 245), "stripes", (255, 255, 255)),
    "club_ibk": ("İBK", (236, 108, 22), (18, 42, 98),   "halves",  (255, 255, 255)),
}


def _make_club_crest_badge(code: str, diameter: int) -> Image.Image:
    """Renders a razor-sharp circular Turkish club crest (uses real bundled 500px official PNG crest when available!)."""
    crest_png = FACTORY_DIR / "assets" / "packs" / "super_lig" / f"{code}.png"
    if crest_png.exists():
        im = Image.new("RGBA", (diameter, diameter), (248, 250, 254, 255))
        logo = Image.open(crest_png).convert("RGBA")
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        max_d = int(diameter * 0.78)
        lw, lh = logo.size
        sc = min(max_d / max(1, lw), max_d / max(1, lh))
        nw, nh = max(8, int(lw * sc)), max(8, int(lh * sc))
        logo = logo.resize((nw, nh), Image.Resampling.LANCZOS)
        im.alpha_composite(logo, dest=((diameter - nw) // 2, (diameter - nh) // 2))
        return im

    abbr, c1, c2, pat, txt_c = CLUB_BADGE_SPECS[code]
    ss = 4
    s = diameter * ss
    im = Image.new("RGBA", (s, s), (*c1, 255))
    d = ImageDraw.Draw(im)
    if pat == "halves":
        d.rectangle([s // 2, 0, s, s], fill=(*c2, 255))
    else:
        n_st = 5
        sw_st = s / float(n_st)
        for k in range(n_st):
            d.rectangle([int(k * sw_st), 0, int((k + 1) * sw_st) + 1, s], fill=(*(c1 if k % 2 == 0 else c2), 255))
    pad_y = int(s * 0.28)
    d.rounded_rectangle([int(s * 0.10), pad_y, int(s * 0.90), s - pad_y], radius=int(s * 0.16), fill=(12, 16, 24, 208))
    f_sz = int(s * (0.34 if len(abbr) <= 2 else 0.27))
    f_m = font("display", f_sz)
    bb = d.textbbox((0, 0), abbr, font=f_m)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((s - tw) // 2 - bb[0], (s - th) // 2 - bb[1]), abbr, font=f_m, fill=(*txt_c, 255))
    im = im.resize((diameter, diameter), Image.Resampling.LANCZOS)
    return im


def preload_flag_badges(iso2_codes: List[str], diameter: int) -> Dict[str, Image.Image]:
    """Pre-renders razor-sharp circular RGBA country flag OR club crest badges with crisp white rim."""
    badges = {}
    for code in sorted(set(iso2_codes)):
        if code in CLUB_BADGE_SPECS:
            im = _make_club_crest_badge(code, diameter)
        else:
            p = FLAGS_DIR / f"{code}.png"
            if p.exists():
                im = Image.open(p).convert("RGB")
                sw, sh = im.size
                s = min(sw, sh)
                im = im.crop(((sw - s) // 2, (sh - s) // 2, (sw + s) // 2, (sh + s) // 2))
                im = im.resize((diameter, diameter), Image.Resampling.LANCZOS).convert("RGBA")
            else:
                raise FileNotFoundError(f"STRICT ASSET ERROR: Missing flag/crest PNG for '{code}' ({p}) — silent blue-circle fallback disabled!")
        mask = Image.new("L", (diameter, diameter), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, diameter - 1, diameter - 1], fill=255)
        im.putalpha(mask)
        rim = Image.new("RGBA", (diameter + 6, diameter + 6), (0, 0, 0, 0))
        ImageDraw.Draw(rim).ellipse([0, 0, diameter + 5, diameter + 5], outline=(255, 255, 255, 220), width=3)
        rim.alpha_composite(im, dest=(3, 3))
        badges[code] = rim
    return badges


def fmt_val(val: float, meta: dict) -> str:
    dec = int(meta.get("decimals", 1))
    pre = meta.get("prefix", "")
    suf = meta.get("suffix", "")
    if dec == 0:
        return f"{pre}{val:,.0f}{suf}"
    return f"{pre}{val:,.{dec}f}{suf}"


def fmt_tick(val: float, meta: dict) -> str:
    pre = meta.get("prefix", "")
    suf = meta.get("suffix", "")
    if val == 0:
        return f"{pre}0{suf}"
    if val >= 10:
        return f"{pre}{int(round(val))}{suf}"
    return f"{pre}{val:.1f}{suf}"


def fit_font(role: str, start_size: int, text: str, max_w: int, min_size: int = 34):
    """Shrinks font size cleanly until text fits comfortably inside max_w (zero edge clipping!)."""
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    sz = start_size
    while sz > min_size:
        f = font(role, sz)
        bb = probe.textbbox((0, 0), text, font=f)
        if (bb[2] - bb[0]) <= max_w:
            return f
        sz -= 2
    return font(role, min_size)


def build_static_backdrop(theme: str, meta: dict, y_start: int, y_end: int, seed: int) -> Image.Image:
    """Pre-renders Universal Safe-Zone Turkish studio background (y=135..1355, clear of Shorts/Reels UI!)."""
    if theme == "vox":
        c = make_paper_canvas((247, 243, 235), grain=1.8, seed=seed)
        ink = (20, 22, 28)
        muted = (108, 104, 98)
        crimson = (212, 46, 46)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rectangle([64, 134, 146, 148], fill=(*crimson, 255))
        d.line([(64, 158), (W - 64, 158)], fill=(*ink, 235), width=3)
        vox_hdr = "VERİ ARENASI  //  TFF RESMİ ARŞİV" if "SÜPER" in meta["title"].upper() else "VERİ ARENASI  //  DÜNYA BANKASI CANLI"
        d.text((64, 168), vox_hdr, font=font("mono", 20), fill=(*crimson, 255))
        f_title = fit_font("serif", 64, meta["title"], W - 128, min_size=38)
        d.text((64, 200), meta["title"], font=f_title, fill=(*ink, 255))
        sub_txt = f"{meta['subtitle']}  •  {y_start}–{y_end}"
        f_sub = fit_font("ui_semi", 25, sub_txt, W - 128, min_size=18)
        d.text((64, 276), sub_txt, font=f_sub, fill=(*muted, 255))
        d.line([(64, 314), (W - 64, 314)], fill=(*ink, 45), width=2)
        c.alpha_composite(ov)

        # Safe-Zone Leader Card (y=1122..1246, cleanly above Shorts/Reels UI!)
        draw_soft_card_light(c, (64, 1122, W - 140, 1246), radius=18, fill=(255, 255, 255), border=(210, 204, 194))
        ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(ov2)
        d2.rectangle([64, 1122, 78, 1246], fill=(*crimson, 255))
        d2.text((100, 1138), "ZİRVE LİDERİ", font=font("mono", 20), fill=(*crimson, 255))
        c.alpha_composite(ov2)
        return c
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

        d.rectangle([54, 132, W - 140, 182], fill=(10, 28, 52, 225), outline=(*cyan, 160), width=2)
        src_hdr = "VERİ TERMİNALİ // TFF RESMİ ARŞİV" if "SÜPER" in meta["title"].upper() else "VERİ TERMİNALİ // DÜNYA BANKASI"
        d.text((76, 144), src_hdr, font=font("mono", 19), fill=(*cyan, 255))

        f_tt = fit_font("display", 56, meta["title"].upper(), W - 196, min_size=34)
        d.text((54, 196), meta["title"].upper(), font=f_tt, fill=(255, 255, 255, 255))
        sub_txt = f"{meta['subtitle'].upper()}  |  {y_start}–{y_end}"
        f_ts = fit_font("mono", 19, sub_txt, W - 196, min_size=14)
        d.text((54, 272), sub_txt, font=f_ts, fill=(*amber, 235))

        # Safe-Zone track lanes (matches actual top_k so 6-club Süper Lig has zero empty lanes!)
        n_lanes = min(8, int(meta.get("n_lanes", 8)))
        for slot_i in range(n_lanes):
            sy1 = 328 + slot_i * 94
            d.rectangle([54, sy1, W - 140, sy1 + 80], fill=(9, 22, 42, 184), outline=(56, 217, 255, 56), width=1)

        # Safe-Zone Leader Card (y=1118..1244)
        d.rectangle([54, 1118, W - 140, 1244], fill=(8, 24, 46, 225), outline=(*amber, 190), width=2)
        c.alpha_composite(ov)
        return c


# ---------------------------------------------------------------------------
# Crisp Tactile Data-Race Audio (Subtle marimba year pulse + overtake chime!)
# ---------------------------------------------------------------------------

def synth_soft_tick(freq: float = 520.0, dur: float = 0.12) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 320.0)) * np.exp(-t * 28.0)
    return (0.72 * np.sin(2 * np.pi * freq * t) + 0.28 * np.sin(2 * np.pi * freq * 2.0 * t)) * env


def synth_overtake_chime(freq: float = 587.33) -> np.ndarray:
    dur = 0.55
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (1.0 - np.exp(-t * 220.0)) * np.exp(-t * 6.5)
    return (
        0.55 * np.sin(2 * np.pi * freq * t)
        + 0.30 * np.sin(2 * np.pi * (freq * 1.25) * t)
        + 0.15 * np.sin(2 * np.pi * (freq * 1.5) * t)
    ) * env


def synth_ambient_bed(duration: float, seed: int) -> np.ndarray:
    """Generates a warm, subtle rhythmic lo-fi synth pulse bed so the race feels cinematic & alive."""
    n = int((duration + 0.5) * SR)
    t = np.linspace(0, duration + 0.5, n, endpoint=False)
    # Warm sub-bass chord progression cycling every 4 seconds (A minor -> F -> C -> G)
    chords = [
        (110.00, 220.00, 261.63, 329.63),
        (87.31,  174.61, 220.00, 261.63),
        (130.81, 261.63, 329.63, 392.00),
        (98.00,  196.00, 246.94, 293.66),
    ]
    out = np.zeros(n, dtype=np.float64)
    beat_hz = 2.0  # 120 BPM subtle pulse
    pulse = 0.65 + 0.35 * np.sin(2 * np.pi * beat_hz * t - math.pi / 2) ** 2
    for seg_i in range(int(math.ceil(duration / 4.0))):
        s0 = int(seg_i * 4.0 * SR)
        s1 = min(n, int((seg_i + 1) * 4.0 * SR))
        if s0 >= n:
            break
        ts = t[s0:s1]
        ch = chords[(seg_i + seed) % len(chords)]
        seg = (
            0.40 * np.sin(2 * np.pi * ch[0] * ts)
            + 0.25 * np.sin(2 * np.pi * ch[1] * ts)
            + 0.18 * np.sin(2 * np.pi * ch[2] * ts)
            + 0.14 * np.sin(2 * np.pi * ch[3] * ts)
        )
        # Smooth crossfade envelope per 4s bar
        fade = np.ones(s1 - s0)
        fl = min(int(0.08 * SR), (s1 - s0) // 4)
        fade[:fl] = np.linspace(0, 1, fl)
        fade[-fl:] = np.linspace(1, 0, fl)
        out[s0:s1] += seg * pulse[s0:s1] * fade * 0.22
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


# Regional Filter Sets (instantly multiplies 46 datasets into 130+ distinct Global / Europe / Asia races!)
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


def available_datasets() -> List[str]:
    return sorted(p.stem[3:] for p in DATASETS_DIR.glob("wb_*.json") if p.stat().st_size > 200)


def pick_balanced_combo(region_arg: str) -> Tuple[str, str]:
    keys = available_datasets()
    assert keys, f"No wb_*.json datasets found in {DATASETS_DIR}. Run fetch_worldbank.py first."
    regions = [region_arg] if region_arg in REGION_FILTERS else ["global", "global", "europe", "asia"]
    state = {}
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            state = {}
    combos = [(k, r) for k in keys for r in sorted(set(regions))]
    min_cnt = min(int(state.get(f"{k}_{r}", 0)) for k, r in combos)
    least_used = [c for c in combos if int(state.get(f"{c[0]}_{c[1]}", 0)) == min_cnt]
    return random.choice(least_used)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="random", help="Dataset key or 'random' (auto-discovers all cached World Bank JSONs)")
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

    # Localize dataset titles & country names into crisp natural Turkish!
    if ds_key in DATASET_TR:
        meta["title"], meta["subtitle"] = DATASET_TR[ds_key]
    for iso3, cinfo in all_countries.items():
        if iso3 in COUNTRY_TR:
            cinfo["short"], cinfo["full"] = COUNTRY_TR[iso3]

    # Apply regional edition filter cleanly (skip for non-ISO local Turkish datasets like super_lig_champions!)
    rcfg = REGION_FILTERS[region_key]
    if rcfg["codes"] is not None and any(k in rcfg["codes"] for k in all_countries):
        countries = {k: v for k, v in all_countries.items() if k in rcfg["codes"]}
        meta["title"] = f"{rcfg['label']}{meta['title']}"
    else:
        countries = all_countries
        region_key = "global"

    ep, seed, ts, theme = next_episode(f"{ds_key}_{region_key}", args.theme)
    # Crisp viral pacing: 35-42s total so completion rate & rewatch stay high!
    n_yrs = len(years)
    duration = round(max(35.0, min(42.0, 32.0 + n_yrs * 0.14)), 1)
    hold_end = 3.2
    race_dur = duration - hold_end
    n_frames = int(duration * FPS)
    top_k = min(8, len(countries))
    meta["n_lanes"] = top_k

    # Assign deterministic high-contrast color per country/club (Turkey & Turkish clubs get iconic colors!)
    CLUB_COLS = {"GS": (224, 42, 46), "FB": (245, 198, 28), "BJK": (212, 218, 228), "TS": (152, 32, 68), "BUR": (34, 178, 84), "IBK": (242, 118, 32)}
    pal = VOX_PALETTE if theme == "vox" else TERM_PALETTE
    iso3_list = sorted(countries.keys())
    col_map = {iso3: (CLUB_COLS[iso3] if iso3 in CLUB_COLS else ((226, 36, 46) if iso3 == "TUR" else pal[i % len(pal)])) for i, iso3 in enumerate(iso3_list)}
    tur_ci = iso3_list.index("TUR") if "TUR" in iso3_list else -1

    badge_diam = 46 if theme == "vox" else 42
    badges = preload_flag_badges([info["iso2"] for info in countries.values()], diameter=badge_diam)
    bg_pil = build_static_backdrop(theme, meta, years[0], years[-1], seed=seed)

    # Pre-build dense numeric arrays for instant frame interpolation
    mat = np.zeros((n_yrs, len(iso3_list)), dtype=np.float64)
    for yi, y in enumerate(years):
        yd = data.get(str(y), {})
        for ci, c in enumerate(iso3_list):
            mat[yi, ci] = float(yd.get(c, 0.0))

    # Smooth row slot tracking (float index 0..top_k) for buttery-smooth rank overtakes!
    row_pos = {ci: float(top_k + 1) for ci in range(len(iso3_list))}
    order0 = np.argsort(-mat[0])
    for rk, ci in enumerate(order0):
        row_pos[int(ci)] = float(rk if rk < top_k else top_k + 1)

    smooth_scale = float(max(1e-6, np.max(mat[0]) * 1.06))
    prev_leader = int(order0[0])
    prev_yr_int = years[0]
    sound_events = []  # (t_sec, kind, freq)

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

    # Preload fonts
    f_lbl_vox = font("ui_bold", 24)
    f_val_vox = font("mono", 25)
    f_tick = font("mono", 19)
    f_wm_big = font("condensed", 156)
    f_ldr_vox = font("serif", 46)
    f_ldr_val = font("mono", 52)
    f_tr_pill = font("ui_bold", 26)

    f_lbl_term = font("mono", 21)
    f_val_term = font("mono", 24)
    f_dlt_term = font("mono", 18)
    f_yr_term = font("mono", 22)
    f_ldr_term_sub = font("mono", 19)
    f_ldr_term_name = font("display", 46)
    f_ldr_term_val = font("mono", 52)

    print(f"[Bar Race PRO TR | {ds_key} | {theme.upper()}] Rendering 60 FPS Episode #{ep} ({years[0]}-{years[-1]}, {duration:.1f}s)...")
    try:
        for f_i in range(n_frames):
            t_sec = f_i / float(FPS)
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
                pitch = 380.0 + 260.0 * u_eased
                sound_events.append((t_sec, "tick", pitch))

            order = np.argsort(-vals)
            leader_ci = int(order[0])
            if leader_ci != prev_leader and t_sec > 0.5:
                prev_leader = leader_ci
                sound_events.append((t_sec, "overtake", 659.25))

            # Smooth vertical rank interpolation + strict anti-overlap separation!
            for rk, ci in enumerate(order):
                target_r = float(rk) if rk < top_k else float(top_k + 0.9)
                row_pos[int(ci)] += (target_r - row_pos[int(ci)]) * 0.22

            # Enforce minimum vertical slot separation (zero overlapping text during rank swaps!)
            vis_order = [int(ci) for ci in order[:top_k]]
            disp_slot: Dict[int, float] = {}
            prev_s = -1.0
            for ci in vis_order:
                s = max(0.0, row_pos[ci])
                if prev_s >= 0.0 and s < prev_s + 0.86:
                    s = prev_s + 0.86
                disp_slot[ci] = min(float(top_k - 1) + 0.12, s)
                prev_s = disp_slot[ci]

            target_scale = max(1e-6, float(vals[leader_ci]) * 1.05)
            smooth_scale += (target_scale - smooth_scale) * 0.12

            canvas = bg_pil.copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            # Turkey live rank lookup
            tur_rank = (int(np.where(order == tur_ci)[0][0]) + 1) if tur_ci >= 0 else 0
            tur_val = float(vals[tur_ci]) if tur_ci >= 0 else 0.0

            if theme == "vox":
                ink = (20, 22, 28)
                muted = (108, 104, 98)
                left_x, max_w = 228, 495  # Bar ends <=723, value text <=885 (clear of right Shorts/Reels UI!)

                # Dynamic gridlines & top ticks
                for frac_g in (0.0, 0.5, 1.0):
                    gx = int(left_x + max_w * frac_g)
                    d.line([(gx, 360), (gx, 1090)], fill=(*ink, 24), width=2)
                    draw_centered_text(d, gx, 326, fmt_tick(smooth_scale * frac_g, meta), f_tick, (*muted, 255))

                # Giant bold year watermark cleanly inside Safe Zone!
                d.text((668, 935), str(cur_yr), font=f_wm_big, fill=(*ink, 46))

                flag_blits = []
                for ci in reversed(vis_order):
                    slot = disp_slot[ci]
                    y1 = int(366 + slot * 91)
                    val = float(vals[ci])
                    bw = max(68, int(max_w * min(1.0, val / smooth_scale)))
                    iso3 = iso3_list[ci]
                    cinfo = countries[iso3]
                    col = col_map[iso3]
                    is_tr = (iso3 == "TUR")

                    # Solid cream row wipe prevents ANY background bleed!
                    d.rectangle([52, y1 - 4, W - 130, y1 + 78], fill=(247, 243, 235, 220))
                    lbl = cinfo["short"][:11]
                    bb = d.textbbox((0, 0), lbl, font=f_lbl_vox)
                    lbl_col = (212, 34, 44, 255) if is_tr else (*ink, 255)
                    d.text((left_x - 18 - (bb[2] - bb[0]), y1 + 21), lbl, font=f_lbl_vox, fill=lbl_col)
                    d.rounded_rectangle(
                        [left_x, y1, left_x + bw, y1 + 70], radius=10,
                        fill=(*col, 255), outline=((255, 215, 70, 255) if is_tr else None), width=3 if is_tr else 0,
                    )
                    d.text((left_x + bw + 14, y1 + 20), fmt_val(val, meta), font=f_val_vox, fill=lbl_col)
                    flag_blits.append((cinfo["iso2"], left_x + bw - 30, y1 + 35))

                # Leader card inside Safe Zone (y=1122..1246)
                l_info = countries[iso3_list[leader_ci]]
                l_val_s = fmt_val(float(vals[leader_ci]), meta)
                d.text((100, 1172), l_info["full"][:16], font=f_ldr_vox, fill=(*ink, 255))
                vbb = d.textbbox((0, 0), l_val_s, font=f_ldr_val)
                d.text((W - 164 - (vbb[2] - vbb[0]), 1168), l_val_s, font=f_ldr_val, fill=(*ink, 255))

                # Live Turkey Rank Badge / CTA Pill (y=1264..1342, 100% inside Safe Zone!)
                d.rounded_rectangle([64, 1264, W - 140, 1342], radius=39, fill=(212, 36, 46, 245))
                if tur_ci >= 0 and tur_val > 0:
                    tr_txt = f"TÜRKİYE: #{tur_rank}. SIRA  •  {fmt_val(tur_val, meta)}"
                elif ds_key == "super_lig_champions":
                    tr_txt = "SENİN TAKIMIN HANGİSİ? YORUMA YAZ!"
                else:
                    tr_txt = "EN ÇOK HANGİ ÜLKE ŞAŞIRTTI? YORUMA YAZ!"
                draw_centered_text(d, (64 + W - 140) // 2, 1288, tr_txt, f_tr_pill, (255, 255, 255, 255))

                canvas.alpha_composite(ov)
                for code2, fcx, fcy in flag_blits:
                    badge = badges[code2]
                    canvas.alpha_composite(badge, dest=(fcx - badge.width // 2, fcy - badge.height // 2))

            else:
                cyan = (56, 217, 255)
                amber = (255, 196, 54)
                green = (46, 229, 157)
                coral = (255, 92, 118)
                left_x, max_w = 224, 470  # Ends <=694, value <=875 (100% clear of right UI!)

                # Top terminal year badge cleanly aligned inside Safe Zone (x <= W-140)
                yr_txt = f"YIL: {cur_yr}"
                ybb = d.textbbox((0, 0), yr_txt, font=f_yr_term)
                d.text((W - 158 - (ybb[2] - ybb[0]), 144), yr_txt, font=f_yr_term, fill=(*amber, 255))

                flag_blits = []
                for ci in reversed(vis_order):
                    slot = disp_slot[ci]
                    y1 = int(328 + slot * 94)
                    val = float(vals[ci])
                    pval = float(prev_vals[ci])
                    pct_yoy = ((val - pval) / max(1e-6, pval)) * 100.0 if pval > 1e-6 else 0.0
                    pct_yoy = max(-45.0, min(95.0, pct_yoy))
                    dlt_s = f"{pct_yoy:+.1f}%"
                    dlt_c = green if pct_yoy >= 0 else coral

                    bw = max(68, int(max_w * min(1.0, val / smooth_scale)))
                    iso3 = iso3_list[ci]
                    cinfo = countries[iso3]
                    col = col_map[iso3]
                    is_tr = (iso3 == "TUR")

                    # Opaque dark lane card prevents ANY text collision during rank swaps!
                    lane_outline = (255, 92, 118, 220) if is_tr else (56, 217, 255, 72)
                    d.rectangle([54, y1, W - 140, y1 + 80], fill=(9, 22, 42, 240), outline=lane_outline, width=2 if is_tr else 1)
                    d.text((68, y1 + 27), cinfo["short"][:12], font=f_lbl_term, fill=((255, 215, 70, 255) if is_tr else (240, 248, 255, 255)))
                    d.rectangle(
                        [left_x, y1 + 14, left_x + bw, y1 + 66],
                        fill=(*col, 242), outline=((255, 255, 255, 230) if is_tr else (255, 255, 255, 110)), width=2,
                    )
                    d.text((left_x + bw + 14, y1 + 13), fmt_val(val, meta), font=f_val_term, fill=(255, 255, 255, 255))
                    d.text((left_x + bw + 14, y1 + 45), dlt_s, font=f_dlt_term, fill=(*dlt_c, 255))
                    flag_blits.append((cinfo["iso2"], left_x + bw - 26, y1 + 40))

                tot_top8 = float(np.sum(vals[order[:top_k]])) + 1e-6
                dom_pct = 100.0 * float(vals[leader_ci]) / tot_top8
                l_info = countries[iso3_list[leader_ci]]
                l_val_s = fmt_val(float(vals[leader_ci]), meta)

                d.text((78, 1132), f"ZİRVE LİDERİ  //  {'ŞAMPİYONLUK PAYI' if ds_key == 'super_lig_champions' else 'İLK-8 PAYI'} %{dom_pct:.1f}", font=f_ldr_term_sub, fill=(*amber, 245))
                d.text((78, 1168), l_info["full"].upper()[:15], font=f_ldr_term_name, fill=(255, 255, 255, 255))
                vbb = d.textbbox((0, 0), l_val_s, font=f_ldr_term_val)
                d.text((W - 164 - (vbb[2] - vbb[0]), 1168), l_val_s, font=f_ldr_term_val, fill=(*cyan, 255))

                # Live Turkey Rank Badge / CTA Pill (y=1264..1342, 100% inside Safe Zone!)
                d.rounded_rectangle([54, 1264, W - 140, 1342], radius=39, fill=(212, 36, 46, 238), outline=(255, 215, 70, 220), width=2)
                if tur_ci >= 0 and tur_val > 0:
                    tr_txt = f"TÜRKİYE: #{tur_rank}. SIRA  •  {fmt_val(tur_val, meta)}"
                elif ds_key == "super_lig_champions":
                    tr_txt = "SENİN TAKIMIN HANGİSİ? YORUMA YAZ!"
                else:
                    tr_txt = "HANGİ ÜLKE ŞAŞIRTTI? YORUMA YAZ!"
                draw_centered_text(d, (54 + W - 140) // 2, 1288, tr_txt, f_tr_pill, (255, 255, 255, 255))

                canvas.alpha_composite(ov)
                for code2, fcx, fcy in flag_blits:
                    badge = badges[code2]
                    canvas.alpha_composite(badge, dest=(fcx - badge.width // 2, fcy - badge.height // 2))

            bgr = np.asarray(canvas.convert("RGB"), dtype=np.uint8)[:, :, ::-1]
            proc.stdin.write(bgr.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(err[-800:])

    # Audio mix: warm ambient synth pulse + year ticks + overtake chimes
    audio = synth_ambient_bed(duration, seed=seed)
    for ev_t, kind, freq in sound_events:
        clip = synth_overtake_chime(freq) if kind == "overtake" else synth_soft_tick(freq)
        gain = 0.65 if kind == "overtake" else 0.28
        s0 = int(ev_t * SR)
        s1 = min(len(audio), s0 + len(clip))
        if s0 < len(audio):
            audio[s0:s1] += clip[: s1 - s0] * gain

    peak = float(np.max(np.abs(audio))) + 1e-9
    norm = np.clip((audio / peak) * 0.86 * 32767.0, -32768, 32767).astype(np.int16)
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
    if ds_key == "super_lig_champions":
        dyn_title = f"Süper Lig Şampiyonluk Yarışı ({years[0]}–{years[-1]}) — Zirvede Kim Var? #shorts"[:96]
        dyn_caption = (
            f"1959'dan günümüze Süper Lig şampiyonluk yarışı! "
            f"Senin takımın hangisi? Arkadaşına gönder ve yoruma yaz!\n\n"
            f"#shorts #süperlig #galatasaray #fenerbahçe #beşiktaş"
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
    print(f"[Bar Race PRO TR | {ds_key} | {theme.upper()}] DONE ({duration:.1f}s) -> {out_mp4}")


if __name__ == "__main__":
    main()
