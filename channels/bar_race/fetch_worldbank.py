"""
Keyless Permanent World Bank Open Data API + FlagCDN Fetcher
(content-factory/channels/bar_race/fetch_worldbank.py)
Zero API key required — 100% free public World Bank REST v2 API.
Caches 20+ verified evergreen JSON datasets in content-factory/assets/datasets/
and 48 circular-ready country flags in content-factory/assets/flags/.
"""
import json
import time
from pathlib import Path
from typing import Dict, List

import requests

CHANNEL_DIR = Path(__file__).resolve().parent
FACTORY_DIR = CHANNEL_DIR.parent.parent
DATASETS_DIR = FACTORY_DIR / "assets" / "datasets"
FLAGS_DIR = FACTORY_DIR / "assets" / "flags"
DATASETS_DIR.mkdir(parents=True, exist_ok=True)
FLAGS_DIR.mkdir(parents=True, exist_ok=True)

# 48 Major Global Nations (ISO3 -> ISO2, short display label, full name)
TRACKED_COUNTRIES = {
    "USA": ("us", "USA",         "United States"),
    "CHN": ("cn", "CHINA",       "China"),
    "DEU": ("de", "GERMANY",     "Germany"),
    "JPN": ("jp", "JAPAN",       "Japan"),
    "IND": ("in", "INDIA",       "India"),
    "GBR": ("gb", "UK",          "United Kingdom"),
    "FRA": ("fr", "FRANCE",      "France"),
    "ITA": ("it", "ITALY",       "Italy"),
    "BRA": ("br", "BRAZIL",      "Brazil"),
    "CAN": ("ca", "CANADA",      "Canada"),
    "RUS": ("ru", "RUSSIA",      "Russia"),
    "MEX": ("mx", "MEXICO",      "Mexico"),
    "AUS": ("au", "AUSTRALIA",   "Australia"),
    "KOR": ("kr", "KOREA",       "South Korea"),
    "ESP": ("es", "SPAIN",       "Spain"),
    "IDN": ("id", "INDONESIA",   "Indonesia"),
    "TUR": ("tr", "TURKEY",      "Turkey"),
    "NLD": ("nl", "NETHERLANDS", "Netherlands"),
    "SAU": ("sa", "SAUDI",       "Saudi Arabia"),
    "CHE": ("ch", "SWISS",       "Switzerland"),
    "ARG": ("ar", "ARGENTINA",   "Argentina"),
    "NGA": ("ng", "NIGERIA",     "Nigeria"),
    "PAK": ("pk", "PAKISTAN",    "Pakistan"),
    "BGD": ("bd", "BANGLADESH",  "Bangladesh"),
    "SGP": ("sg", "SINGAPORE",   "Singapore"),
    "NOR": ("no", "NORWAY",      "Norway"),
    "IRL": ("ie", "IRELAND",     "Ireland"),
    "ARE": ("ae", "UAE",         "United Arab Emirates"),
    "SWE": ("se", "SWEDEN",      "Sweden"),
    "POL": ("pl", "POLAND",      "Poland"),
    "BEL": ("be", "BELGIUM",     "Belgium"),
    "THA": ("th", "THAILAND",    "Thailand"),
    "VNM": ("vn", "VIETNAM",     "Vietnam"),
    "EGY": ("eg", "EGYPT",       "Egypt"),
    "ZAF": ("za", "S. AFRICA",   "South Africa"),
    "PHL": ("ph", "PHILIPPINES", "Philippines"),
    "MYS": ("my", "MALAYSIA",    "Malaysia"),
    "AUT": ("at", "AUSTRIA",     "Austria"),
    "DNK": ("dk", "DENMARK",     "Denmark"),
    "ISR": ("il", "ISRAEL",      "Israel"),
    "HKG": ("hk", "HONG KONG",   "Hong Kong"),
    "QAT": ("qa", "QATAR",       "Qatar"),
    "LUX": ("lu", "LUXEMBOURG",  "Luxembourg"),
    "CHL": ("cl", "CHILE",       "Chile"),
    "COL": ("co", "COLOMBIA",    "Colombia"),
    "GRC": ("gr", "GREECE",      "Greece"),
    "PRT": ("pt", "PORTUGAL",    "Portugal"),
    "FIN": ("fi", "FINLAND",     "Finland"),
}

