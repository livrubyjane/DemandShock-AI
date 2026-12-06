#!/usr/bin/env python3
"""
DemandShock AI - Synthetic Indian Retail Demand Dataset Generator
==================================================================
*** ALL OUTPUT IS SIMULATED. Not real sales, not real company data. ***
Brand names are real-market labels only; prices are illustrative inputs.
Regional/festival/seasonal effects are simulation ASSUMPTIONS, not claims
about actual purchasing behaviour.

Outputs (in --out):
  products.csv, cities.csv, events.csv, sales_daily.parquet,
  simulation_config.json, dataset_report.md, ground_truth/product_sim_params.csv

Reproducibility: every product has its own RNG streams derived from
(seed, product_id), so output is identical regardless of --batch-size.

Usage:  python generate_dataset.py --out ./demandshock_data [--seed 20240101]
"""
import argparse
import hashlib
import json
import math
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from catalogue import build_catalogue, GROCERY, ELECT, FASHION, BEAUTY, HOME

GENERATOR_VERSION = "1.0.0"
DEFAULT_SEED = 20240101

# =============================================================================
# 1. CALENDAR
# =============================================================================
START = pd.Timestamp("2024-01-01")
T = 730
DATES = pd.date_range(START, periods=T)            # 2024-01-01 .. 2025-12-30
DOY = DATES.dayofyear.values
DOW = DATES.dayofweek.values                        # Mon=0
DOM_ = DATES.day.values
ARANGE_T = np.arange(T)


def didx(s):
    return int((pd.Timestamp(s) - START).days)


TRAIN_END = didx("2025-06-30")                      # inclusive
VAL_END = didx("2025-09-30")                        # inclusive
PERIODS = {"train": (28, TRAIN_END), "val": (TRAIN_END + 1, VAL_END), "test": (VAL_END + 1, T - 1)}


def split_of(i):
    return "train" if i <= TRAIN_END else ("val" if i <= VAL_END else "test")


# =============================================================================
# 2. CITIES  (all regional characteristics are SIMULATED ASSUMPTIONS)
# =============================================================================
CITY_NAMES = ["Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Chennai",
              "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Kochi"]
C = len(CITY_NAMES)
CITIES = [
    # id, name, state, region, tier, climate, scale, summer, winter, monsoon, notes
    (1, "Bengaluru", "Karnataka", "South", "Metro",
     "Moderate tropical highland: mild summer, mild winter, moderate monsoon", 1.35, 0.70, 0.35, 0.90,
     "Simulated: higher electronics/beauty affinity; strong coffee preference; Nandini dairy home market"),
    (2, "Mumbai", "Maharashtra", "West", "Metro",
     "Tropical coastal: hot humid summer, very heavy monsoon, negligible winter", 1.40, 1.00, 0.30, 1.30,
     "Simulated: fashion-forward; Ganesh Chaturthi hub; Navratri moderate"),
    (3, "Delhi NCR", "Delhi / Haryana / Uttar Pradesh", "North", "Metro",
     "Continental extremes: very hot summer, cold winter, moderate monsoon", 1.55, 1.20, 1.30, 0.70,
     "Simulated: largest volume; strong Diwali/Holi/Raksha Bandhan; heating demand in winter"),
    (4, "Hyderabad", "Telangana", "South", "Metro",
     "Semi-arid: hot summer, mild winter, moderate monsoon", 1.00, 1.15, 0.50, 0.70,
     "Simulated: strong Eid, Sankranti and Ganesh Chaturthi effects"),
    (5, "Chennai", "Tamil Nadu", "South", "Metro",
     "Hot humid coastal: hot summer, very mild winter (single simplified monsoon window)", 0.85, 1.15, 0.15, 0.80,
     "Simulated: strongest Pongal and Tamil New Year; filter-coffee preference; low heater demand"),
    (6, "Pune", "Maharashtra", "West", "Tier-1",
     "Moderate: warm summer, mild winter, moderate monsoon", 0.80, 0.90, 0.70, 1.00,
     "Simulated: Ganesh Chaturthi hub; student/IT population drives electronics"),
    (7, "Kolkata", "West Bengal", "East", "Metro",
     "Humid subtropical: hot humid summer, heavy monsoon, mild winter", 0.75, 1.00, 0.60, 1.20,
     "Simulated: Durga Puja is the dominant festival; strong sweets & mustard-oil preference; Christmas notable"),
    (8, "Ahmedabad", "Gujarat", "West", "Tier-1",
     "Hot arid: very hot summer, mild winter, light monsoon", 0.65, 1.25, 0.60, 0.60,
     "Simulated: Navratri/Garba and Uttarayan strong; snack/namkeen heavy"),
    (9, "Jaipur", "Rajasthan", "North-West", "Tier-2",
     "Hot semi-arid: very hot summer, cool winter, light monsoon", 0.40, 1.25, 1.20, 0.50,
     "Simulated: strong Diwali/Holi/Raksha Bandhan; ethnic-wear affinity"),
    (10, "Kochi", "Kerala", "South", "Tier-2",
     "Tropical wet: warm year-round, very heavy south-west monsoon", 0.35, 0.90, 0.10, 1.40,
     "Simulated: Onam is the dominant festival; strong Christmas; coconut-oil/spice preference"),
]
CITY_SCALE = np.array([c[6] for c in CITIES])
CITY_INT = {
    "summer": np.array([c[7] for c in CITIES]),
    "winter": np.array([c[8] for c in CITIES]),
    "monsoon": np.array([c[9] for c in CITIES]),
    "wedding": np.ones(C),
}
HOT_CITIES = [2, 8, 7, 3, 4, 6, 1]
COLD_CITIES = [2, 8, 5, 6]
FLOOD_CITIES = [4, 1, 9, 6, 0]


def _r(*v):
    return np.array(v, dtype=float)


#                      Blr  Mum  Del  Hyd  Chn  Pun  Kol  Ahm  Jai  Koc
DOM_CITY_AFF = {
    GROCERY: _r(1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00),
    ELECT:   _r(1.25, 1.05, 1.15, 1.10, 0.95, 1.05, 0.85, 0.90, 0.85, 0.95),
    FASHION: _r(1.10, 1.20, 1.15, 1.00, 0.95, 1.00, 1.00, 1.05, 1.10, 0.90),
    BEAUTY:  _r(1.10, 1.10, 1.10, 1.00, 1.00, 1.00, 1.05, 0.90, 0.90, 1.05),
    HOME:    _r(1.10, 1.00, 1.10, 1.00, 0.95, 1.10, 0.90, 1.05, 1.10, 0.90),
}

