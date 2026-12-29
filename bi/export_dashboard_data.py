#!/usr/bin/env python3
"""
Exports compact, real SQL-aggregated JSON payloads from ops_command_center.db
for the interactive HTML BI Command Center dashboard.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "ops_command_center.db"
SQL_VIEWS = ROOT_DIR / "sql" / "02_kpi_views.sql"
QUEUE_PATH = ROOT_DIR / "genai" / "output" / "hitl_action_queue.json"
OUT_PATH = ROOT_DIR / "bi" / "dashboard_data.json"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SQL_VIEWS.read_text(encoding="utf-8"))

    weekly_all = [dict(r) for r in conn.execute("SELECT * FROM vw_weekly_exec_kpis ORDER BY week_num")]

    # Weekly by region for dynamic region filtering
    weekly_by_region = [dict(r) for r in conn.execute("""
        WITH inv AS (
            SELECT i.week_num, d.region,
                   SUM(i.stockout_flag) AS stockout_events,
                   COUNT(*) AS pairs,
                   SUM(CASE WHEN i.aging_bucket='90+d' THEN i.inventory_value_cost ELSE 0 END) AS aging_90plus_value,
                   SUM(i.inventory_value_cost) AS total_inv_value
            FROM fact_weekly_inventory i
            JOIN dim_distributor d ON d.distributor_id = i.distributor_id
            GROUP BY i.week_num, d.region
        ),
        po AS (
            SELECT p.week_num, d.region,
                   SUM(p.fulfilled_qty) AS fulfilled_qty,
                   SUM(p.ordered_qty) AS ordered_qty,
                   SUM(p.otif_flag) AS otif_cnt,
                   COUNT(*) AS po_cnt
            FROM fact_distributor_orders p
            JOIN dim_distributor d ON d.distributor_id = p.distributor_id
            GROUP BY p.week_num, d.region
        ),
        sales AS (
            SELECT s.week_num, d.region,
                   SUM(s.sell_in_units) AS sell_in_units,
                   SUM(s.sell_through_units) AS sell_through_units,
                   ROUND(SUM(s.net_revenue), 2) AS net_revenue,
                   ROUND(SUM(s.gross_margin), 2) AS gross_margin
            FROM fact_sales_sellthrough s
            JOIN dim_distributor d ON d.distributor_id = s.distributor_id
            GROUP BY s.week_num, d.region
        ),
        pf AS (
            SELECT f.week_num, d.region,
                   SUM(f.footfall) AS footfall,
                   SUM(f.engaged_count) AS engaged,
                   SUM(f.demo_count) AS demos,
                   SUM(f.converted_units) AS converted
            FROM fact_promoter_funnel f
            JOIN dim_distributor d ON d.distributor_id = f.distributor_id
            GROUP BY f.week_num, d.region
        ),
        ret AS (
            SELECT r.week_num, d.region,
                   SUM(r.qty_returned) AS returned_units,
                   ROUND(SUM(r.return_value), 2) AS return_value
            FROM fact_store_returns r
            JOIN dim_distributor d ON d.distributor_id = r.distributor_id
            GROUP BY r.week_num, d.region
        )
        SELECT inv.week_num, inv.region, inv.stockout_events, inv.pairs,
               inv.aging_90plus_value, inv.total_inv_value,
               COALESCE(po.fulfilled_qty, 0) AS fulfilled_qty,
               COALESCE(po.ordered_qty, 0) AS ordered_qty,
               COALESCE(po.otif_cnt, 0) AS otif_cnt,
               COALESCE(po.po_cnt, 0) AS po_cnt,
               COALESCE(sales.sell_in_units, 0) AS sell_in_units,
               COALESCE(sales.sell_through_units, 0) AS sell_through_units,
               COALESCE(sales.net_revenue, 0) AS net_revenue,
               COALESCE(sales.gross_margin, 0) AS gross_margin,
               COALESCE(pf.footfall, 0) AS footfall,
               COALESCE(pf.engaged, 0) AS engaged,
               COALESCE(pf.demos, 0) AS demos,
               COALESCE(pf.converted, 0) AS converted,
               COALESCE(ret.returned_units, 0) AS returned_units,
               COALESCE(ret.return_value, 0) AS return_value
        FROM inv
        LEFT JOIN po ON po.week_num = inv.week_num AND po.region = inv.region
        LEFT JOIN sales ON sales.week_num = inv.week_num AND sales.region = inv.region
        LEFT JOIN pf ON pf.week_num = inv.week_num AND pf.region = inv.region
        LEFT JOIN ret ON ret.week_num = inv.week_num AND ret.region = inv.region
        ORDER BY inv.week_num, inv.region
    """)]

    dist_scorecard = [dict(r) for r in conn.execute("SELECT * FROM vw_distributor_scorecard")]

    category_summary = [dict(r) for r in conn.execute("""
        SELECT sk.category,
               SUM(st.sell_through_units) AS units,
               ROUND(SUM(st.net_revenue), 2) AS revenue,
               ROUND(SUM(st.gross_margin), 2) AS margin,
               SUM(st.lost_sales_units) AS lost_units
        FROM fact_sales_sellthrough st
        JOIN dim_sku sk ON sk.sku_id = st.sku_id
        GROUP BY sk.category
        ORDER BY revenue DESC
    """)]

    aging_buckets_region = [dict(r) for r in conn.execute("""
        SELECT d.region, i.aging_bucket,
               COUNT(*) AS sku_dist_cnt,
               SUM(i.closing_stock) AS units,
               ROUND(SUM(i.inventory_value_cost), 2) AS value_cost
        FROM fact_weekly_inventory i
        JOIN dim_distributor d ON d.distributor_id = i.distributor_id
        WHERE i.week_num = (SELECT MAX(week_num) FROM fact_weekly_inventory)
        GROUP BY d.region, i.aging_bucket
    """)]

    aging_alerts = [dict(r) for r in conn.execute("SELECT * FROM vw_aging_inventory_alerts LIMIT 15")]

    funnel_oos_impact = [dict(r) for r in conn.execute("""
        SELECT
            CASE WHEN oos_skus_encountered = 0 THEN '0 OOS'
                 WHEN oos_skus_encountered BETWEEN 1 AND 2 THEN '1-2 OOS'
                 ELSE '3+ OOS' END AS oos_band,
            COUNT(*) AS observations,
            SUM(demo_count) AS demos,
            SUM(converted_units) AS converted,
            ROUND(100.0 * SUM(converted_units) / NULLIF(SUM(demo_count), 0), 2) AS demo_to_sale_pct
        FROM fact_promoter_funnel
        GROUP BY oos_band
        ORDER BY MIN(oos_skus_encountered)
    """)]

    funnel_by_region = [dict(r) for r in conn.execute("SELECT * FROM vw_promoter_funnel_summary")]

    return_reasons = [dict(r) for r in conn.execute("""
        SELECT return_reason, COUNT(*) AS events, SUM(qty_returned) AS units,
               ROUND(SUM(return_value), 2) AS value
        FROM fact_store_returns
        GROUP BY return_reason
        ORDER BY value DESC
    """)]

    top_return_clusters = [dict(r) for r in conn.execute("SELECT * FROM vw_return_diagnostics LIMIT 10")]
    top_risks = [dict(r) for r in conn.execute("SELECT * FROM vw_stockout_risk_ranked LIMIT 12")]

    meta = {
        "total_rows": sum(
            conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in [
                "dim_date", "dim_sku", "dim_distributor", "dim_store",
                "fact_weekly_inventory", "fact_distributor_orders",
                "fact_sales_sellthrough", "fact_promoter_funnel", "fact_store_returns"
            ]
        ),
        "weeks": 52,
        "distributors": 15,
        "stores": 120,
        "skus": 36,
        "date_range": "Dec 29, 2025 – Dec 27, 2026",
    }
    conn.close()

    queue_data = json.loads(QUEUE_PATH.read_text(encoding="utf-8")) if QUEUE_PATH.exists() else {"actions": []}

    payload = {
        "meta": meta,
        "weekly_all": weekly_all,
        "weekly_by_region": weekly_by_region,
        "dist_scorecard": dist_scorecard,
        "category_summary": category_summary,
        "aging_buckets_region": aging_buckets_region,
        "aging_alerts": aging_alerts,
        "funnel_oos_impact": funnel_oos_impact,
        "funnel_by_region": funnel_by_region,
        "return_reasons": return_reasons,
        "top_return_clusters": top_return_clusters,
        "top_risks": top_risks,
        "hitl_queue": queue_data,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    size_kb = round(OUT_PATH.stat().st_size / 1024, 1)
    print(f"Exported {OUT_PATH.relative_to(ROOT_DIR)} ({size_kb} KB)")


if __name__ == "__main__":
    main()
