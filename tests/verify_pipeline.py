#!/usr/bin/env python3
"""
Automated End-to-End Verification Suite
Project: RupeeRisk Ops: Context-Aware Distributor Triage & Revenue-at-Risk Engine
"""

from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "ops_command_center.db"
RAW_DIR = ROOT / "data" / "raw"
SQL_VIEWS = ROOT / "sql" / "02_kpi_views.sql"
MEMO_MD = ROOT / "genai" / "output" / "weekly_ops_memo_W52.md"
QUEUE_JSON = ROOT / "genai" / "output" / "hitl_action_queue.json"
DASH_HTML = ROOT / "bi" / "command_center_dashboard.html"
ROOT_INDEX = ROOT / "index.html"
README_MD = ROOT / "README.md"


def assert_true(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(f"FAIL: {msg}")
    print(f"  PASS: {msg}")


def main() -> None:
    print("Running RupeeRisk Ops pipeline verification...\n")
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SQL_VIEWS.read_text(encoding="utf-8"))

    # 1. CSV vs SQLite row counts
    tables = [
        "dim_date", "dim_sku", "dim_distributor", "dim_store",
        "fact_weekly_inventory", "fact_distributor_orders",
        "fact_sales_sellthrough", "fact_promoter_funnel", "fact_store_returns"
    ]
    total_rows = 0
    for t in tables:
        csv_file = RAW_DIR / f"{t}.csv"
        assert_true(csv_file.exists(), f"{csv_file.name} exists")
        with csv_file.open(encoding="utf-8") as f:
            csv_rows = sum(1 for _ in csv.reader(f)) - 1
        db_rows = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        assert_true(csv_rows == db_rows and db_rows > 0, f"{t}: CSV ({csv_rows:,}) == SQLite ({db_rows:,})")
        total_rows += db_rows
    assert_true(total_rows == 171026, f"Exact warehouse scale verified ({total_rows:,} rows)")

    # 2. Referential integrity
    orphans_inv_sku = conn.execute(
        "SELECT COUNT(*) FROM fact_weekly_inventory i LEFT JOIN dim_sku s ON s.sku_id=i.sku_id WHERE s.sku_id IS NULL"
    ).fetchone()[0]
    orphans_st_store = conn.execute(
        "SELECT COUNT(*) FROM fact_sales_sellthrough f LEFT JOIN dim_store st ON st.store_id=f.store_id WHERE st.store_id IS NULL"
    ).fetchone()[0]
    assert_true(orphans_inv_sku == 0 and orphans_st_store == 0, "Zero orphan foreign keys in fact tables")

    # 3. Domain invariants
    bad_inv = conn.execute(
        "SELECT COUNT(*) FROM fact_weekly_inventory WHERE closing_stock < 0 OR stockout_days < 0 OR stockout_days > 7"
    ).fetchone()[0]
    bad_po = conn.execute(
        "SELECT COUNT(*) FROM fact_distributor_orders WHERE ordered_qty <= 0 OR fulfilled_qty < 0 OR fulfilled_qty > ordered_qty"
    ).fetchone()[0]
    bad_pf = conn.execute(
        "SELECT COUNT(*) FROM fact_promoter_funnel WHERE converted_units > demo_count OR demo_count > engaged_count OR engaged_count > footfall"
    ).fetchone()[0]
    assert_true(bad_inv == 0 and bad_po == 0 and bad_pf == 0, "All inventory, PO, and funnel domain invariants hold")

    # 4. SQL views & verified FY26 KPIs
    for v in [
        "vw_weekly_exec_kpis", "vw_distributor_scorecard", "vw_aging_inventory_alerts",
        "vw_promoter_funnel_summary", "vw_return_diagnostics", "vw_stockout_risk_ranked"
    ]:
        cnt = conn.execute(f"SELECT COUNT(*) FROM {v}").fetchone()[0]
        assert_true(cnt > 0, f"SQL view {v} returns {cnt:,} rows")

    fest_so = conn.execute("SELECT 100.0*SUM(stockout_flag)/COUNT(*) FROM fact_weekly_inventory WHERE week_num BETWEEN 42 AND 46").fetchone()[0]
    norm_so = conn.execute("SELECT 100.0*SUM(stockout_flag)/COUNT(*) FROM fact_weekly_inventory WHERE week_num NOT BETWEEN 42 AND 46").fetchone()[0]
    assert_true(round(fest_so, 2) == 29.04 and round(norm_so, 2) == 7.08, f"Festive vs non-festive stockout verified ({fest_so:.2f}% vs {norm_so:.2f}%)")

    zero_oos = conn.execute("SELECT 100.0*SUM(converted_units)/SUM(demo_count) FROM fact_promoter_funnel WHERE oos_skus_encountered=0").fetchone()[0]
    mid_oos = conn.execute("SELECT 100.0*SUM(converted_units)/SUM(demo_count) FROM fact_promoter_funnel WHERE oos_skus_encountered BETWEEN 1 AND 2").fetchone()[0]
    high_oos = conn.execute("SELECT 100.0*SUM(converted_units)/SUM(demo_count) FROM fact_promoter_funnel WHERE oos_skus_encountered>=3").fetchone()[0]
    assert_true(
        round(zero_oos, 2) == 43.97 and round(mid_oos, 2) == 39.85 and round(high_oos, 2) == 29.95,
        f"OOS promoter impact verified ({zero_oos:.2f}% -> {mid_oos:.2f}% -> {high_oos:.2f}%, drop {zero_oos - high_oos:.2f} pp)"
    )

    sh104_dmg = conn.execute(
        "SELECT SUM(units_returned) FROM vw_return_diagnostics WHERE sku_id='SH-104' AND return_reason='Damaged in Transit'"
    ).fetchone()[0]
    assert_true(sh104_dmg == 140, f"SH-104 transit damage cluster verified ({sh104_dmg} units)")

    # 5. GenAI / memo outputs & HITL approval round-trip
    assert_true(MEMO_MD.exists() and QUEUE_JSON.exists(), "Weekly ops memo & HITL JSON exist")
    orig_queue_text = QUEUE_JSON.read_text(encoding="utf-8")
    q = json.loads(orig_queue_text)
    assert_true(len(q["actions"]) == 5, "HITL queue contains 5 items (Top-3 stockout + Aging + Return QA)")
    assert_true(all(a["status"] == "PENDING_REVIEW" for a in q["actions"]), "All drafts start in PENDING_REVIEW")

    try:
        subprocess.run(
            [sys.executable, str(ROOT / "genai" / "weekly_ops_memo.py"), "--approve", "ACT-01", "--reviewer", "Sumanta Pani"],
            check=True,
            capture_output=True,
        )
        updated = json.loads(QUEUE_JSON.read_text(encoding="utf-8"))
        act1 = next(a for a in updated["actions"] if a["action_id"] == "ACT-01")
        assert_true(act1["status"] == "APPROVED" and act1["approved_by"] == "Sumanta Pani", "HITL CLI --approve workflow verified")
    finally:
        QUEUE_JSON.write_text(orig_queue_text, encoding="utf-8")

    # 6. Dashboard self-contained HTML parity & branding check
    assert_true(ROOT_INDEX.exists() and DASH_HTML.exists(), "Both index.html and bi/command_center_dashboard.html exist")
    idx_sha = hashlib.sha256(ROOT_INDEX.read_bytes()).hexdigest()
    bi_sha = hashlib.sha256(DASH_HTML.read_bytes()).hexdigest()
    assert_true(idx_sha == bi_sha, f"index.html matches bi/command_center_dashboard.html (sha256:{idx_sha[:12]})")

    html = ROOT_INDEX.read_text(encoding="utf-8")
    assert_true("__EMBEDDED_OPS_DATA__" not in html, "Dashboard placeholder replaced with real SQL data")
    assert_true("RupeeRisk Ops: Context-Aware Distributor Triage" in html, "RupeeRisk Ops title present in index.html")
    assert_true("#f4f5f7" in html and "#0f3d5e" in html and "#b91c1c" in html and "#15803d" in html, "Light enterprise WBR palette tokens present")
    assert_true("AeroBuds Pro ANC" in html and "Kaveri Trade Hub" in html, "Dashboard embeds real SKU/distributor records")
    assert_true("https://github.com/sumantapani-pm/distributor-ops-command-center" in html, "Source Repo link present")
    assert_true("gstatic.com/antigravity" not in html, "Zero internal CDN dependencies in GitHub Pages index.html")

    # 7. README verified metrics check
    readme = README_MD.read_text(encoding="utf-8")
    for token in [
        "INR 223.85 Cr", "381,118", "9.20%", "29.04%", "7.08%",
        "94.86%", "75.56%", "40.89%", "14.02 pp", "43.97%", "39.85%", "29.95%",
        "2.85%", "INR 12.12 L", "140", "SH-104 GlideBot Vac S3", "D05 Kaveri Trade Hub",
        "Sumanta Pani", "archive/colab_starter/"
    ]:
        assert_true(token in readme, f"README contains verified token: {token}")

    conn.close()
    print("\nALL VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