# =============================================================================
# 3. FESTIVALS, SALES, SEASONAL PROFILES  (simulation assumptions)
#    NOTE: festival dates are approximate best-knowledge dates; verify before
#    publishing. Several festivals vary by region/lunar calendar.
# =============================================================================
FESTIVALS = {
    "diwali":         dict(name="Diwali",                    lead=18, lag=4, dip=0.35, dates=["2024-10-31", "2025-10-20"]),
    "holi":           dict(name="Holi",                      lead=7,  lag=1, dip=0.0,  dates=["2024-03-25", "2025-03-14"]),
    "eid_fitr":       dict(name="Eid al-Fitr",               lead=10, lag=1, dip=0.0,  dates=["2024-04-11", "2025-03-31"]),
    "eid_adha":       dict(name="Eid al-Adha",               lead=5,  lag=1, dip=0.0,  dates=["2024-06-17", "2025-06-07"]),
    "christmas":      dict(name="Christmas",                 lead=12, lag=5, dip=0.0,  dates=["2024-12-25", "2025-12-25"]),
    "pongal":         dict(name="Pongal / Makar Sankranti",  lead=7,  lag=2, dip=0.0,  dates=["2024-01-15", "2025-01-14"]),
    "onam":           dict(name="Onam",                      lead=12, lag=2, dip=0.30, dates=["2024-09-15", "2025-09-05"]),
    "durga_puja":     dict(name="Durga Puja (Maha Ashtami)", lead=10, lag=4, dip=0.30, dates=["2024-10-11", "2025-09-30"]),
    "navratri":       dict(name="Navratri / Garba",          lead=7,  lag=2, dip=0.0,  dates=["2024-10-08", "2025-09-27"]),
    "ganesh":         dict(name="Ganesh Chaturthi",          lead=7,  lag=3, dip=0.0,  dates=["2024-09-07", "2025-08-27"]),
    "raksha_bandhan": dict(name="Raksha Bandhan",            lead=7,  lag=1, dip=0.0,  dates=["2024-08-19", "2025-08-09"]),
    "ugadi":          dict(name="Ugadi / Gudi Padwa",        lead=6,  lag=1, dip=0.0,  dates=["2024-04-09", "2025-03-30"]),
    "regional_ny":    dict(name="Regional New Year (Vishu / Puthandu / Pohela Boishakh)", lead=6, lag=1, dip=0.0, dates=["2024-04-14", "2025-04-14"]),
    "valentines":     dict(name="Valentine's Day",           lead=6,  lag=1, dip=0.0,  dates=["2024-02-14", "2025-02-14"]),
    "new_year_eve":   dict(name="New Year's Eve",            lead=6,  lag=1, dip=0.0,  dates=["2024-12-31", "2025-12-31"]),
}
#                         Blr  Mum  Del  Hyd  Chn  Pun  Kol  Ahm  Jai  Koc
FEST_CITY_W = {
    "diwali":         _r(.75, .95, 1.0, .80, .80, .90, .80, 1.0, 1.0, .50),
    "holi":           _r(.25, .50, 1.0, .30, .10, .40, .60, .60, 1.0, .05),
    "eid_fitr":       _r(.50, .70, .70, .90, .40, .40, .60, .40, .40, .60),
    "eid_adha":       _r(.40, .60, .60, .80, .30, .30, .50, .30, .30, .50),
    "christmas":      _r(.70, .60, .40, .40, .50, .50, .80, .15, .20, 1.0),
    "pongal":         _r(.50, .30, .30, .80, 1.0, .20, .30, .50, .50, .30),
    "onam":           _r(.25, .10, .08, .08, .20, .05, .02, .02, .02, 1.0),
    "durga_puja":     _r(.15, .25, .30, .15, .10, .20, 1.0, .10, .10, .05),
    "navratri":       _r(.40, .50, .40, .25, .25, .30, .20, 1.0, .50, .10),
    "ganesh":         _r(.50, 1.0, .20, .70, .20, 1.0, .10, .20, .10, .05),
    "raksha_bandhan": _r(.40, .70, .90, .50, .20, .60, .50, .80, .90, .15),
    "ugadi":          _r(.60, .50, .10, .60, .10, .60, .00, .10, .10, .10),
    "regional_ny":    _r(.00, .00, .00, .00, 1.0, .00, 1.0, .00, .00, 1.0),
    "valentines":     _r(.60, .60, .60, .50, .50, .50, .50, .30, .30, .40),
    "new_year_eve":   _r(.70, .80, .70, .70, .60, .70, .60, .50, .40, .60),
}
FEST_KEYS = list(FESTIVALS)

# peak relative uplift per domain at festival peak, before city weight & product jitter
DOM_FEST = {
    GROCERY: dict(diwali=.30, holi=.25, eid_fitr=.25, eid_adha=.12, christmas=.18, pongal=.30, onam=.35, durga_puja=.22, navratri=.15, ganesh=.15, raksha_bandhan=.15, ugadi=.18, regional_ny=.15, valentines=.04, new_year_eve=.15),
    ELECT:   dict(diwali=.55, holi=.02, eid_fitr=.12, eid_adha=.04, christmas=.22, pongal=.12, onam=.45, durga_puja=.25, navratri=.15, ganesh=.12, raksha_bandhan=.15, ugadi=.10, regional_ny=.08, valentines=.08, new_year_eve=.15),
    FASHION: dict(diwali=.70, holi=.15, eid_fitr=.55, eid_adha=.15, christmas=.30, pongal=.30, onam=.55, durga_puja=.60, navratri=.45, ganesh=.15, raksha_bandhan=.25, ugadi=.25, regional_ny=.25, valentines=.15, new_year_eve=.20),
    BEAUTY:  dict(diwali=.40, holi=.20, eid_fitr=.35, eid_adha=.10, christmas=.25, pongal=.15, onam=.20, durga_puja=.35, navratri=.25, ganesh=.10, raksha_bandhan=.35, ugadi=.12, regional_ny=.12, valentines=.30, new_year_eve=.20),
    HOME:    dict(diwali=.55, holi=.05, eid_fitr=.12, eid_adha=.04, christmas=.15, pongal=.20, onam=.30, durga_puja=.20, navratri=.12, ganesh=.25, raksha_bandhan=.08, ugadi=.10, regional_ny=.10, valentines=.03, new_year_eve=.08),
}
SUB_FEST = {
    "Indian Sweets": dict(diwali=3.0, raksha_bandhan=2.5, holi=2.0, eid_fitr=1.5, ganesh=2.0, durga_puja=1.5, navratri=1.5),
    "Dry Fruits": dict(diwali=3.0, eid_fitr=2.5, christmas=1.5, holi=1.2, raksha_bandhan=1.5, pongal=1.2),
    "Chocolates": dict(diwali=1.8, raksha_bandhan=2.4, christmas=2.2, valentines=7.0, holi=0.8, new_year_eve=1.5),
    "Namkeen & Chips": dict(holi=1.5, diwali=1.4, new_year_eve=2.0),
    "Soft Drinks": dict(holi=1.5, new_year_eve=2.0, eid_fitr=1.2),
    "Edible Oil": dict(pongal=1.4, diwali=1.5, onam=1.2),
    "Rice": dict(pongal=1.4, onam=1.5, eid_fitr=1.4),
    "Salt, Sugar & Jaggery": dict(pongal=2.2, diwali=1.2, ugadi=1.5),
    "Dal & Pulses": dict(pongal=1.2),
    "Butter & Ghee": dict(diwali=1.6, pongal=1.6, onam=1.4),
    "Milk": dict(diwali=0.7, pongal=0.8),
    "Women's Ethnic Wear": dict(diwali=1.4, eid_fitr=1.3, durga_puja=1.4, navratri=1.5, onam=1.5, raksha_bandhan=1.3, pongal=1.2, ugadi=1.3, regional_ny=1.3),
    "Men's Ethnic Wear": dict(diwali=1.4, eid_fitr=1.4, durga_puja=1.3, navratri=1.4, onam=1.5),
    "Sports Shoes": dict(diwali=0.7, onam=0.6, durga_puja=0.7, eid_fitr=0.5),
    "Innerwear": dict(diwali=0.5, durga_puja=0.5, onam=0.5),
    "Smartphones": dict(diwali=1.3, onam=1.1, christmas=1.2),
    "Televisions": dict(diwali=1.4, onam=1.5, ganesh=1.2),
    "Earbuds": dict(diwali=1.1, raksha_bandhan=1.5, valentines=2.0, christmas=1.3),
    "Smartwatches & Bands": dict(valentines=2.5, raksha_bandhan=1.6, christmas=1.4, diwali=1.2),
    "Speakers": dict(ganesh=1.5, christmas=1.3, new_year_eve=2.0),
    "ACs": dict(diwali=0.5, onam=0.6),
    "Lighting": dict(diwali=3.0, christmas=2.0, ganesh=1.5),
    "Cookware": dict(diwali=1.8, pongal=1.4, onam=1.3),
    "Dinnerware": dict(diwali=1.6, onam=1.3),
    "Kitchen Appliances": dict(diwali=1.5),
    "Bedding & Furnishing": dict(diwali=1.3),
    "Deodorants & Fragrance": dict(valentines=2.5, eid_fitr=2.0, raksha_bandhan=1.3, diwali=1.2),
    "Makeup": dict(valentines=1.8, diwali=1.3, eid_fitr=1.3, durga_puja=1.3, navratri=1.3, new_year_eve=1.5),
    "Watches": dict(diwali=1.3, valentines=1.5, raksha_bandhan=1.3, christmas=1.2),
    "Sunglasses & Wallets": dict(valentines=1.5),
}