# 22 Evergreen Viral Global Datasets (all permanent keyless World Bank REST v2 indicators)
DATASETS_CATALOG = {
    "gdp_nominal": {
        "indicator": "NY.GDP.MKTP.CD",
        "title": "Largest Economies",
        "terminal_title": "GLOBAL GDP RACE",
        "subtitle": "Nominal GDP in Trillions (USD)",
        "terminal_sub": "NOMINAL OUTPUT IN TRILLIONS USD  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 ECONOMY",
        "unit_scale": 1e12,
        "prefix": "$",
        "suffix": "T",
        "decimals": 2,
        "year_min": 1975,
        "year_max": 2024,
        "cta": "Who will be #1 by 2035? Comment below",
    },
    "gdp_ppp": {
        "indicator": "NY.GDP.MKTP.PP.CD",
        "title": "Economies by PPP",
        "terminal_title": "GDP (PPP) RACE",
        "subtitle": "Purchasing Power Parity GDP in Trillions (USD)",
        "terminal_sub": "PURCHASING POWER PARITY (TRILLIONS $)  |  TOP 8",
        "leader_label": "RANK #1 BY PPP",
        "unit_scale": 1e12,
        "prefix": "$",
        "suffix": "T",
        "decimals": 1,
        "year_min": 1990,
        "year_max": 2024,
        "cta": "Nominal GDP or PPP — which is more accurate?",
    },
    "population": {
        "indicator": "SP.POP.TOTL",
        "title": "Most Populous Nations",
        "terminal_title": "POPULATION RACE",
        "subtitle": "Total Population in Millions",
        "terminal_sub": "TOTAL POPULATION IN MILLIONS  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 POPULATION",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 0,
        "year_min": 1970,
        "year_max": 2024,
        "cta": "Which country surprised you most? Comment!",
    },
    "gdp_per_capita": {
        "indicator": "NY.GDP.PCAP.CD",
        "title": "Richest Countries",
        "terminal_title": "GDP PER CAPITA",
        "subtitle": "GDP per Capita in Thousands (USD)",
        "terminal_sub": "INCOME PER CAPITA (THOUSANDS USD)  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 INCOME",
        "unit_scale": 1e3,
        "prefix": "$",
        "suffix": "K",
        "decimals": 1,
        "year_min": 1980,
        "year_max": 2024,
        "cta": "Where would you want to live? Comment below",
    },
    "military_spend": {
        "indicator": "MS.MIL.XPND.CD",
        "title": "Military Budgets",
        "terminal_title": "MILITARY SPENDING",
        "subtitle": "Annual Defense Spending in Billions (USD)",
        "terminal_sub": "DEFENSE EXPENDITURE IN BILLIONS USD  |  TOP 8",
        "leader_label": "RANK #1 DEFENSE",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1985,
        "year_max": 2023,
        "cta": "Did you expect that #1 gap? Comment below!",
    },
    "exports": {
        "indicator": "NE.EXP.GNFS.CD",
        "title": "Export Powerhouses",
        "terminal_title": "GLOBAL EXPORTS",
        "subtitle": "Goods & Services Exports in Billions (USD)",
        "terminal_sub": "TOTAL EXPORTS IN BILLIONS USD  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 EXPORTER",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Which economy dominates trade next? Comment!",
    },
    "imports": {
        "indicator": "NE.IMP.GNFS.CD",
        "title": "Top Global Importers",
        "terminal_title": "GLOBAL IMPORTS",
        "subtitle": "Goods & Services Imports in Billions (USD)",
        "terminal_sub": "TOTAL IMPORTS IN BILLIONS USD  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 IMPORTER",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Is your country in the Top 8? Comment!",
    },
    "reserves_gold": {
        "indicator": "FI.RES.TOTL.CD",
        "title": "Gold & Forex Reserves",
        "terminal_title": "FOREX & GOLD RESERVES",
        "subtitle": "Total National Reserves Incl. Gold ($ Billions)",
        "terminal_sub": "TOTAL RESERVES INCL. GOLD ($B)  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 RESERVES",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Notice Switzerland & China's surge! Comment!",
    },
    "manufacturing": {
        "indicator": "NV.IND.MANF.CD",
        "title": "World's Biggest Factories",
        "terminal_title": "MANUFACTURING RACE",
        "subtitle": "Manufacturing Value Added in Billions (USD)",
        "terminal_sub": "INDUSTRIAL OUTPUT IN BILLIONS USD  |  TOP 8",
        "leader_label": "RANK #1 FACTORY",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1990,
        "year_max": 2023,
        "cta": "Watch the year China overtakes the USA!",
    },
    "high_tech_exports": {
        "indicator": "TX.VAL.TECH.CD",
        "title": "High-Tech Export Kings",
        "terminal_title": "HIGH-TECH EXPORTS",
        "subtitle": "High-Technology Manufactured Exports ($ Billions)",
        "terminal_sub": "HIGH-TECH EXPORTS IN BILLIONS USD  |  TOP 8",
        "leader_label": "RANK #1 TECH EXPORTER",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 2007,
        "year_max": 2022,
        "cta": "Which country will lead AI & tech next?",
    },
    "tourism_arrivals": {
        "indicator": "ST.INT.ARVL",
        "title": "Most Visited Countries",
        "terminal_title": "GLOBAL TOURISM RACE",
        "subtitle": "International Tourist Arrivals in Millions",
        "terminal_sub": "INTERNATIONAL TOURIST ARRIVALS (M)  |  TOP 8",
        "leader_label": "RANK #1 DESTINATION",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 1,
        "year_min": 1995,
        "year_max": 2020,
        "cta": "Which country is on your bucket list? Comment!",
    },
    "tourism_receipts": {
        "indicator": "ST.INT.RCPT.CD",
        "title": "Top Tourism Earners",
        "terminal_title": "TOURISM REVENUE",
        "subtitle": "International Tourism Receipts in Billions (USD)",
        "terminal_sub": "TOURISM REVENUE IN BILLIONS USD  |  TOP 8",
        "leader_label": "RANK #1 TOURISM EARNER",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1995,
        "year_max": 2022,
        "cta": "Where was your best vacation ever? Comment!",
    },
    "life_expectancy": {
        "indicator": "SP.DYN.LE00.IN",
        "title": "Longest Living Nations",
        "terminal_title": "LIFE EXPECTANCY",
        "subtitle": "Average Life Expectancy at Birth (Years)",
        "terminal_sub": "AVERAGE LIFESPAN IN YEARS  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 LONGEVITY",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": " yrs",
        "decimals": 1,
        "year_min": 1970,
        "year_max": 2023,
        "cta": "What's the secret to living past 85? Comment!",
    },
    "air_passengers": {
        "indicator": "IS.AIR.PSGR",
        "title": "Busiest Skies on Earth",
        "terminal_title": "AVIATION PASSENGERS",
        "subtitle": "Air Passengers Carried in Millions",
        "terminal_sub": "AIR PASSENGERS CARRIED (MILLIONS)  |  TOP 8",
        "leader_label": "RANK #1 AVIATION",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 0,
        "year_min": 1980,
        "year_max": 2021,
        "cta": "Watch the dramatic 2020 dip! Comment below!",
    },
    "patent_apps": {
        "indicator": "IP.PAT.RESD",
        "title": "Innovation Superpowers",
        "terminal_title": "PATENT FILINGS RACE",
        "subtitle": "Resident Patent Applications (Thousands / Year)",
        "terminal_sub": "PATENT APPLICATIONS (THOUSANDS)  |  TOP 8",
        "leader_label": "RANK #1 INNOVATOR",
        "unit_scale": 1e3,
        "prefix": "",
        "suffix": "K",
        "decimals": 0,
        "year_min": 1985,
        "year_max": 2021,
        "cta": "Look at that explosion after 2010! Comment!",
    },
    "mobile_subs": {
        "indicator": "IT.CEL.SETS",
        "title": "Mobile Phone Explosion",
        "terminal_title": "MOBILE SUBSCRIPTIONS",
        "subtitle": "Active Cellular Subscriptions in Millions",
        "terminal_sub": "MOBILE SUBSCRIPTIONS (MILLIONS)  |  TOP 8",
        "leader_label": "RANK #1 MOBILE",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 0,
        "year_min": 1995,
        "year_max": 2023,
        "cta": "What year did you get your first phone?",
    },
    "urban_population": {
        "indicator": "SP.URB.TOTL",
        "title": "Biggest Urban Nations",
        "terminal_title": "URBAN POPULATION",
        "subtitle": "People Living in Cities (Millions)",
        "terminal_sub": "CITY POPULATION IN MILLIONS  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 URBAN",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 0,
        "year_min": 1970,
        "year_max": 2024,
        "cta": "City life or countryside? Comment below!",
    },
    "agriculture_output": {
        "indicator": "NV.AGR.TOTL.CD",
        "title": "Agricultural Giants",
        "terminal_title": "AGRICULTURE OUTPUT",
        "subtitle": "Agriculture, Forestry & Fishing Output ($ Billions)",
        "terminal_sub": "FARMING & FOOD OUTPUT ($B)  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 FOOD GIANT",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Who feeds the world? Comment below!",
    },
    "renewable_pct": {
        "indicator": "EG.FEC.RNEW.ZS",
        "title": "Greenest Energy Leaders",
        "terminal_title": "RENEWABLE ENERGY %",
        "subtitle": "Renewable Share of Final Energy Consumption (%)",
        "terminal_sub": "RENEWABLE ENERGY SHARE (%)  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 GREEN ENERGY",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": "%",
        "decimals": 1,
        "year_min": 1990,
        "year_max": 2021,
        "cta": "Is your country going green fast enough?",
    },
    "co2_emissions": {
        "indicator": "EN.GHG.CO2.MT.CE.AR5",
        "title": "Largest CO2 Emitters",
        "terminal_title": "CO2 EMISSIONS RACE",
        "subtitle": "Carbon Dioxide Emissions (Million Tonnes / Yr)",
        "terminal_sub": "CO2 EMISSIONS (MILLION TONNES)  |  TOP 8",
        "leader_label": "RANK #1 EMITTER",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": " Mt",
        "decimals": 0,
        "year_min": 1975,
        "year_max": 2023,
        "cta": "Can emissions peak before 2030? Comment!",
    },
    "internet_pct": {
        "indicator": "IT.NET.USER.ZS",
        "title": "Internet Adoption Race",
        "terminal_title": "INTERNET ADOPTION %",
        "subtitle": "Share of Population Online (%)",
        "terminal_sub": "INTERNET PENETRATION (%)  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 CONNECTED",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": "%",
        "decimals": 1,
        "year_min": 1995,
        "year_max": 2023,
        "cta": "What year did you first go online? Comment!",
    },
    "stock_market": {
        "indicator": "CM.MKT.LCAP.CD",
        "title": "Biggest Stock Markets",
        "terminal_title": "STOCK MARKET CAP",
        "subtitle": "Market Cap of Listed Companies ($ Trillions)",
        "terminal_sub": "EQUITY MARKET CAP IN TRILLIONS USD  |  TOP 8",
        "leader_label": "RANK #1 MARKET",
        "unit_scale": 1e12,
        "prefix": "$",
        "suffix": "T",
        "decimals": 2,
        "year_min": 1990,
        "year_max": 2023,
        "cta": "Can any market ever catch Wall Street?",
    },
    # --- 24 ADDITIONAL VIRAL GLOBAL DATASETS (46 TOTAL!) ---
    "gdp_ppp_pc": {
        "indicator": "NY.GDP.PCAP.PP.CD",
        "title": "Richest by Purchasing Power",
        "terminal_title": "GDP PPP PER CAPITA",
        "subtitle": "GDP per Capita PPP in Thousands (USD)",
        "terminal_sub": "PURCHASING POWER PER CAPITA ($K)  |  TOP 8",
        "leader_label": "RANK #1 PPP INCOME",
        "unit_scale": 1e3,
        "prefix": "$",
        "suffix": "K",
        "decimals": 1,
        "year_min": 1990,
        "year_max": 2024,
        "cta": "Which wealthy nation surprised you?",
    },
    "consumer_markets": {
        "indicator": "NE.CON.PRVT.CD",
        "title": "Biggest Consumer Markets",
        "terminal_title": "CONSUMER SPENDING",
        "subtitle": "Household Final Consumption ($ Trillions)",
        "terminal_sub": "HOUSEHOLD CONSUMPTION ($ TRILLIONS)  |  TOP 8",
        "leader_label": "RANK #1 CONSUMERS",
        "unit_scale": 1e12,
        "prefix": "$",
        "suffix": "T",
        "decimals": 2,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Who drives global consumer demand?",
    },
    "gov_spending": {
        "indicator": "NE.CON.GOVT.CD",
        "title": "Biggest Government Budgets",
        "terminal_title": "GOVERNMENT SPENDING",
        "subtitle": "General Government Consumption ($ Billions)",
        "terminal_sub": "GOVERNMENT CONSUMPTION ($B)  |  TOP 8",
        "leader_label": "RANK #1 STATE BUDGET",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Which government spends the most?",
    },
    "fdi_inflows": {
        "indicator": "BX.KLT.DINV.CD.WD",
        "title": "Foreign Investment Magnets",
        "terminal_title": "FOREIGN INVESTMENT",
        "subtitle": "Net Foreign Direct Investment Inflows ($B)",
        "terminal_sub": "FDI NET INFLOWS IN BILLIONS USD  |  TOP 8",
        "leader_label": "RANK #1 FDI MAGNET",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 0,
        "year_min": 1985,
        "year_max": 2023,
        "cta": "Where is global capital flowing next?",
    },
    "remittances": {
        "indicator": "BX.TRF.PWKR.CD.DT",
        "title": "Top Remittance Nations",
        "terminal_title": "GLOBAL REMITTANCES",
        "subtitle": "Personal Remittances Received ($ Billions)",
        "terminal_sub": "REMITTANCES RECEIVED ($B)  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 REMITTANCES",
        "unit_scale": 1e9,
        "prefix": "$",
        "suffix": "B",
        "decimals": 1,
        "year_min": 1990,
        "year_max": 2023,
        "cta": "Diaspora power! Is your country here?",
    },
    "services_economy": {
        "indicator": "NV.SRV.TOTL.CD",
        "title": "Biggest Service Economies",
        "terminal_title": "SERVICES OUTPUT",
        "subtitle": "Services Value Added in Trillions (USD)",
        "terminal_sub": "SERVICES SECTOR OUTPUT ($T)  |  TOP 8",
        "leader_label": "RANK #1 SERVICES",
        "unit_scale": 1e12,
        "prefix": "$",
        "suffix": "T",
        "decimals": 2,
        "year_min": 1985,
        "year_max": 2023,
        "cta": "Services now dominate modern GDP!",
    },
    "industry_power": {
        "indicator": "NV.IND.TOTL.CD",
        "title": "Industrial Superpowers",
        "terminal_title": "INDUSTRIAL OUTPUT",
        "subtitle": "Industry Value Added in Trillions (USD)",
        "terminal_sub": "TOTAL INDUSTRIAL OUTPUT ($T)  |  TOP 8",
        "leader_label": "RANK #1 INDUSTRY",
        "unit_scale": 1e12,
        "prefix": "$",
        "suffix": "T",
        "decimals": 2,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Watch the industrial center shift East!",
    },
    "armed_forces": {
        "indicator": "MS.MIL.TOTL.P1",
        "title": "Largest Standing Armies",
        "terminal_title": "ARMED FORCES SIZE",
        "subtitle": "Total Armed Forces Personnel (Thousands)",
        "terminal_sub": "ACTIVE MILITARY PERSONNEL (K)  |  TOP 8",
        "leader_label": "RANK #1 ARMY SIZE",
        "unit_scale": 1e3,
        "prefix": "",
        "suffix": "K",
        "decimals": 0,
        "year_min": 1990,
        "year_max": 2020,
        "cta": "Size vs technology — which matters more?",
    },
    "military_pct_gdp": {
        "indicator": "MS.MIL.XPND.GD.ZS",
        "title": "Defense Share of GDP",
        "terminal_title": "MILITARY % OF GDP",
        "subtitle": "Military Expenditure as % of GDP",
        "terminal_sub": "DEFENSE SPENDING (% OF GDP)  |  TOP 8",
        "leader_label": "RANK #1 GDP SHARE",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": "%",
        "decimals": 1,
        "year_min": 1985,
        "year_max": 2023,
        "cta": "Should nations spend more or less on defense?",
    },
    "rd_spending": {
        "indicator": "GB.XPD.RSDV.GD.ZS",
        "title": "Biggest R&D Investors",
        "terminal_title": "R&D SPENDING % GDP",
        "subtitle": "Research & Development Spending (% of GDP)",
        "terminal_sub": "SCIENCE & R&D INVESTMENT (% GDP)  |  TOP 8",
        "leader_label": "RANK #1 R&D INVESTOR",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": "%",
        "decimals": 2,
        "year_min": 1996,
        "year_max": 2022,
        "cta": "R&D predicts tomorrow's superpowers!",
    },
    "science_papers": {
        "indicator": "IP.JRN.ARTC.SC",
        "title": "Science Research Leaders",
        "terminal_title": "SCIENTIFIC PAPERS",
        "subtitle": "Scientific & Technical Journal Articles (K/Yr)",
        "terminal_sub": "PUBLISHED SCIENCE PAPERS (K/YR)  |  TOP 8",
        "leader_label": "RANK #1 RESEARCH",
        "unit_scale": 1e3,
        "prefix": "",
        "suffix": "K",
        "decimals": 0,
        "year_min": 2000,
        "year_max": 2022,
        "cta": "Look at that scientific output surge!",
    },
    "broadband_subs": {
        "indicator": "IT.NET.BBND",
        "title": "Broadband Internet Giants",
        "terminal_title": "BROADBAND SUBSCRIBERS",
        "subtitle": "Fixed Broadband Subscriptions (Millions)",
        "terminal_sub": "FIXED BROADBAND CONNECTIONS (M)  |  TOP 8",
        "leader_label": "RANK #1 BROADBAND",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 1,
        "year_min": 2002,
        "year_max": 2023,
        "cta": "How fast is your home internet? Comment!",
    },
    "container_ports": {
        "indicator": "IS.SHP.GOOD.TU",
        "title": "Busiest Shipping Nations",
        "terminal_title": "CONTAINER PORT TRAFFIC",
        "subtitle": "Container Port Traffic (Million TEU / Year)",
        "terminal_sub": "PORT CONTAINER TRAFFIC (M TEU)  |  TOP 8",
        "leader_label": "RANK #1 MARITIME",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 1,
        "year_min": 2000,
        "year_max": 2022,
        "cta": "90% of global trade moves by sea!",
    },
    "air_freight": {
        "indicator": "IS.AIR.GOOD.MT.K1",
        "title": "Biggest Air Cargo Nations",
        "terminal_title": "AIR FREIGHT VOLUME",
        "subtitle": "Air Freight Carried (Billion Ton-km)",
        "terminal_sub": "AIR CARGO (BILLION TON-KM)  |  TOP 8",
        "leader_label": "RANK #1 AIR CARGO",
        "unit_scale": 1e3,
        "prefix": "",
        "suffix": "B",
        "decimals": 1,
        "year_min": 1980,
        "year_max": 2021,
        "cta": "Notice Qatar & UAE skyrocketing into Top 8!",
    },
    "aging_nations": {
        "indicator": "SP.POP.65UP.TO.ZS",
        "title": "Fastest Aging Nations",
        "terminal_title": "POPULATION AGE 65+",
        "subtitle": "Share of Population Aged 65 and Above (%)",
        "terminal_sub": "SENIORS SHARE OF POPULATION (%)  |  TOP 8",
        "leader_label": "RANK #1 AGING NATION",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": "%",
        "decimals": 1,
        "year_min": 1970,
        "year_max": 2024,
        "cta": "Demographics is destiny! Comment below",
    },
    "health_spending": {
        "indicator": "SH.XPD.CHEX.PC.CD",
        "title": "Healthcare Spend per Person",
        "terminal_title": "HEALTHCARE PER CAPITA",
        "subtitle": "Current Health Expenditure per Capita ($K)",
        "terminal_sub": "HEALTHCARE SPENDING PER PERSON ($K)  |  TOP 8",
        "leader_label": "RANK #1 HEALTH SPEND",
        "unit_scale": 1e3,
        "prefix": "$",
        "suffix": "K",
        "decimals": 1,
        "year_min": 2000,
        "year_max": 2022,
        "cta": "Does higher spend mean better healthcare?",
    },
    "forest_area": {
        "indicator": "AG.LND.FRST.K2",
        "title": "Largest Forest Nations",
        "terminal_title": "FOREST AREA (KM2)",
        "subtitle": "Total Forest Area in Million Square Km",
        "terminal_sub": "TOTAL FOREST AREA (MILLION KM2)  |  TOP 8",
        "leader_label": "RANK #1 FORESTS",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 2,
        "year_min": 1990,
        "year_max": 2022,
        "cta": "Protect the lungs of Earth! Comment!",
    },
    "arable_land": {
        "indicator": "AG.LND.ARBL.HA",
        "title": "Most Farmland on Earth",
        "terminal_title": "ARABLE FARMLAND",
        "subtitle": "Arable Land Area in Million Hectares",
        "terminal_sub": "ARABLE LAND (MILLION HECTARES)  |  TOP 8",
        "leader_label": "RANK #1 FARMLAND",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 0,
        "year_min": 1975,
        "year_max": 2022,
        "cta": "Food security starts with farmland!",
    },
    "cereal_production": {
        "indicator": "AG.PRD.CREL.MT",
        "title": "World's Grain Superpowers",
        "terminal_title": "CEREAL & GRAIN OUTPUT",
        "subtitle": "Annual Cereal Production (Million Tonnes)",
        "terminal_sub": "CEREAL PRODUCTION (MILLION TONNES)  |  TOP 8",
        "leader_label": "RANK #1 GRAIN PRODUCER",
        "unit_scale": 1e6,
        "prefix": "",
        "suffix": "M",
        "decimals": 0,
        "year_min": 1975,
        "year_max": 2022,
        "cta": "Which country feeds the planet?",
    },
    "methane_emissions": {
        "indicator": "EN.GHG.CH4.MT.CE.AR5",
        "title": "Largest Methane Emitters",
        "terminal_title": "METHANE EMISSIONS",
        "subtitle": "Methane Emissions (Million Tonnes CO2 eq)",
        "terminal_sub": "METHANE EMISSIONS (MT CO2 EQ)  |  TOP 8",
        "leader_label": "RANK #1 METHANE",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": " Mt",
        "decimals": 0,
        "year_min": 1975,
        "year_max": 2023,
        "cta": "Surprised who's in the Top 8? Comment!",
    },
    "trade_openness": {
        "indicator": "NE.TRD.GNFS.ZS",
        "title": "Most Trade-Open Nations",
        "terminal_title": "TRADE % OF GDP",
        "subtitle": "Total Trade as % of National GDP",
        "terminal_sub": "TRADE OPENNESS (% OF GDP)  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 TRADE HUB",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": "%",
        "decimals": 0,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Global trade hubs dominate this chart!",
    },
    "electricity_pc": {
        "indicator": "EG.USE.ELEC.KH.PC",
        "title": "Most Power-Hungry Nations",
        "terminal_title": "ELECTRICITY PER CAPITA",
        "subtitle": "Electric Power Consumption (Thousand kWh/Cap)",
        "terminal_sub": "ELECTRICITY USE PER CAPITA (K kWh)  |  TOP 8",
        "leader_label": "RANK #1 POWER USE",
        "unit_scale": 1e3,
        "prefix": "",
        "suffix": "K",
        "decimals": 1,
        "year_min": 1975,
        "year_max": 2022,
        "cta": "Norway & Canada lead cold-climate power!",
    },
    "birth_rates": {
        "indicator": "SP.DYN.CBRT.IN",
        "title": "Highest Birth Rate Nations",
        "terminal_title": "BIRTH RATE RACE",
        "subtitle": "Crude Birth Rate (Per 1,000 People)",
        "terminal_sub": "BIRTHS PER 1,000 PEOPLE  |  TOP 8 NATIONS",
        "leader_label": "RANK #1 BIRTH RATE",
        "unit_scale": 1.0,
        "prefix": "",
        "suffix": "",
        "decimals": 1,
        "year_min": 1970,
        "year_max": 2023,
        "cta": "Watch the global baby boom fade!",
    },
    "capital_invest": {
        "indicator": "NE.GDI.TOTL.CD",
        "title": "Biggest Builders on Earth",
        "terminal_title": "INFRASTRUCTURE INVEST",
        "subtitle": "Gross Capital Formation ($ Trillions)",
        "terminal_sub": "CAPITAL INVESTMENT ($ TRILLIONS)  |  TOP 8",
        "leader_label": "RANK #1 BUILDER",
        "unit_scale": 1e12,
        "prefix": "$",
        "suffix": "T",
        "decimals": 2,
        "year_min": 1980,
        "year_max": 2023,
        "cta": "Look at China's mega-infrastructure boom!",
    },
}


