#!/usr/bin/env python3
"""
Synthetic Heavy Retail Operations Dataset Generator
Project: AI-Assisted Distributor & Inventory Operations Command Center

Generates a fully synthetic, anonymized star-schema dataset modeled on real
pan-regional retail & consumer electronics distribution operations (zero
proprietary data). Uses only Python standard library for reproducibility.

Outputs:
  - data/raw/dim_date.csv
  - data/raw/dim_sku.csv
  - data/raw/dim_distributor.csv
  - data/raw/dim_store.csv
  - data/raw/fact_weekly_inventory.csv
  - data/raw/fact_sales_sellthrough.csv
  - data/raw/fact_distributor_orders.csv
  - data/raw/fact_promoter_funnel.csv
  - data/raw/fact_store_returns.csv
  - data/ops_command_center.db (SQLite warehouse ready for instant SQL querying)
  - data/dataset_manifest.json (row counts, checksum metadata, planted scenarios)
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import random
import sqlite3
from pathlib import Path

SEED = 20261229
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
DB_PATH = ROOT_DIR / "data" / "ops_command_center.db"
MANIFEST_PATH = ROOT_DIR / "data" / "dataset_manifest.json"

START_MONDAY = dt.date(2025, 12, 29)  # 52 ISO weeks ending Sunday 2026-12-27
NUM_WEEKS = 52

REGIONS = ["North", "South", "West", "East", "Central"]

CATEGORIES = {
    "Audio & Wearables": {
        "prefix": "AW",
        "mrp_range": (1999, 12999),
        "margin_pct": (0.28, 0.36),
        "aging_threshold_days": 60,
        "season_boost": {42: 1.85, 43: 2.15, 44: 2.25, 45: 1.90, 46: 1.50, 4: 1.30, 5: 1.25},
        "names": [
            "AeroBuds Pro ANC", "PulseFit Band 4", "SonicBeam Mini Bar",
            "WaveCast TWS Lite", "ChronoWatch Active", "BassCore Wireless 2",
            "StudioOverEar X9", "FitRing Sleep Track", "EchoPod Travel Speaker"
        ],
    },
    "Smart Home": {
        "prefix": "SH",
        "mrp_range": (1499, 14999),
        "margin_pct": (0.25, 0.34),
        "aging_threshold_days": 75,
        "season_boost": {16: 1.25, 17: 1.30, 18: 1.35, 42: 1.65, 43: 1.95, 44: 2.10, 45: 1.75},
        "names": [
            "LumiPlug WiFi 16A", "GuardCam 360 Indoor", "PureAir HEPA Mini",
            "GlideBot Vac S3", "AuraBulb RGB Pack", "SenseLock Door Pro",
            "ThermoNode Smart Sensor", "OmniHub Zigbee Bridge", "ClearView Video Bell"
        ],
    },
    "Personal Care Tech": {
        "prefix": "PC",
        "mrp_range": (1299, 6999),
        "margin_pct": (0.32, 0.42),
        "aging_threshold_days": 90,
        "season_boost": {8: 1.15, 9: 1.20, 32: 1.25, 33: 1.20, 43: 1.45, 44: 1.50, 49: 1.35},
        "names": [
            "TrimEdge Pro Steel", "SilkGlow Ionic Dryer", "HydroFloss Oral Jet",
            "GlideShave 3-Head", "SonicBrush UV Case", "CurlWave Auto Styler",
            "MicroMist Face Steamer", "ScaleIQ Body Analyzer", "TravelTrim USB-C"
        ],
    },
    "Power & Accessories": {
        "prefix": "PA",
        "mrp_range": (699, 4999),
        "margin_pct": (0.35, 0.46),
        "aging_threshold_days": 90,
        "season_boost": {14: 1.20, 15: 1.25, 22: 1.25, 23: 1.20, 43: 1.40, 44: 1.45, 51: 1.30},
        "names": [
            "VoltPack 20000mAh PD", "GaNCharge 65W Dual", "MagDock 3-in-1 Stand",
            "FlexLink Braided C-C", "SurgeGuard 6-Port Hub", "CarBolt 45W Fast",
            "SlimCell 10000mAh Mag", "PowerWall UPS Router", "DockPro USB-C 7-in-1"
        ],
    },
}

DISTRIBUTOR_TEMPLATES = [
    ("D01", "Vanguard Metro Dist", "North", "Tier-1", "Delhi NCR", 3, 0.94, 42000),
    ("D02", "Aravalli Trade Links", "North", "Tier-2", "Jaipur", 5, 0.87, 26000),
    ("D03", "Doab Supply Network", "North", "Tier-3", "Lucknow", 6, 0.82, 18000),
    ("D04", "Coromandel Retail Hub", "South", "Tier-1", "Bengaluru", 3, 0.95, 45000),
    ("D05", "Kaveri Trade Hub", "South", "Tier-2", "Chennai", 4, 0.89, 28000),
    ("D06", "Malabar Tech Distributors", "South", "Tier-2", "Kochi", 5, 0.88, 22000),
    ("D07", "Apex Metro Logistics", "West", "Tier-1", "Mumbai", 3, 0.84, 48000),  # Planted stockout stress
    ("D08", "Sahyadri Channel Corp", "West", "Tier-2", "Pune", 4, 0.92, 30000),
    ("D09", "Saurashtra Mercantile", "West", "Tier-3", "Ahmedabad", 5, 0.86, 20000),
    ("D10", "Shakti Retail Dist", "East", "Tier-1", "Kolkata", 4, 0.80, 34000),  # Planted fill-rate drop
    ("D11", "Kalinga Distribution Co", "East", "Tier-2", "Bhubaneswar", 6, 0.85, 19000),
    ("D12", "Brahmaputra Trade Point", "East", "Tier-3", "Guwahati", 7, 0.79, 15000),
    ("D13", "Vindhya Wholesale Grid", "Central", "Tier-2", "Indore", 5, 0.86, 24000),  # Planted aging overhang
    ("D14", "Deccan Freight & Trade", "Central", "Tier-2", "Nagpur", 5, 0.88, 22000),
    ("D15", "Narmada Channel Partners", "Central", "Tier-3", "Bhopal", 6, 0.84, 17000),
]

STORE_CHANNELS = [
    ("Modern Trade", 0.30, 1.35, True),
    ("Brand Exclusive Outlet", 0.15, 1.15, True),
    ("Regional Chain", 0.25, 1.05, True),
    ("General Trade", 0.30, 0.72, False),
]

RETURN_REASONS = [
    ("Defective / DOA", 0.30, ["Refurbish", "RTV to Vendor", "Scrap"]),
    ("Customer Remorse", 0.24, ["Restock", "Refurbish"]),
    ("Damaged in Transit", 0.18, ["Scrap", "Refurbish", "RTV to Vendor"]),
    ("Packaging Issue", 0.12, ["Restock", "Refurbish"]),
    ("Wrong SKU Shipped", 0.09, ["Restock"]),
    ("Expired / Obsolete Stock", 0.07, ["Scrap", "RTV to Vendor"]),
]


def weighted_choice(rng: random.Random, items: list[tuple], weight_idx: int = 1):
    total = sum(x[weight_idx] for x in items)
    pick = rng.uniform(0, total)
    acc = 0.0
    for item in items:
        acc += item[weight_idx]
        if pick <= acc:
            return item
    return items[-1]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_dimensions(rng: random.Random):
    # dim_date (364 daily rows covering 52 ISO weeks)
    dim_date = []
    week_meta = {}
    for day_offset in range(NUM_WEEKS * 7):
        d = START_MONDAY + dt.timedelta(days=day_offset)
        week_idx = (day_offset // 7) + 1
        week_start = START_MONDAY + dt.timedelta(days=(week_idx - 1) * 7)
        quarter = f"Q{((d.month - 1) // 3) + 1}"
        promo_event = "None"
        if week_idx in (4, 5):
            promo_event = "Republic Day Mega Sale"
        elif week_idx in (16, 17, 18):
            promo_event = "Summer Refresh Drive"
        elif week_idx in (32, 33):
            promo_event = "Freedom Tech Fest"
        elif week_idx in (42, 43, 44, 45, 46):
            promo_event = "Festive Peak Sale"
        elif week_idx in (51, 52):
            promo_event = "Year-End Clearance"

        dim_date.append({
            "date_key": d.isoformat(),
            "week_num": week_idx,
            "week_start": week_start.isoformat(),
            "year": d.year,
            "month": d.month,
            "month_name": d.strftime("%b"),
            "quarter": quarter,
            "day_of_week": d.strftime("%A"),
            "is_weekend": 1 if d.weekday() >= 5 else 0,
            "promo_event": promo_event,
        })
        if week_idx not in week_meta:
            week_meta[week_idx] = {
                "week_num": week_idx,
                "week_start": week_start.isoformat(),
                "quarter": quarter,
                "month": d.month,
                "promo_event": promo_event,
            }

    # dim_sku (36 SKUs across 4 categories)
    dim_sku = []
    for cat_name, cfg in CATEGORIES.items():
        for i, sku_name in enumerate(cfg["names"], start=1):
            sku_id = f"{cfg['prefix']}-{100 + i}"
            # Assign ABC velocity tiers: first 3 Hero (A), next 3 Core (B), last 3 Long-Tail (C)
            if i <= 3:
                tier, base_vel, moq, lead_days = "A-Hero", rng.uniform(28, 46), 40, rng.randint(5, 8)
            elif i <= 6:
                tier, base_vel, moq, lead_days = "B-Core", rng.uniform(14, 25), 25, rng.randint(6, 10)
            else:
                tier, base_vel, moq, lead_days = "C-LongTail", rng.uniform(4.5, 10.5), 15, rng.randint(8, 14)

            mrp = round(rng.uniform(*cfg["mrp_range"]) / 100) * 100 - 1
            unit_margin = rng.uniform(*cfg["margin_pct"])
            wholesale_price = round(mrp * (1 - rng.uniform(0.14, 0.22)), 2)
            unit_cost = round(wholesale_price * (1 - unit_margin), 2)

            # Force iconic high-risk Hero SKUs for clear operational story
            if sku_id == "AW-101":
                sku_name = "AeroBuds Pro ANC"
                base_vel = 48.0
                mrp = 4999
                wholesale_price = 4099.00
                unit_cost = 2787.00
                tier = "A-Hero"
                lead_days = 9
            elif sku_id == "SH-102":
                sku_name = "GuardCam 360 Indoor"
                base_vel = 36.0
                mrp = 3499
                wholesale_price = 2869.00
                unit_cost = 1980.00
                tier = "A-Hero"
                lead_days = 8
            elif sku_id == "PA-101":
                sku_name = "VoltPack 20000mAh PD"
                base_vel = 42.0
                mrp = 2499
                wholesale_price = 2049.00
                unit_cost = 1229.00
                tier = "A-Hero"
                lead_days = 7
            elif sku_id == "SH-104":
                sku_name = "GlideBot Vac S3"
                mrp = 12999
                wholesale_price = 10789.00
                unit_cost = 7660.00

            dim_sku.append({
                "sku_id": sku_id,
                "sku_name": sku_name,
                "category": cat_name,
                "abc_tier": tier,
                "mrp": mrp,
                "wholesale_price": wholesale_price,
                "unit_cost": unit_cost,
                "moq": moq,
                "lead_time_days": lead_days,
                "aging_threshold_days": cfg["aging_threshold_days"],
                "base_weekly_dist_demand": round(base_vel, 2),
            })

    # dim_distributor (15 distributors)
    dim_distributor = []
    for d_id, name, region, tier, city, sla_days, rel, cap in DISTRIBUTOR_TEMPLATES:
        dim_distributor.append({
            "distributor_id": d_id,
            "distributor_name": name,
            "region": region,
            "city": city,
            "tier": tier,
            "sla_lead_time_days": sla_days,
            "reliability_score": rel,
            "warehouse_capacity_units": cap,
            "active_status": "Active",
        })

    # dim_store (120 stores: 8 per distributor)
    dim_store = []
    store_counter = 1
    for dist in dim_distributor:
        for local_i in range(8):
            ch_name, _, footfall_mult, has_promoter = STORE_CHANNELS[local_i % len(STORE_CHANNELS)]
            # Extra promoter assignment on some GT stores to get ~72–90 promoter-staffed stores
            if not has_promoter and local_i == 7 and dist["tier"] == "Tier-1":
                has_promoter = True
            store_id = f"ST-{store_counter:03d}"
            store_counter += 1
            base_footfall = int(rng.uniform(240, 420) * footfall_mult * (1.2 if dist["tier"] == "Tier-1" else 0.9 if dist["tier"] == "Tier-2" else 0.72))
            dim_store.append({
                "store_id": store_id,
                "store_name": f"{dist['city']} {ch_name.split()[0]} #{local_i + 1}",
                "distributor_id": dist["distributor_id"],
                "region": dist["region"],
                "city": dist["city"],
                "channel": ch_name,
                "has_promoter": 1 if has_promoter else 0,
                "base_weekly_footfall": base_footfall,
            })

    return dim_date, week_meta, dim_sku, dim_distributor, dim_store


def build_facts(rng: random.Random, week_meta, dim_sku, dim_distributor, dim_store):
    stores_by_dist: dict[str, list[dict]] = {}
    for st in dim_store:
        stores_by_dist.setdefault(st["distributor_id"], []).append(st)

    # Pre-select active assortment per store (16 SKUs per store => ~99,840 sell-through rows)
    sku_by_id = {s["sku_id"]: s for s in dim_sku}
    store_assortment: dict[str, list[dict]] = {}
    hero_skus = [s for s in dim_sku if s["abc_tier"] == "A-Hero"]
    non_hero_skus = [s for s in dim_sku if s["abc_tier"] != "A-Hero"]
    for st in dim_store:
        # All Modern Trade / Brand Exclusive carry most heroes; pick 8 heroes + 8 non-heroes = 16
        chosen_heroes = rng.sample(hero_skus, k=min(8, len(hero_skus)))
        chosen_other = rng.sample(non_hero_skus, k=8)
        store_assortment[st["store_id"]] = chosen_heroes + chosen_other

    fact_weekly_inventory = []
    fact_distributor_orders = []
    fact_sales_sellthrough = []
    fact_promoter_funnel = []
    fact_store_returns = []

    po_seq = 1
    ret_seq = 1

    # Track running inventory state per (distributor, sku)
    inv_state: dict[tuple[str, str], dict] = {}
    for dist in dim_distributor:
        tier_mult = 1.35 if dist["tier"] == "Tier-1" else 1.0 if dist["tier"] == "Tier-2" else 0.72
        for sku in dim_sku:
            init_demand = sku["base_weekly_dist_demand"] * tier_mult
            if sku["abc_tier"] == "C-LongTail" and dist["distributor_id"] in ("D13", "D02"):
                # Overstocked slow-movers for aging alert story
                on_hand = int(init_demand * rng.uniform(11, 16))
                avg_age = rng.uniform(55, 80)
            else:
                on_hand = int(init_demand * rng.uniform(3.0, 5.2))
                avg_age = rng.uniform(12, 32)
            inv_state[(dist["distributor_id"], sku["sku_id"])] = {
                "on_hand": on_hand,
                "in_transit": 0,
                "avg_age": avg_age,
                "pipeline": [],  # list of (arrival_week, qty, po_id)
            }

    for week_idx in range(1, NUM_WEEKS + 1):
        wm = week_meta[week_idx]
        week_start = wm["week_start"]
        promo_event = wm["promo_event"]

        # Track stockout intensity per (dist, cat) for promoter conversion impact
        dist_cat_stockouts: dict[tuple[str, str], int] = {}
        dist_sku_stockout_frac: dict[tuple[str, str], float] = {}

        for dist in dim_distributor:
            d_id = dist["distributor_id"]
            tier_mult = 1.35 if dist["tier"] == "Tier-1" else 1.0 if dist["tier"] == "Tier-2" else 0.72
            rel = dist["reliability_score"]

            for sku in dim_sku:
                s_id = sku["sku_id"]
                cat = sku["category"]
                st_key = (d_id, s_id)
                state = inv_state[st_key]

                # Receive pipeline arrivals due this week
                receipts = 0
                remaining_pipe = []
                for arr_wk, qty in state["pipeline"]:
                    if arr_wk <= week_idx:
                        receipts += qty
                    else:
                        remaining_pipe.append((arr_wk, qty))
                state["pipeline"] = remaining_pipe

                opening = state["on_hand"]
                available = opening + receipts

                # Compute weekly seasonal demand
                cat_boost = CATEGORIES[cat]["season_boost"].get(week_idx, 1.0)
                local_promo_spike = 1.0
                # Planted story 1: Apex Metro (D07) & Shakti (D10) festive + hero SKU crunch
                is_crunch_scenario = (
                    (d_id in ("D07", "D10", "D12") and s_id in ("AW-101", "SH-102", "PA-101") and 40 <= week_idx <= 52)
                    or (d_id == "D07" and s_id == "AW-101" and 48 <= week_idx <= 52)
                )
                if d_id == "D07" and s_id == "AW-101" and week_idx in (43, 44, 45, 49, 50, 51, 52):
                    local_promo_spike = 1.32  # Unannounced local promo draining stock

                # Planted slight cooling in Central for C-LongTail
                slow_drag = 0.58 if (d_id in ("D13", "D02") and sku["abc_tier"] == "C-LongTail" and week_idx >= 18) else 1.0

                noise = rng.gauss(1.0, 0.16)
                noise = max(0.55, min(1.60, noise))
                gross_demand = max(1, int(round(sku["base_weekly_dist_demand"] * tier_mult * cat_boost * local_promo_spike * slow_drag * noise)))

                # Shipments bounded by available stock
                shipments = min(available, gross_demand)
                unmet = max(0, gross_demand - shipments)
                closing = max(0, available - shipments)

                # Safety stock target (~1.8–2.4 weeks of base demand)
                safety_stock = max(sku["moq"], int(round(sku["base_weekly_dist_demand"] * tier_mult * (1.8 if sku["abc_tier"] == "A-Hero" else 1.4))))
                reorder_point = int(round(safety_stock + sku["base_weekly_dist_demand"] * tier_mult * (sku["lead_time_days"] / 7.0)))

                # Stockout days calculation (0..7)
                if gross_demand > 0 and unmet > 0:
                    stockout_frac = min(1.0, unmet / gross_demand)
                    stockout_days = max(1, min(7, int(math.ceil(stockout_frac * 7))))
                    stockout_flag = 1
                elif closing == 0:
                    stockout_frac = 0.28
                    stockout_days = 2
                    stockout_flag = 1
                else:
                    stockout_frac = 0.0
                    stockout_days = 0
                    stockout_flag = 0

                dist_sku_stockout_frac[st_key] = stockout_frac
                if stockout_flag:
                    dist_cat_stockouts[(d_id, cat)] = dist_cat_stockouts.get((d_id, cat), 0) + 1

                # Inventory aging update (FIFO approximation)
                if receipts > 0 and closing > 0:
                    old_weight = max(0, closing - receipts)
                    new_age = ((old_weight * (state["avg_age"] + 7)) + (min(closing, receipts) * 3.5)) / max(1, closing)
                elif closing == 0:
                    new_age = 0.0
                else:
                    new_age = state["avg_age"] + 7.0

                # Planted aging overhang drift for D13 & D02 Long-Tail SKUs
                if d_id in ("D13", "D02") and sku["abc_tier"] == "C-LongTail":
                    new_age = max(new_age, min(145.0, state["avg_age"] + 5.8))
                new_age = round(min(180.0, max(0.0, new_age)), 1)

                if new_age <= 30:
                    aging_bucket = "0-30d"
                elif new_age <= 60:
                    aging_bucket = "31-60d"
                elif new_age <= 90:
                    aging_bucket = "61-90d"
                else:
                    aging_bucket = "90+d"

                # Replenishment PO logic
                in_transit_qty = sum(q for _, q in state["pipeline"])
                inv_position = closing + in_transit_qty
                if inv_position < reorder_point:
                    order_qty = int(math.ceil(max(sku["moq"], (reorder_point * 1.45) - inv_position) / 5.0)) * 5
                    # Avoid over-ordering during intentional aging scenario
                    if d_id in ("D13", "D02") and sku["abc_tier"] == "C-LongTail" and closing > 0:
                        order_qty = 0
                    if order_qty > 0:
                        # Compute fulfillment & delay reason
                        supply_stress = 0.0
                        if is_crunch_scenario:
                            supply_stress = 0.34
                        elif week_idx in (42, 43, 44, 45) and sku["abc_tier"] == "A-Hero":
                            supply_stress = 0.16

                        fill_prob = max(0.45, min(0.99, rel - supply_stress))
                        is_partial = rng.random() > fill_prob
                        if is_partial:
                            fulfilled_qty = max(0, int(round(order_qty * rng.uniform(0.45, 0.84))))
                        else:
                            fulfilled_qty = order_qty

                        delay_days = 0
                        delay_reason = "None"
                        if fulfilled_qty < order_qty or rng.random() > (rel - supply_stress * 0.6):
                            if is_crunch_scenario:
                                delay_reason = rng.choice(["Upstream Supply Constraint", "Forecast Spike", "Logistics Delay"])
                                delay_days = rng.randint(4, 11)
                            else:
                                delay_reason = rng.choices(
                                    ["Logistics Delay", "Upstream Supply Constraint", "Warehouse Capacity", "Credit Hold", "Forecast Spike"],
                                    weights=[35, 25, 16, 12, 12],
                                    k=1,
                                )[0]
                                delay_days = rng.randint(1, 7)

                        promised_lead_wk = max(1, int(math.ceil((sku["lead_time_days"] + dist["sla_lead_time_days"]) / 7.0)))
                        actual_lead_wk = max(1, promised_lead_wk + int(math.ceil(delay_days / 7.0)))
                        order_date = dt.date.fromisoformat(week_start) + dt.timedelta(days=rng.randint(0, 2))
                        promised_date = order_date + dt.timedelta(days=sku["lead_time_days"] + dist["sla_lead_time_days"])
                        delivered_date = promised_date + dt.timedelta(days=delay_days)
                        fill_rate = round(fulfilled_qty / order_qty, 4)
                        otif_flag = 1 if (fulfilled_qty == order_qty and delay_days <= 1) else 0

                        fact_distributor_orders.append({
                            "po_id": f"PO-{po_seq:06d}",
                            "week_num": week_idx,
                            "week_start": week_start,
                            "order_date": order_date.isoformat(),
                            "promised_date": promised_date.isoformat(),
                            "delivered_date": delivered_date.isoformat(),
                            "distributor_id": d_id,
                            "sku_id": s_id,
                            "ordered_qty": order_qty,
                            "fulfilled_qty": fulfilled_qty,
                            "fill_rate": fill_rate,
                            "delay_days": delay_days,
                            "otif_flag": otif_flag,
                            "delay_reason": delay_reason,
                            "po_value": round(order_qty * sku["wholesale_price"], 2),
                        })
                        po_seq += 1

                        if fulfilled_qty > 0:
                            state["pipeline"].append((week_idx + actual_lead_wk, fulfilled_qty))

                state["on_hand"] = closing
                state["avg_age"] = new_age
                new_in_transit = sum(q for _, q in state["pipeline"])
                reserved = min(closing, int(round(closing * rng.uniform(0.05, 0.14))))

                fact_weekly_inventory.append({
                    "week_num": week_idx,
                    "week_start": week_start,
                    "distributor_id": d_id,
                    "sku_id": s_id,
                    "opening_stock": opening,
                    "receipts_qty": receipts,
                    "shipments_qty": shipments,
                    "gross_demand_qty": gross_demand,
                    "closing_stock": closing,
                    "reserved_qty": reserved,
                    "in_transit_qty": new_in_transit,
                    "safety_stock_qty": safety_stock,
                    "stockout_days": stockout_days,
                    "stockout_flag": stockout_flag,
                    "avg_inventory_age_days": new_age,
                    "aging_bucket": aging_bucket,
                    "inventory_value_cost": round(closing * sku["unit_cost"], 2),
                    "lost_units_est": unmet,
                })

            # Store-level sell-through rows (~16 SKUs per store per week)
            for st in stores_by_dist[d_id]:
                st_id = st["store_id"]
                ch_factor = 1.28 if st["channel"] == "Modern Trade" else 1.12 if st["channel"] == "Brand Exclusive Outlet" else 0.98 if st["channel"] == "Regional Chain" else 0.72
                for sku in store_assortment[st_id]:
                    s_id = sku["sku_id"]
                    cat = sku["category"]
                    cat_boost = CATEGORIES[cat]["season_boost"].get(week_idx, 1.0)
                    so_frac = dist_sku_stockout_frac.get((d_id, s_id), 0.0)
                    promo_active = 1 if (promo_event != "None" or rng.random() < 0.09) else 0
                    discount_pct = round(rng.uniform(0.08, 0.22), 3) if promo_active else round(rng.uniform(0.0, 0.04), 3)

                    base_st = (sku["base_weekly_dist_demand"] * tier_mult / 8.0) * ch_factor * cat_boost
                    demand_units = max(0, int(round(base_st * (1.18 if promo_active else 1.0) * rng.uniform(0.65, 1.42))))
                    sell_in_units = max(0, int(round(demand_units * (1.0 - so_frac * 0.78) * rng.uniform(0.85, 1.15))))
                    sell_through_units = max(0, int(round(demand_units * (1.0 - so_frac * 0.85))))
                    lost_units = max(0, demand_units - sell_through_units)

                    effective_price = sku["mrp"] * (1.0 - discount_pct)
                    net_revenue = round(sell_through_units * effective_price, 2)
                    gross_margin = round(sell_through_units * (effective_price - sku["unit_cost"]), 2)

                    fact_sales_sellthrough.append({
                        "week_num": week_idx,
                        "week_start": week_start,
                        "store_id": st_id,
                        "distributor_id": d_id,
                        "sku_id": s_id,
                        "sell_in_units": sell_in_units,
                        "sell_through_units": sell_through_units,
                        "lost_sales_units": lost_units,
                        "promo_active": promo_active,
                        "discount_pct": discount_pct,
                        "net_revenue": net_revenue,
                        "gross_margin": gross_margin,
                    })

                    # Store-level returns (~16% row probability, generating ~16k-19k events)
                    ret_prob = 0.085
                    # Planted return spike: Kaveri Trade Hub (D05) & Deccan (D14) transit damage on SH-104 in Q3-Q4
                    is_damage_cluster = (d_id in ("D05", "D14") and s_id == "SH-104" and week_idx >= 30)
                    if is_damage_cluster:
                        ret_prob = 0.58
                    elif sell_through_units > 6:
                        ret_prob = 0.14

                    if sell_through_units > 0 and rng.random() < ret_prob:
                        if is_damage_cluster:
                            qty_ret = max(1, min(sell_through_units, rng.randint(1, 3)))
                            reason = "Damaged in Transit" if rng.random() < 0.72 else "Packaging Issue"
                            disposition = rng.choice(["Scrap", "RTV to Vendor", "Refurbish"])
                        else:
                            qty_ret = max(1, min(sell_through_units, 1 if rng.random() < 0.78 else 2))
                            r_pick = weighted_choice(rng, RETURN_REASONS, 1)
                            reason = r_pick[0]
                            disposition = rng.choice(r_pick[2])

                        fact_store_returns.append({
                            "return_id": f"RMA-{ret_seq:06d}",
                            "week_num": week_idx,
                            "week_start": week_start,
                            "store_id": st_id,
                            "distributor_id": d_id,
                            "sku_id": s_id,
                            "qty_returned": qty_ret,
                            "return_value": round(qty_ret * effective_price, 2),
                            "return_reason": reason,
                            "disposition": disposition,
                        })
                        ret_seq += 1

            # Promoter conversion funnel for promoter-staffed stores × 4 categories
            for st in stores_by_dist[d_id]:
                if not st["has_promoter"]:
                    continue
                for cat_name in CATEGORIES.keys():
                    cat_boost = CATEGORIES[cat_name]["season_boost"].get(week_idx, 1.0)
                    oos_count = dist_cat_stockouts.get((d_id, cat_name), 0)
                    footfall = max(45, int(round(st["base_weekly_footfall"] * cat_boost * rng.uniform(0.20, 0.31))))
                    engage_rate = max(0.18, min(0.58, rng.uniform(0.32, 0.48)))
                    engaged = max(5, int(round(footfall * engage_rate)))
                    demo_rate = max(0.28, min(0.75, rng.uniform(0.42, 0.64)))
                    demos = max(2, int(round(engaged * demo_rate)))
                    # Stockout directly hurts demo-to-sale conversion!
                    so_penalty = min(0.24, oos_count * 0.032)
                    conv_from_demo = max(0.14, min(0.62, rng.uniform(0.38, 0.50) - so_penalty))
                    converted = max(0, min(demos, int(round(demos * conv_from_demo))))

                    fact_promoter_funnel.append({
                        "week_num": week_idx,
                        "week_start": week_start,
                        "store_id": st["store_id"],
                        "distributor_id": d_id,
                        "category": cat_name,
                        "shift_hours": rng.choice([42, 48, 54]),
                        "footfall": footfall,
                        "engaged_count": engaged,
                        "demo_count": demos,
                        "converted_units": converted,
                        "oos_skus_encountered": oos_count,
                        "conversion_rate": round(converted / max(1, footfall), 4),
                        "demo_to_sale_rate": round(converted / max(1, demos), 4),
                    })

    return fact_weekly_inventory, fact_distributor_orders, fact_sales_sellthrough, fact_promoter_funnel, fact_store_returns


def load_sqlite(db_path: Path, tables: dict[str, tuple[list[str], list[dict]]]) -> None:
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode = OFF;")
    cur.execute("PRAGMA synchronous = OFF;")

    schemas = {
        "dim_date": """
            CREATE TABLE dim_date (
                date_key TEXT PRIMARY KEY,
                week_num INTEGER, week_start TEXT, year INTEGER, month INTEGER,
                month_name TEXT, quarter TEXT, day_of_week TEXT, is_weekend INTEGER, promo_event TEXT
            )""",
        "dim_sku": """
            CREATE TABLE dim_sku (
                sku_id TEXT PRIMARY KEY,
                sku_name TEXT, category TEXT, abc_tier TEXT, mrp REAL,
                wholesale_price REAL, unit_cost REAL, moq INTEGER,
                lead_time_days INTEGER, aging_threshold_days INTEGER, base_weekly_dist_demand REAL
            )""",
        "dim_distributor": """
            CREATE TABLE dim_distributor (
                distributor_id TEXT PRIMARY KEY,
                distributor_name TEXT, region TEXT, city TEXT, tier TEXT,
                sla_lead_time_days INTEGER, reliability_score REAL,
                warehouse_capacity_units INTEGER, active_status TEXT
            )""",
        "dim_store": """
            CREATE TABLE dim_store (
                store_id TEXT PRIMARY KEY,
                store_name TEXT, distributor_id TEXT, region TEXT, city TEXT,
                channel TEXT, has_promoter INTEGER, base_weekly_footfall INTEGER
            )""",
        "fact_weekly_inventory": """
            CREATE TABLE fact_weekly_inventory (
                week_num INTEGER, week_start TEXT, distributor_id TEXT, sku_id TEXT,
                opening_stock INTEGER, receipts_qty INTEGER, shipments_qty INTEGER,
                gross_demand_qty INTEGER, closing_stock INTEGER, reserved_qty INTEGER,
                in_transit_qty INTEGER, safety_stock_qty INTEGER, stockout_days INTEGER,
                stockout_flag INTEGER, avg_inventory_age_days REAL, aging_bucket TEXT,
                inventory_value_cost REAL, lost_units_est INTEGER
            )""",
        "fact_distributor_orders": """
            CREATE TABLE fact_distributor_orders (
                po_id TEXT PRIMARY KEY, week_num INTEGER, week_start TEXT,
                order_date TEXT, promised_date TEXT, delivered_date TEXT,
                distributor_id TEXT, sku_id TEXT, ordered_qty INTEGER, fulfilled_qty INTEGER,
                fill_rate REAL, delay_days INTEGER, otif_flag INTEGER, delay_reason TEXT, po_value REAL
            )""",
        "fact_sales_sellthrough": """
            CREATE TABLE fact_sales_sellthrough (
                week_num INTEGER, week_start TEXT, store_id TEXT, distributor_id TEXT, sku_id TEXT,
                sell_in_units INTEGER, sell_through_units INTEGER, lost_sales_units INTEGER,
                promo_active INTEGER, discount_pct REAL, net_revenue REAL, gross_margin REAL
            )""",
        "fact_promoter_funnel": """
            CREATE TABLE fact_promoter_funnel (
                week_num INTEGER, week_start TEXT, store_id TEXT, distributor_id TEXT, category TEXT,
                shift_hours INTEGER, footfall INTEGER, engaged_count INTEGER, demo_count INTEGER,
                converted_units INTEGER, oos_skus_encountered INTEGER,
                conversion_rate REAL, demo_to_sale_rate REAL
            )""",
        "fact_store_returns": """
            CREATE TABLE fact_store_returns (
                return_id TEXT PRIMARY KEY, week_num INTEGER, week_start TEXT,
                store_id TEXT, distributor_id TEXT, sku_id TEXT,
                qty_returned INTEGER, return_value REAL, return_reason TEXT, disposition TEXT
            )""",
    }

    for name, ddl in schemas.items():
        cur.execute(ddl)
        cols, rows = tables[name]
        placeholders = ",".join(["?"] * len(cols))
        cur.executemany(
            f"INSERT INTO {name} ({','.join(cols)}) VALUES ({placeholders})",
            [[r[c] for c in cols] for r in rows],
        )

    indexes = [
        "CREATE INDEX idx_inv_wk_dist_sku ON fact_weekly_inventory(week_num, distributor_id, sku_id)",
        "CREATE INDEX idx_st_wk_dist_sku ON fact_sales_sellthrough(week_num, distributor_id, sku_id)",
        "CREATE INDEX idx_po_wk_dist_sku ON fact_distributor_orders(week_num, distributor_id, sku_id)",
        "CREATE INDEX idx_pf_wk_dist_cat ON fact_promoter_funnel(week_num, distributor_id, category)",
        "CREATE INDEX idx_ret_wk_dist_sku ON fact_store_returns(week_num, distributor_id, sku_id)",
    ]
    for idx in indexes:
        cur.execute(idx)

    conn.commit()
    conn.close()


def main():
    rng = random.Random(SEED)
    print("Generating synthetic retail ops dataset (seed={})...".format(SEED))
    dim_date, week_meta, dim_sku, dim_distributor, dim_store = build_dimensions(rng)
    fact_inv, fact_po, fact_st, fact_pf, fact_ret = build_facts(rng, week_meta, dim_sku, dim_distributor, dim_store)

    tables = {
        "dim_date": (list(dim_date[0].keys()), dim_date),
        "dim_sku": (list(dim_sku[0].keys()), dim_sku),
        "dim_distributor": (list(dim_distributor[0].keys()), dim_distributor),
        "dim_store": (list(dim_store[0].keys()), dim_store),
        "fact_weekly_inventory": (list(fact_inv[0].keys()), fact_inv),
        "fact_distributor_orders": (list(fact_po[0].keys()), fact_po),
        "fact_sales_sellthrough": (list(fact_st[0].keys()), fact_st),
        "fact_promoter_funnel": (list(fact_pf[0].keys()), fact_pf),
        "fact_store_returns": (list(fact_ret[0].keys()), fact_ret),
    }

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name, (cols, rows) in tables.items():
        csv_path = RAW_DIR / f"{name}.csv"
        write_csv(csv_path, cols, rows)
        counts[name] = len(rows)
        print(f"  wrote {csv_path.relative_to(ROOT_DIR)} ({len(rows):,} rows)")

    load_sqlite(DB_PATH, tables)
    db_size_mb = round(os.path.getsize(DB_PATH) / (1024 * 1024), 2)
    total_rows = sum(counts.values())

    manifest = {
        "project": "AI-Assisted Distributor & Inventory Operations Command Center",
        "brand_alias": "Helio Retail Systems (100% synthetic/anonymized)",
        "seed": SEED,
        "date_range": f"{dim_date[0]['date_key']} to {dim_date[-1]['date_key']}",
        "weeks": NUM_WEEKS,
        "total_rows": total_rows,
        "sqlite_size_mb": db_size_mb,
        "table_counts": counts,
        "planted_scenarios": [
            "Festive peak stockout cascade (W40-W52) impacting D07 Apex Metro Logistics & D10 Shakti Retail Dist on Hero SKUs AW-101, SH-102, PA-101.",
            "Unannounced local promo demand spike at D07 draining safety stock on AW-101 AeroBuds Pro ANC.",
            "Aging inventory overhang (90+ days) on C-LongTail Personal Care & Power SKUs at D13 Vindhya Wholesale & D02 Aravalli Trade.",
            "Transit damage & packaging return cluster on SH-104 GlideBot Vac S3 at D05 Kaveri Trade Hub & D14 Deccan Freight (W30-W52).",
            "Promoter demo-to-sale conversion erosion correlated directly with category stockout counts."
        ],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Loaded SQLite DB: {DB_PATH.relative_to(ROOT_DIR)} ({db_size_mb} MB, {total_rows:,} total rows)")


if __name__ == "__main__":
    main()