def submult(sub, fk):
    return SUB_FEST.get(sub, {}).get(fk, 1.0)


def circ_gauss(center, sigma):
    d = np.abs(DOY - center)
    d = np.minimum(d, 365 - d)
    return np.exp(-0.5 * (d / sigma) ** 2)


PROFILES = {
    "summer": circ_gauss(125, 45),                       # peaks ~5 May
    "winter": circ_gauss(5, 40),                         # peaks ~5 Jan (wraps Dec)
    "monsoon": circ_gauss(215, 40),                      # peaks ~3 Aug
    "wedding": np.maximum(circ_gauss(330, 22), circ_gauss(40, 22)),   # late Nov + Feb
}

SUB_SEASON = {
    "Soft Drinks": [("summer", .55)], "Juices": [("summer", .45)], "Water": [("summer", .40)],
    "Ice Cream": [("summer", .9), ("winter", -.25)], "Energy Drinks": [("summer", .3)],
    "Tea": [("winter", .25), ("monsoon", .12)], "Coffee": [("winter", .18), ("monsoon", .10)],
    "Mosquito Repellent": [("monsoon", 1.1)], "Curd & Yogurt": [("summer", .25)],
    "Butter & Ghee": [("winter", .20)], "Dry Fruits": [("winter", .25)],
    "Noodles & Pasta": [("monsoon", .25), ("winter", .10)], "Ready to Cook": [("monsoon", .15)],
    "Namkeen & Chips": [("monsoon", .12)], "Biscuits": [("monsoon", .10), ("winter", .08)],
    "Chocolates": [("summer", -.15), ("winter", .25)], "Detergent": [("monsoon", .08)],
    "Cleaners": [("monsoon", .15)],
    "ACs": [("summer", 2.2), ("winter", -.75)],
    "Women's Ethnic Wear": [("wedding", .35)], "Men's Ethnic Wear": [("wedding", .35)],
    "Women's Western Wear": [("summer", .2)], "Casual Footwear & Sandals": [("monsoon", .3), ("summer", .15)],
    "Deodorants & Fragrance": [("summer", .3), ("wedding", .2)], "Haircare": [("monsoon", .10)],
    "Fans & Cooling": [("summer", 2.0), ("winter", -.6)], "Cookware": [("wedding", .1)],
    "Bedding & Furnishing": [("winter", .3), ("wedding", .2)], "Kitchen Appliances": [("wedding", .1)],
    "Makeup": [("wedding", .2)], "Watches": [("wedding", .1)],
    "Heating & Water Heaters": [("winter", 2.5), ("summer", -.8)],
}


def season_spec(sub, name):
    n = name.lower()
    if sub == "Health Drinks":
        return [("summer", 1.3)] if ("glucon" in n or "tang" in n) else [("winter", .12)]
    if sub == "Men's Topwear":
        return [("winter", 1.8)] if any(k in n for k in ("jacket", "hoodie", "sweatshirt")) else [("summer", .25)]
    if sub == "Skincare":
        if "sunscreen" in n or "sun expert" in n:
            return [("summer", 1.0), ("winter", -.15)]
        return [("winter", .6)] if "cold cream" in n else [("winter", .2)]
    if sub == "Sunglasses & Wallets":
        return [("summer", .35)] if "sunglass" in n else []
    if sub == "Bath & Body":
        return [("winter", .9)] if "lotion" in n else [("summer", .1)]
    if sub == "Storage & Bottles":
        return [("summer", .3)] if ("bottle" in n or "flask" in n) else []
    return SUB_SEASON.get(sub, [])


SALES = [
    ("Simulated Republic Day Sale", "2024-01-19", "2024-01-26"), ("Simulated Republic Day Sale", "2025-01-17", "2025-01-26"),
    ("Simulated Summer Sale", "2024-05-05", "2024-05-12"), ("Simulated Summer Sale", "2025-05-04", "2025-05-11"),
    ("Simulated Monsoon Sale", "2024-07-12", "2024-07-19"), ("Simulated Monsoon Sale", "2025-07-11", "2025-07-18"),
    ("Simulated Independence Day Sale", "2024-08-09", "2024-08-15"), ("Simulated Independence Day Sale", "2025-08-08", "2025-08-15"),
    ("Simulated Festive Mega Sale", "2024-09-27", "2024-10-06"), ("Simulated Festive Mega Sale", "2025-09-23", "2025-10-02"),
    ("Simulated Diwali Dhamaka Sale", "2024-10-24", "2024-11-02"), ("Simulated Diwali Dhamaka Sale", "2025-10-13", "2025-10-21"),
    ("Simulated Black Friday Sale", "2024-11-29", "2024-12-01"), ("Simulated Black Friday Sale", "2025-11-28", "2025-11-30"),
    ("Simulated Year-End Sale", "2024-12-20", "2024-12-31"), ("Simulated Year-End Sale", "2025-12-19", "2025-12-30"),
]


def fest_shape(peak_idx, lead, lag, dip):
    s = np.zeros(T)
    t = ARANGE_T - peak_idx
    pre = (t < 0) & (t >= -lead)
    s[pre] = (1 + t[pre] / lead) ** 2
    post = (t >= 0) & (t <= lag * 2)
    s[post] = np.exp(-t[post] / max(lag / 1.5, 0.5))
    if dip > 0:
        d = (t > lag * 2) & (t <= lag * 2 + 6)
        s[d] = -dip
    return s


FEST_INST = []
for _k, _f in FESTIVALS.items():
    for _d in _f["dates"]:
        _pk = didx(_d)
        FEST_INST.append(dict(key=_k, name=f"{_f['name']} {_d[:4]}", peak_idx=_pk, lead=_f["lead"], lag=_f["lag"],
                              shape=fest_shape(_pk, _f["lead"], _f["lag"], _f["dip"])))
FEST_SHAPES = defaultdict(list)
for _i in FEST_INST:
    FEST_SHAPES[_i["key"]].append(_i["shape"])

# =============================================================================
# 4. DOMAIN-LEVEL PARAMETERS
# =============================================================================
DOM = {
    GROCERY: dict(med=28, pref=100, pexp=.35, wk=[.95, .93, .95, .98, 1.05, 1.12, 1.02], pay=.06, nb=25, g=(.05, .04),
                  R=[1, 2, 3], L=[1, 2], el=(.9, 1.6), reg=(.03, .12), sale=(.05, .15), sale_p=.35, promo_rate=10,
                  vis=(.03, .15), disc_shock=(.20, .35), new_p=.05, price_chg=(1.03, 1.08)),
    ELECT:   dict(med=3.5, pref=8000, pexp=.45, wk=[.95, .95, .97, 1.0, 1.05, 1.08, 1.0], pay=.07, nb=8, g=(.06, .10),
                  R=[3, 7], L=[3, 5, 7], el=(1.4, 2.6), reg=(.05, .18), sale=(.08, .25), sale_p=.70, promo_rate=5,
                  vis=(.05, .25), disc_shock=(.15, .30), new_p=.20, price_chg=(.85, .98)),
    FASHION: dict(med=6, pref=1500, pexp=.40, wk=[.90, .88, .90, .95, 1.05, 1.20, 1.12], pay=.05, nb=10, g=(.07, .08),
                  R=[7], L=[4, 7], el=(1.8, 2.8), reg=(.15, .40), sale=(.25, .55), sale_p=.85, promo_rate=8,
                  vis=(.10, .30), disc_shock=(.40, .60), new_p=.10, price_chg=(.97, 1.06)),
    BEAUTY:  dict(med=8, pref=300, pexp=.40, wk=[.97, .95, .97, 1.0, 1.05, 1.07, 1.0], pay=.04, nb=15, g=(.12, .08),
                  R=[3, 7], L=[2, 4], el=(1.2, 2.0), reg=(.10, .30), sale=(.15, .35), sale_p=.60, promo_rate=8,
                  vis=(.05, .25), disc_shock=(.25, .45), new_p=.12, price_chg=(1.0, 1.06)),
    HOME:    dict(med=2.5, pref=2000, pexp=.40, wk=[.95, .95, .97, 1.0, 1.05, 1.10, .98], pay=.05, nb=8, g=(.06, .07),
                  R=[7], L=[3, 5], el=(1.3, 2.2), reg=(.10, .30), sale=(.15, .40), sale_p=.60, promo_rate=6,
                  vis=(.05, .20), disc_shock=(.25, .45), new_p=.08, price_chg=(.97, 1.05)),
}
STAPLE_SUBS = {"Milk", "Butter & Ghee", "Paneer", "Curd & Yogurt", "Atta", "Rice", "Dal & Pulses",
               "Edible Oil", "Salt, Sugar & Jaggery", "Water"}