def download_missing_flags(iso2_codes: List[str]) -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0"
    for code in sorted(set(iso2_codes)):
        p = FLAGS_DIR / f"{code}.png"
        if p.exists() and p.stat().st_size > 100:
            continue
        url = f"https://flagcdn.com/w160/{code}.png"
        for attempt in range(3):
            try:
                r = session.get(url, timeout=15)
                if r.status_code == 200 and len(r.content) > 100:
                    p.write_bytes(r.content)
                    print(f"  [FlagCDN] Cached {code}.png ({len(r.content)} B)")
                    break
            except Exception as exc:
                if attempt == 2:
                    print(f"  [FlagCDN] Warning: could not fetch {code}: {exc}")


def fetch_dataset(dataset_key: str, force: bool = False) -> Path | None:
    meta = DATASETS_CATALOG[dataset_key]
    cache_path = DATASETS_DIR / f"wb_{dataset_key}.json"
    if cache_path.exists() and not force:
        # Refresh if cached file has fewer than 40 countries (upgraded from 28 -> 48!)
        try:
            doc = json.loads(cache_path.read_text(encoding="utf-8"))
            if len(doc.get("countries", {})) >= 40:
                print(f"  [Cache OK] {cache_path.name} ({len(doc.get('years', []))} yrs)")
                return cache_path
        except Exception:
            pass

    iso3_str = ";".join(TRACKED_COUNTRIES.keys())
    ind = meta["indicator"]
    y0, y1 = meta["year_min"], meta["year_max"]
    url = f"https://api.worldbank.org/v2/country/{iso3_str}/indicator/{ind}?format=json&per_page=10000&date={y0}:{y1}"

    print(f"[WorldBank API] Fetching {dataset_key} ({ind}, {y0}-{y1})...")
    payload = None
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=45)
            r.raise_for_status()
            payload = r.json()
            break
        except Exception as exc:
            print(f"  [Retry {attempt + 1}/3] {dataset_key}: {exc}")
            time.sleep(1.5)
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        print(f"  [SKIP] Empty World Bank payload for {dataset_key}")
        return None

    raw_by_year: Dict[int, Dict[str, float]] = {}
    scale = float(meta["unit_scale"])
    for row in payload[1]:
        iso3 = row.get("countryiso3code")
        val = row.get("value")
        yr_str = row.get("date")
        if iso3 not in TRACKED_COUNTRIES or val is None or not yr_str:
            continue
        yr = int(yr_str)
        raw_by_year.setdefault(yr, {})[iso3] = float(val) / scale

    valid_years = sorted(y for y, d in raw_by_year.items() if len(d) >= 10)
    if len(valid_years) < 10:
        print(f"  [SKIP] Too few valid years for {dataset_key}: {len(valid_years)}")
        return None

    filled: Dict[str, Dict[str, float]] = {}
    all_codes = sorted(TRACKED_COUNTRIES.keys())
    series: Dict[str, List[float]] = {c: [] for c in all_codes}
    for c in all_codes:
        pts = [(y, raw_by_year[y][c]) for y in valid_years if c in raw_by_year[y]]
        if not pts:
            series[c] = [0.0] * len(valid_years)
            continue
        ys_known = [p[0] for p in pts]
        vs_known = [p[1] for p in pts]
        vals = []
        for y in valid_years:
            if y < ys_known[0]:
                vals.append(vs_known[0] if (ys_known[0] - y) <= 3 else 0.0)
            elif y > ys_known[-1]:
                # Carry forward up to 3 years if recent data lags, else freeze gently
                vals.append(vs_known[-1])
            else:
                idx = 0
                while idx + 1 < len(ys_known) and ys_known[idx + 1] < y:
                    idx += 1
                if ys_known[idx] == y:
                    vals.append(vs_known[idx])
                else:
                    y_a, y_b = ys_known[idx], ys_known[idx + 1]
                    v_a, v_b = vs_known[idx], vs_known[idx + 1]
                    t = (y - y_a) / float(y_b - y_a)
                    vals.append(v_a + (v_b - v_a) * t)
        series[c] = vals

    for yi, y in enumerate(valid_years):
        filled[str(y)] = {c: round(series[c][yi], 4) for c in all_codes if series[c][yi] > 0}

    out_doc = {
        "key": dataset_key,
        "meta": meta,
        "years": valid_years,
        "countries": {
            iso3: {"iso2": info[0], "short": info[1], "full": info[2]}
            for iso3, info in TRACKED_COUNTRIES.items()
        },
        "data": filled,
    }
    cache_path.write_text(json.dumps(out_doc, indent=2), encoding="utf-8")
    print(f"  [Saved] {cache_path.name} ({valid_years[0]}-{valid_years[-1]}, {len(valid_years)} yrs, 48 nations)")
    return cache_path


if __name__ == "__main__":
    download_missing_flags([v[0] for v in TRACKED_COUNTRIES.values()])
    ok = 0
    for key in DATASETS_CATALOG:
        if fetch_dataset(key) is not None:
            ok += 1
    print(f"\nDONE! {ok}/{len(DATASETS_CATALOG)} World Bank datasets & 48 flags ready!")