SUB_VOL = {"Milk": 3.0, "Water": 2.5, "Biscuits": 1.6, "Salt, Sugar & Jaggery": 1.5, "Soft Drinks": 1.6,
           "Noodles & Pasta": 1.4, "Namkeen & Chips": 1.4, "Atta": .9, "Dry Fruits": .6, "Indian Sweets": .6,
           "Energy Drinks": .6, "Coffee": .7, "Cheese": .8, "Paneer": .9}

# simulated regional preference multipliers (Blr, Mum, Del, Hyd, Chn, Pun, Kol, Ahm, Jai, Koc)
BRAND_REGION = {
    "Eastern": _r(1.2, .3, .3, .4, .8, .3, .2, .1, .1, 3.5),
    "Aachi": _r(1.6, .3, .2, .6, 3.2, .2, .1, .1, .1, 1.4),
    "Nandini": _r(4.0, .1, .05, .2, .2, .1, .05, .05, .05, .3),
    "Mother Dairy": _r(.05, .2, 3.5, .05, .05, .1, .3, .1, .8, .02),
    "Amul": _r(.9, 1.3, 1.1, .8, .6, 1.2, .9, 1.8, 1.2, .5),
    "Wagh Bakri": _r(.2, 1.6, .4, .3, .1, 1.8, .2, 2.5, .9, .05),
    "Balaji": _r(.15, 1.3, .3, .2, .1, 1.2, .1, 3.0, .8, .05),
    "Haldiram's": _r(.8, 1.2, 1.5, .7, .5, 1.0, 1.4, 1.1, 1.3, .4),
    "Bikaji": _r(.4, .8, 1.8, .3, .2, .5, 1.2, 1.2, 2.2, .2),
    "KLF Coconad": _r(.3, .1, .05, .1, .8, .05, .05, .02, .02, 4.0),
    "Gemini": _r(.6, .05, .02, 2.5, 3.0, .05, .02, .02, .02, .5),
    "Dhara": _r(.05, .4, 2.0, .05, .05, .2, 1.2, .8, 1.5, .02),
    "Parachute": _r(1.3, .9, .7, 1.1, 2.0, .8, .8, .6, .5, 3.0),
    "MDH": _r(.4, .9, 1.8, .5, .3, .7, .8, 1.0, 1.6, .2),
    "Everest": _r(.6, 1.2, 1.5, .6, .4, 1.0, .8, 1.0, 1.3, .4),
    "Badshah": _r(.2, 2.0, .6, .3, .1, 2.0, .1, .8, .4, .05),
    "Bru": _r(1.8, .8, .7, 1.4, 1.6, .8, .5, .5, .4, 1.4),
    "Vadilal": _r(.1, .7, .8, .1, .05, .3, .2, 3.0, .9, .05),
    "Havmor": _r(.2, 1.0, .6, .2, .1, .6, .3, 3.0, .6, .1),
    "Biba": _r(.7, 1.1, 1.8, .6, .4, .9, .8, 1.1, 1.5, .3),
    "Nalli": _r(1.5, .3, .2, 1.5, 3.0, .2, .1, .05, .05, 1.0),
    "Wakefit": _r(3.0, 1.0, 1.2, 1.5, 1.0, 1.0, .5, .4, .4, .5),
}
SUB_REGION = {
    "Atta": _r(.45, 1.3, 1.7, .5, .3, 1.3, .8, 1.6, 1.8, .2),
    "Rice": _r(1.3, .8, .8, 1.5, 1.6, .8, 1.5, .5, .5, 1.7),
    "Coffee": _r(1.7, .8, .7, 1.3, 1.6, .8, .5, .4, .4, 1.3),
    "Tea": _r(.8, 1.0, 1.1, .8, .8, 1.0, 1.5, 1.5, 1.2, .7),
    "Women's Ethnic Wear": _r(.9, 1.0, 1.2, .9, .9, 1.0, 1.1, 1.2, 1.3, .9),
}


def region_vec(p):
    v = np.ones(C)
    v = v * BRAND_REGION.get(p["brand"], 1.0)
    v = v * SUB_REGION.get(p["subcategory"], 1.0)
    n = p["product_name"].lower()
    if "mustard" in n:
        v = v * _r(.1, .3, 1.6, .1, .05, .2, 3.0, .4, 1.4, .05)
    if "mishti doi" in n:
        v = v * _r(.1, .1, .4, .05, .1, .05, 6.0, .05, .05, .05)
    if "sambar" in n:
        v = v * _r(1.5, .3, .2, 1.0, 1.8, .3, .1, .1, .1, 1.5)
    return np.clip(v, 0.12, None)


# =============================================================================
# 5. PER-PRODUCT PARAMETERS
# =============================================================================
def make_params(p, seed):
    rng = np.random.default_rng([seed, 10_000 + p["product_id"]])
    dom, sub, name, price = p["domain"], p["subcategory"], p["product_name"], p["base_price"]
    d = DOM[dom]
    base_nat = d["med"] * SUB_VOL.get(sub, 1.0) * rng.lognormal(0, .75) * (d["pref"] / price) ** d["pexp"]
    base_nat = float(np.clip(base_nat, 0.8, 500))
    base_c = base_nat * CITY_SCALE * DOM_CITY_AFF[dom] * region_vec(p) * rng.lognormal(0, .12, C)

    if p["launch_override"]:
        li = didx(p["launch_override"])
    elif rng.random() < d["new_p"]:
        li = int(rng.integers(30, 600))
    else:
        li = -int(rng.integers(30, 1800))
    new = li > 0
    city_off = np.zeros(C, dtype=int)
    if new:
        city_off = np.where(np.arange(C) < 4, 0, rng.integers(0, 29, C)).astype(int)
    hype = float(rng.uniform(.3, 1.0) if dom == ELECT else rng.uniform(.15, .5))

    wk = np.array(d["wk"]) * (1 + rng.normal(0, .03, 7))
    wk = wk / wk.mean()
    el_lo, el_hi = (.4, .9) if (dom == GROCERY and sub in STAPLE_SUBS) else d["el"]
    elasticity = float(rng.uniform(el_lo, el_hi))
    vis = float(rng.uniform(*d["vis"]))
    g = float(rng.normal(*d["g"]))
    pay = float(d["pay"] * rng.uniform(.5, 1.5))
    fest_strength = {fk: float(DOM_FEST[dom][fk] * submult(sub, fk) * rng.uniform(.75, 1.3)) for fk in FEST_KEYS}

    nchg = int(rng.poisson(1.0))
    price_changes = sorted((int(rng.integers(30, T - 30)), float(rng.uniform(*d["price_chg"]))) for _ in range(nchg))

    R = rng.choice(d["R"], C).astype(int)
    L = rng.choice(d["L"], C).astype(int)
    safety = rng.uniform(.15, .55, C)
    off = np.array([int(rng.integers(0, r)) for r in R])

    return dict(
        idx=p["product_id"] - 1, product_id=p["product_id"], domain=dom, subcategory=sub,
        base_nat=base_nat, base_c=base_c, vol=float(base_c.mean()), launch_idx=li, new=new, city_off=city_off,
        hype=hype, week=wk, elasticity=elasticity, vis=vis, g=g, pay=pay, fest_strength=fest_strength,
        season=season_spec(sub, name), price_changes=price_changes, nb_r=d["nb"],
        R=R, L=L, safety=safety, off=off, established=(li <= 0), base_price=price,
    )


# =============================================================================
# 6. EVENTS (labelled demand shocks + supply disruptions)
# =============================================================================
SHOCK_TYPES = ["none", "sudden_spike", "sudden_drop", "festival_spike", "promo_spike", "regional_spike",
               "regional_drop", "persistent_up", "persistent_down", "gradual_ramp"]
SHOCK_CODE = {k: i for i, k in enumerate(SHOCK_TYPES)}

FSPIKE_FESTIVALS = ["diwali", "durga_puja", "onam", "christmas", "pongal", "eid_fitr", "raksha_bandhan",
                    "navratri", "ganesh"]


def shp_viral(d):
    return .25 + .75 * np.exp(-np.arange(d) / (d / 3))


def shp_plateau(d):
    s = np.ones(d)
    if d > 2:
        s[0] = s[-1] = .8
    return s


def shp_step_recover(d):
    k = np.arange(d)
    cut = .6 * d
    return np.where(k < cut, 1.0, np.maximum(.25, 1 - .75 * (k - cut) / (d - cut + 1e-9)))


def shp_persistent(d):
    k = np.arange(d)
    return np.maximum(.5, np.minimum(np.minimum(1, (k + 1) / 4), np.minimum(1, (d - k) / 7)))


def shp_ramp(d):
    return np.maximum(.15, (np.arange(d) + 1) / d)


def gen_events(P, seed):
    rng = np.random.default_rng([seed, 999])
    est = np.array([q["idx"] for q in P if q["established"] and q["vol"] >= 2.0])
    est_by_sub = defaultdict(list)
    est_by_dom = defaultdict(list)
    for q in P:
        if q["established"]:
            est_by_sub[q["subcategory"]].append(q["idx"])
            est_by_dom[q["domain"]].append(q["idx"])
    events = []

    def alloc(n, fr=(.62, .14, .24)):
        a, b = int(round(n * fr[0])), int(round(n * fr[1]))
        lst = ["train"] * a + ["val"] * b + ["test"] * (n - a - b)
        rng.shuffle(lst)
        return lst

    def sample_start(per, dur):
        lo, hi = PERIODS[per]
        hi = min(hi, T - dur)
        return int(rng.integers(lo, max(lo, hi) + 1))

    def pick_cities(p_all=.6):
        if rng.random() < p_all:
            return list(range(C))
        return sorted(rng.choice(C, int(rng.integers(3, 7)), replace=False).tolist())

    def add(kind, stype, products, cities, st, dur, m, shape, scope, cause, **kw):
        en = min(st + dur - 1, T - 1)
        dur = en - st + 1
        mags = m * rng.uniform(.75, 1.25, len(cities))
        events.append(dict(kind=kind, shock_type=stype, products=list(products), cities=list(cities), start=st,
                           end=en, dur=dur, m=float(m), mags=mags, shape=np.asarray(shape)[:dur], scope=scope,
                           cause=cause, **kw))

    pick = lambda: int(rng.choice(est))

    for per in alloc(100):  # sudden spikes (viral)
        dur = int(rng.integers(5, 17))
        add("shock", "sudden_spike", [pick()], pick_cities(.6), sample_start(per, dur), dur, rng.uniform(.8, 2.8),
            shp_viral(dur), "product", "Viral / social-media driven surge")
    for per in alloc(70):  # sudden drops
        dur = int(rng.integers(7, 26))
        add("shock", "sudden_drop", [pick()], pick_cities(.5), sample_start(per, dur), dur, -rng.uniform(.35, .75),
            shp_step_recover(dur), "product", "Competitor launch / negative publicity")
    for per in alloc(150):  # regional spikes (product x single city)
        dur = int(rng.integers(4, 15))
        shape = shp_viral(dur) if rng.random() < .5 else shp_plateau(dur)
        add("shock", "regional_spike", [pick()], [int(rng.integers(0, C))], sample_start(per, dur), dur,
            rng.uniform(.6, 2.0), shape, "product_city", "Local demand surge (influencer / local campaign)")
    for per in alloc(100):  # regional drops
        dur = int(rng.integers(5, 19))
        add("shock", "regional_drop", [pick()], [int(rng.integers(0, C))], sample_start(per, dur), dur,
            -rng.uniform(.35, .70), shp_step_recover(dur), "product_city", "Local disruption / competitor action")

    # city x subcategory/domain shocks (weather, disruptions, panic buying)
    def city_cat(n, cause_name, subs, cities, windows, mrange, stype, shape_fn, durr, scope_domain=None, periods=None):
        for i in range(n):
            dur = int(rng.integers(*durr))
            if windows is not None:
                lo, hi = windows[int(rng.integers(0, len(windows)))]
                st = int(rng.integers(lo, max(lo, min(hi, T - dur)) + 1))
            else:
                st = sample_start(periods[i], dur)
            if scope_domain is not None:
                dom = scope_domain[int(rng.integers(0, len(scope_domain)))]
                prods = est_by_dom[dom]
                sc, subname = "city_domain", dom
            else:
                prods = [i2 for s in subs for i2 in est_by_sub[s]]
                sc, subname = "city_subcategory", "|".join(subs)
            c = int(cities[int(rng.integers(0, len(cities)))])
            m = rng.uniform(*mrange) * (1 if mrange[0] > 0 else -1) if False else None
            lo_m, hi_m = mrange
            mm = rng.uniform(min(abs(lo_m), abs(hi_m)), max(abs(lo_m), abs(hi_m))) * (1 if lo_m > 0 else -1)
            add("shock", stype, prods, [c], st, dur, mm, shape_fn(dur), sc, cause_name, label_scope=subname)

    city_cat(16, "Heatwave-driven cooling/beverage surge",
             ["Soft Drinks", "Juices", "Water", "Ice Cream", "Energy Drinks", "Fans & Cooling", "ACs"], HOT_CITIES,
             [(didx("2024-04-01"), didx("2024-06-15")), (didx("2025-04-01"), didx("2025-06-15"))],
             (.4, .9), "regional_spike", shp_plateau, (4, 10))
    city_cat(8, "Cold-snap heating/hot-beverage surge", ["Heating & Water Heaters", "Tea", "Coffee"], COLD_CITIES,
             [(didx("2024-12-10"), didx("2025-02-05"))] * 5 + [(didx("2025-12-08"), didx("2025-12-25"))] * 3,
             (.5, 1.2), "regional_spike", shp_plateau, (4, 9))
    city_cat(8, "City-wide disruption (flood / strike) dampening discretionary demand", None, FLOOD_CITIES, None,
             (-.6, -.35), "regional_drop", shp_step_recover, (3, 9), scope_domain=[FASHION, ELECT, HOME],
             periods=alloc(8))
    city_cat(8, "Panic buying of staples ahead of disruption",
             ["Atta", "Rice", "Dal & Pulses", "Edible Oil", "Salt, Sugar & Jaggery", "Milk"], list(range(C)), None,
             (.5, 1.0), "regional_spike", shp_viral, (2, 5), periods=alloc(8))

    # festival-amplified product spikes (excess over normal festival seasonality)
    for inst in FEST_INST:
        k = inst["key"]
        if k not in FSPIKE_FESTIVALS:
            continue
        s = inst["shape"]
        idxs = np.nonzero(s >= .25)[0]
        if len(idxs) == 0 or idxs[0] < 28:
            continue
        st, en = int(idxs[0]), int(idxs[-1])
        wc = FEST_CITY_W[k]
        cities = [c for c in range(C) if wc[c] >= .5] or list(np.argsort(-wc)[:2])
        w = np.array([DOM_FEST[P[i]["domain"]][k] * submult(P[i]["subcategory"], k) for i in est])
        kk = min(30, max(15, int(.08 * len(est))))
        chosen = rng.choice(est, size=kk, replace=False, p=w / w.sum())
        for pi in chosen:
            m = float(rng.uniform(.4, 1.2))
            mags = np.array([m * (.5 + .5 * wc[c]) * rng.uniform(.85, 1.15) for c in cities])
            events.append(dict(kind="shock", shock_type="festival_spike", products=[int(pi)], cities=list(cities),
                               start=st, end=en, dur=en - st + 1, m=m, mags=mags, shape=s[st:en + 1], scope="product",
                               cause=f"Excess festival surge above normal seasonality ({inst['name']})",
                               festival=inst["name"]))

    for per in alloc(220):  # promo spikes
        pi = pick()
        dur = int(rng.integers(2, 8))
        disc = float(rng.uniform(*DOM[P[pi]["domain"]]["disc_shock"]))
        add("shock", "promo_spike", [pi], pick_cities(.7), sample_start(per, dur), dur, rng.uniform(.4, 1.2),
            shp_plateau(dur), "product", "Flash promotion: deep discount plus extra visibility lift",
            discount=round(disc, 2))
    for per in alloc(40):
        dur = int(rng.integers(28, 85))
        add("shock", "persistent_up", [pick()], pick_cities(.5), sample_start(per, dur), dur, rng.uniform(.2, .6),
            shp_persistent(dur), "product", "Sustained demand lift (trend / reformulation / competitor exit)")
    for per in alloc(35):
        dur = int(rng.integers(28, 85))
        add("shock", "persistent_down", [pick()], pick_cities(.5), sample_start(per, dur), dur, -rng.uniform(.2, .5),
            shp_persistent(dur), "product", "Sustained demand decline (competitor / quality issue)")
    for _ in range(30):  # held-out pattern: test period only
        dur = int(rng.integers(14, 29))
        add("shock", "gradual_ramp", [pick()], pick_cities(.5), sample_start("test", dur), dur,
            rng.uniform(.5, 1.2), shp_ramp(dur), "product",
            "UNSEEN PATTERN (test only): slow linear ramp-up then abrupt reversion", unseen=True)

    for per in alloc(120):  # supply disruptions (NOT demand shocks)
        dur = int(rng.integers(5, 15))
        cities = sorted(rng.choice(C, int(rng.integers(1, 6)), replace=False).tolist())
        add("supply", "supply_disruption", [pick()], cities, sample_start(per, dur), dur, 0.0, np.ones(dur),
            "product", "Supply disruption: shipments held, stock unavailable (demand unaffected)")
    return events


# =============================================================================
# 7. PER-PRODUCT SIMULATION
# =============================================================================
def ar1(eps, phi):
    out = np.empty_like(eps)
    out[..., 0] = eps[..., 0]
    for i in range(1, eps.shape[-1]):
        out[..., i] = phi * out[..., i - 1] + eps[..., i]
    return out


def simulate_product(q, evs, seed):
    rng = np.random.default_rng([seed, 20_000 + q["product_id"]])
    d = DOM[q["domain"]]
    # --- availability / launch
    start = (np.maximum(q["launch_idx"], 0) + q["city_off"]) if q["new"] else np.zeros(C, dtype=int)
    avail = ARANGE_T[None, :] >= start[:, None]
    age = np.clip(ARANGE_T[None, :] - start[:, None], 0, None)
    launch = (1 - .6 * np.exp(-age / 18.0)) * (1 + q["hype"] * np.exp(-age / 25.0)) if q["new"] else 1.0
    # --- deterministic demand components
    wk = q["week"][DOW]
    pay = 1 + q["pay"] * (DOM_ <= 5)
    seas = np.ones((C, T))
    for prof, amp in q["season"]:
        seas += amp * CITY_INT[prof][:, None] * PROFILES[prof][None, :]
    seas = np.clip(seas, .25, None)
    fest = np.ones((C, T))
    for fk, S in q["fest_strength"].items():
        for sh in FEST_SHAPES[fk]:
            fest *= 1 + S * FEST_CITY_W[fk][:, None] * sh[None, :]
    fest = np.clip(fest, .3, None)
    trend = np.exp(q["g"] * ARANGE_T / 365.0)
    # --- price path & discounts
    path = np.ones(T)
    for dd, f in q["price_changes"]:
        path[dd:] *= f
    list_price = np.round(q["base_price"] * path)
    disc = np.zeros((C, T))
    for _ in range(int(rng.poisson(d["promo_rate"] * T / 365))):
        dur = int(rng.integers(3, 11))
        s0 = int(rng.integers(0, T - dur))
        depth = float(rng.uniform(*d["reg"]))
        cs = list(range(C)) if rng.random() < .8 else sorted(rng.choice(C, int(rng.integers(2, 5)), replace=False))
        disc[cs, s0:s0 + dur] = np.maximum(disc[cs, s0:s0 + dur], depth)
    for _, s0, e0 in SALES:
        if rng.random() < d["sale_p"]:
            depth = float(rng.uniform(*d["sale"]))
            a, b = didx(s0), didx(e0)
            disc[:, a:b + 1] = np.maximum(disc[:, a:b + 1], depth)
    # --- injected events
    mult = np.ones((C, T))
    best = np.zeros((C, T))
    flag = np.zeros((C, T), dtype=bool)
    code = np.zeros((C, T), dtype=np.int8)
    eid = np.full((C, T), -1, dtype=np.int32)
    disr = np.zeros((C, T), dtype=bool)
    for e in evs:
        sl = slice(e["start"], e["end"] + 1)
        for c, m in zip(e["cities"], e["mags"]):
            if e["kind"] == "supply":
                disr[c, sl] = True
                continue
            if "discount" in e:
                disc[c, sl] = np.maximum(disc[c, sl], e["discount"])
            eff = 1 + m * e["shape"]
            mult[c, sl] *= eff
            la = np.abs(np.log(eff))
            better = la > best[c, sl]
            best[c, sl] = np.where(better, la, best[c, sl])
            code[c, sl] = np.where(better, SHOCK_CODE[e["shock_type"]], code[c, sl])
            eid[c, sl] = np.where(better, e["id"], eid[c, sl])
            flag[c, sl] = True
    selling = np.round(list_price[None, :] * (1 - disc))
    disc_eff = 1 - selling / list_price[None, :]
    pf = ((1 - disc_eff) ** (-q["elasticity"]) * (list_price / q["base_price"])[None, :] ** (-.5 * q["elasticity"]) *
          (1 + q["vis"] * np.clip(disc_eff / .12, 0, 1)))
    pf = np.clip(pf, .05, 8.0)
    # --- noise (AR(1) city-level + AR(1) product-level) and unlabelled benign blips
    z = ar1(rng.normal(0, .056, (C, T)), .6)
    zp = ar1(rng.normal(0, .04 * math.sqrt(1 - .49), T), .7)
    noise = np.exp(z + zp[None, :])
    blip = np.ones((C, T))
    for _ in range(int(rng.poisson(.002 * C * T))):
        c = int(rng.integers(0, C))
        s0 = int(rng.integers(0, T - 3))
        dur = 1 if rng.random() < .6 else int(rng.integers(2, 4))
        blip[c, s0:s0 + dur] *= 1 + rng.choice([-1, 1]) * rng.uniform(.15, .35)
    # --- mean demand
    base_c = q["base_c"][:, None]
    det = base_c * wk[None, :] * pay[None, :] * seas * fest * trend[None, :] * launch * pf
    mu = det * noise * mult * blip
    det = np.where(avail, det, 0.0)
    mu = np.where(avail, mu, 0.0)
    r = q["nb_r"]
    demand = rng.negative_binomial(r, r / (r + np.maximum(mu, 1e-9))).astype(np.int32)
    demand = np.where(avail, demand, 0)
    return dict(demand=demand, det=det, avail=avail, disr=disr, selling=selling.astype(np.float32),
                disc_pct=np.round(disc_eff * 100, 1).astype(np.float32), flag=flag, code=code, eid=eid,
                list_price=list_price)


# =============================================================================
# 8. INVENTORY / STOCKOUT SIMULATION  (periodic-review, order-up-to policy)
# =============================================================================
BETA = 0.7          # retailer knowledge of planned seasonality/promos
ALPHA = 0.07        # EMA smoothing of observed (censored) sales
MIN_STOCK = 2.0


def simulate_inventory(demand, det, avail, disr, R, L, safety, off):
    T_, N = demand.shape
    S = int(L.max()) + 2
    buf = np.zeros((S, N))
    pipeline = np.zeros(N)
    held = np.zeros(N)
    inv = np.zeros(N)
    ema_s = np.zeros(N)
    ema_d = np.zeros(N)
    cs = np.vstack([np.zeros((1, N)), np.cumsum(det, axis=0)])
    H = (R + L).astype(int)
    ar = np.arange(N)
    inv_rec = np.zeros((T_, N), dtype=np.int32)
    sold = np.zeros((T_, N), dtype=np.int32)
    prev_av = np.zeros(N, bool)
    prev_dis = np.zeros(N, bool)

    def target(t):
        fwd = cs[np.minimum(t + H, T_), ar] - cs[t]
        scale = np.clip(ema_s / np.maximum(ema_d, 1e-6), .3, 3.0)
        tg = scale * (BETA * fwd + (1 - BETA) * H * ema_d) * (1 + safety)
        return np.maximum(tg, MIN_STOCK)

    for t in range(T_):
        av = avail[t]
        dis = disr[t] & av
        slot = t % S
        arr = buf[slot].copy()
        buf[slot] = 0
        pipeline -= arr
        new = av & ~prev_av
        if new.any():
            ema_s[new] = det[t][new]
            ema_d[new] = det[t][new]
            tg = target(t)
            inv[new] = np.ceil(tg[new])
            pipeline[new] = 0
            held[new] = 0
            arr[new] = 0
        inv += np.where(dis, 0, arr) * av
        held += np.where(dis, arr, 0)
        st = dis & ~prev_dis
        mv = np.where(st, .9 * inv, 0)
        inv -= mv
        held += mv
        en = ~dis & prev_dis
        inv += np.where(en, held, 0)
        held = np.where(en, 0, held)
        inv_rec[t] = np.where(av, inv, 0)
        d = demand[t]
        s = np.minimum(d, inv)
        sold[t] = s
        inv -= s
        ema_s = np.where(av, ALPHA * s + (1 - ALPHA) * ema_s, ema_s)
        ema_d = np.where(av, ALPHA * det[t] + (1 - ALPHA) * ema_d, ema_d)
        rev = av & (((t + off) % R) == 0)
        if rev.any():
            tg = target(t)
            qty = np.where(rev, np.maximum(0, np.ceil(tg - (inv + pipeline + held))), 0)
            pipeline += qty
            buf[(t + L) % S, ar] += qty
        prev_av = av
        prev_dis = dis
    return inv_rec, sold


# =============================================================================
# 9. MAIN
# =============================================================================
SCHEMA = pa.schema([
    ("date", pa.date32()), ("product_id", pa.int16()), ("city_id", pa.int8()),
    ("demand_units", pa.int32()), ("units_sold", pa.int32()), ("selling_price", pa.float32()),
    ("discount_pct", pa.float32()), ("inventory_available", pa.int32()), ("is_stockout", pa.bool_()),
    ("is_demand_shock", pa.bool_()), ("shock_type", pa.dictionary(pa.int8(), pa.string())),
    ("shock_event_id", pa.int32()),
])
LEAKY_COLUMNS = ["demand_units", "is_demand_shock", "shock_type", "shock_event_id"]
SAME_DAY_OUTCOME_COLUMNS = ["units_sold", "inventory_available", "is_stockout"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="./demandshock_data")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--batch-size", type=int, default=100)
    ap.add_argument("--skip-report", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    out = Path(a.out)
    (out / "ground_truth").mkdir(parents=True, exist_ok=True)
    seed = a.seed

    cat = build_catalogue()
    P = [make_params(p, seed) for p in cat]
    nP = len(P)

    # ---- events
    events = gen_events(P, seed)
    n_fixed = len(FEST_INST) + len(SALES)
    for i, e in enumerate(events):
        e["id"] = n_fixed + 1 + i
    ev_by_prod = defaultdict(list)
    for e in events:
        for pi in e["products"]:
            ev_by_prod[pi].append(e)
    print(f"[{time.time()-t0:5.1f}s] catalogue={nP} products, events={len(events)}", flush=True)

    # ---- sales
    writer = pq.ParquetWriter(out / "sales_daily.parquet", SCHEMA, compression="zstd")
    sha = hashlib.sha256()
    total_rows = 0
    epoch = np.datetime64("2024-01-01")
    for b0 in range(0, nP, a.batch_size):
        idxs = list(range(b0, min(nP, b0 + a.batch_size)))
        Pb = len(idxs)
        N = Pb * C
        arr = {k: [] for k in ("demand", "det", "avail", "disr", "selling", "disc_pct", "flag", "code", "eid")}
        Rr, Ll, Ss, Oo = [], [], [], []
        for i in idxs:
            sim = simulate_product(P[i], ev_by_prod.get(i, []), seed)
            for k in arr:
                arr[k].append(sim[k])
            Rr.append(P[i]["R"]); Ll.append(P[i]["L"]); Ss.append(P[i]["safety"]); Oo.append(P[i]["off"])
        A = {k: np.concatenate(v, axis=0) for k, v in arr.items()}     # (N, T)
        inv_rec, sold = simulate_inventory(A["demand"].T.copy(), A["det"].T.copy(), A["avail"].T.copy(),
                                           A["disr"].T.copy(), np.concatenate(Rr), np.concatenate(Ll),
                                           np.concatenate(Ss), np.concatenate(Oo))
        inv_rec, sold = inv_rec.T, sold.T                              # (N, T)
        m = A["avail"]
        n_idx, t_idx = np.nonzero(m)
        pid = np.array([P[i]["product_id"] for i in idxs], dtype=np.int16)[n_idx // C]
        cid = (n_idx % C + 1).astype(np.int8)
        dem = A["demand"][m].astype(np.int32)
        sld = sold[m].astype(np.int32)
        inv = inv_rec[m].astype(np.int32)
        code = A["code"][m]
        eid = A["eid"][m]
        dates = (epoch + t_idx.astype("timedelta64[D]")).astype("datetime64[D]")
        tbl = pa.table({
            "date": pa.array(dates, type=pa.date32()),
            "product_id": pa.array(pid), "city_id": pa.array(cid),
            "demand_units": pa.array(dem), "units_sold": pa.array(sld),
            "selling_price": pa.array(A["selling"][m]), "discount_pct": pa.array(A["disc_pct"][m]),
            "inventory_available": pa.array(inv), "is_stockout": pa.array(dem > inv),
            "is_demand_shock": pa.array(A["flag"][m]),
            "shock_type": pa.DictionaryArray.from_arrays(pa.array(code, pa.int8()), pa.array(SHOCK_TYPES)),
            "shock_event_id": pa.array(eid, mask=(eid < 0), type=pa.int32()),
        }, schema=SCHEMA)
        writer.write_table(tbl)
        sha.update(dem.tobytes()); sha.update(sld.tobytes())
        total_rows += len(dem)
        print(f"[{time.time()-t0:5.1f}s] batch products {idxs[0]+1}-{idxs[-1]+1}: rows={len(dem):,}", flush=True)
    writer.close()

    # ---- catalogues
    prod_rows = []
    for p, q in zip(cat, P):
        ld = START + pd.Timedelta(days=int(q["launch_idx"]))
        prod_rows.append(dict(product_id=p["product_id"], product_name=p["product_name"], brand=p["brand"],
                              domain=p["domain"], category=p["category"], subcategory=p["subcategory"],
                              unit=p["unit"], base_price=p["base_price"], launch_date=ld.strftime("%Y-%m-%d")))
    pd.DataFrame(prod_rows).to_csv(out / "products.csv", index=False)

    pd.DataFrame([dict(city_id=c[0], city_name=c[1], state=c[2], region=c[3], city_tier=c[4],
                       climate_seasonality_profile=c[5], simulated_demand_scale=c[6],
                       summer_intensity=c[7], winter_intensity=c[8], monsoon_intensity=c[9],
                       simulated_regional_characteristics=c[10]) for c in CITIES]).to_csv(out / "cities.csv", index=False)

    ev_rows = []
    for k, inst in enumerate(FEST_INST):
        idx = np.nonzero(inst["shape"] > 0)[0]
        s_, e_ = (int(idx[0]), int(idx[-1])) if len(idx) else (inst["peak_idx"], inst["peak_idx"])
        ev_rows.append(dict(event_id=k + 1, event_category="festival", event_name=inst["name"], shock_type="",
                            scope_level="national", product_id="", subcategory="", domain="", city_ids="",
                            start_date=DATES[s_].strftime("%Y-%m-%d"), end_date=DATES[e_].strftime("%Y-%m-%d"),
                            duration_days=e_ - s_ + 1, magnitude_pct="", extra_discount_pct="",
                            is_demand_shock=False, is_unseen_pattern=False, split=split_of(inst["peak_idx"]),
                            notes=f"Normal festival seasonality (NOT a labelled shock). Peak date "
                                  f"{DATES[min(inst['peak_idx'], T-1)].strftime('%Y-%m-%d') if inst['peak_idx'] < T else 'after simulation end'}. "
                                  f"City effect weights in simulation_config.json"))
    for k, (nm, s0, e0) in enumerate(SALES):
        ev_rows.append(dict(event_id=len(FEST_INST) + k + 1, event_category="sale_event", event_name=nm,
                            shock_type="", scope_level="national", product_id="", subcategory="", domain="",
                            city_ids="", start_date=s0, end_date=e0, duration_days=didx(e0) - didx(s0) + 1,
                            magnitude_pct="", extra_discount_pct="", is_demand_shock=False,
                            is_unseen_pattern=False, split=split_of(didx(s0)),
                            notes="Platform-style sale (generic, simulated); product participation is random; "
                                  "discount visible in sales_daily.discount_pct. NOT a labelled shock"))
    for e in events:
        is_shock = e["kind"] == "shock"
        single = len(e["products"]) == 1
        if e["scope"] in ("city_subcategory", "city_domain"):
            scope_level, subc, dom = e["scope"], e.get("label_scope", ""), ""
            if e["scope"] == "city_domain":
                subc, dom = "", e.get("label_scope", "")
        else:
            scope_level, subc, dom = e["scope"], "", ""
        ev_rows.append(dict(
            event_id=e["id"], event_category="demand_shock" if is_shock else "supply_disruption",
            event_name=e["cause"], shock_type=e["shock_type"] if is_shock else "supply_disruption",
            scope_level=scope_level, product_id=e["products"][0] + 1 if single else "",
            subcategory=subc, domain=dom, city_ids="|".join(str(c + 1) for c in e["cities"]),
            start_date=DATES[e["start"]].strftime("%Y-%m-%d"), end_date=DATES[e["end"]].strftime("%Y-%m-%d"),
            duration_days=e["dur"], magnitude_pct=round(e["m"] * 100, 1) if is_shock else "",
            extra_discount_pct=round(e["discount"] * 100, 1) if "discount" in e else "",
            is_demand_shock=is_shock, is_unseen_pattern=bool(e.get("unseen", False)),
            split=split_of(e["start"]),
            notes=(f"affected_products={len(e['products'])}" if not single else "")))
    pd.DataFrame(ev_rows).to_csv(out / "events.csv", index=False)

    pd.DataFrame([dict(product_id=q["product_id"], base_demand_national_unit=round(q["base_nat"], 3),
                       mean_city_base_demand=round(q["vol"], 3), price_elasticity=round(q["elasticity"], 3),
                       promo_visibility_lift=round(q["vis"], 3), trend_growth_annual=round(q["g"], 4),
                       payday_strength=round(q["pay"], 4), nb_dispersion_r=q["nb_r"],
                       launched_in_window=q["new"], launch_hype=round(q["hype"], 3) if q["new"] else "",
                       season_spec=json.dumps(q["season"]),
                       eligible_for_shock_injection=bool(q["established"] and q["vol"] >= 2.0))
                  for q in P]).to_csv(out / "ground_truth" / "product_sim_params.csv", index=False)

    n_by_type = defaultdict(int)
    for e in events:
        n_by_type[e["shock_type"]] += 1
    config = dict(
        project="DemandShock AI - Synthetic Indian Retail Demand Dataset",
        disclaimer="ALL DATA IS SIMULATED. Brand names are real-market labels only; prices, volumes, festival, regional "
                   "and seasonal effects are simulation assumptions, not real sales or verified market data.",
        generator_version=GENERATOR_VERSION, random_seed=seed, batch_size=a.batch_size,
        rng_design="np.random.default_rng([seed, stream_offset + product_id]) per product; output is independent of batch size",
        library_versions=dict(python=sys.version.split()[0], numpy=np.__version__, pandas=pd.__version__,
                              pyarrow=pa.__version__),
        calendar=dict(start_date="2024-01-01", end_date=DATES[-1].strftime("%Y-%m-%d"), n_days=T),
        splits=dict(train=["2024-01-01", "2025-06-30"], val=["2025-07-01", "2025-09-30"],
                    test=["2025-10-01", DATES[-1].strftime("%Y-%m-%d")],
                    note="Chronological. Shock events are stratified so each period has meaningful normal & shock examples."),
        scale=dict(products=nP, cities=C, days=T, max_rows=nP * C * T, actual_rows=int(total_rows),
                   note="Rows < max because products launched inside the window (and staggered city launches) have no rows before launch."),
        demand_model="demand_units ~ NegBin(mean=mu); mu = base_c * weekly * payday * seasonal(city climate) * "
                     "festival(city weights) * trend * launch_curve * price_effect * AR1_noise * shock * benign_blip",
        price_model="selling_price = round(list_price * (1 - discount)); list price has 0-2 step revisions; "
                    "elasticity applies to selling/list ratio plus a promo-visibility lift",
        inventory_model=dict(policy="periodic review, order-up-to; lead time 1-7 days by domain; EMA of CENSORED sales "
                                    "scaled onto planned seasonality (beta=%.2f); shocks are NOT anticipated" % BETA,
                             definition="inventory_available = stock at start of day; is_stockout = demand_units > inventory_available",
                             supply_disruptions="120 events hold 90% of stock + incoming shipments for 5-14 days; demand unaffected; NOT labelled as demand shocks"),
        shock_label_definition="is_demand_shock = day lies in an injected shock event window on that product-city; "
                               "shock_type/shock_event_id give the dominant event. Normal festival seasonality, ordinary "
                               "promotions, launch ramps, stockouts and benign random blips are NOT labelled.",
        shock_event_counts=dict(n_by_type),
        shock_injection_pool="established products (launched before 2024-01-01) with mean city base demand >= 2 units/day",
        held_out_pattern="gradual_ramp: test period only (events.csv is_unseen_pattern=True)",
        leakage_guard=dict(never_use_as_features=LEAKY_COLUMNS,
                           same_day_outcomes_use_lagged_only=SAME_DAY_OUTCOME_COLUMNS,
                           ground_truth_folder="ground_truth/ is analysis-only (true elasticities etc.)",
                           safe_future_known_features="date/calendar/festival dates, planned sale events; "
                                                      "selling_price/discount_pct only if the forecast assumes known promo plans"),
        festival_calendar={k: dict(name=v["name"], dates=v["dates"], lead_days=v["lead"], lag_days=v["lag"],
                                   post_festival_dip=v["dip"], city_weights=dict(zip(CITY_NAMES, FEST_CITY_W[k].tolist())))
                           for k, v in FESTIVALS.items()},
        sale_events=[dict(name=n, start=s, end=e) for n, s, e in SALES],
        domain_parameters={k: {kk: vv for kk, vv in v.items()} for k, v in DOM.items()},
        checksum_sha256_demand_and_sales=sha.hexdigest(),
    )
    (out / "simulation_config.json").write_text(json.dumps(config, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    print(f"[{time.time()-t0:5.1f}s] wrote data files; rows={total_rows:,}; checksum={sha.hexdigest()[:16]}", flush=True)

    if not a.skip_report:
        from validate_and_report import run_validation
        run_validation(out, seed)
        print(f"[{time.time()-t0:5.1f}s] validation + report done", flush=True)


if __name__ == "__main__":
    main()
