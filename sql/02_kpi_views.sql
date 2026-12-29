-- =============================================================================
-- Helio Retail Systems: Analytical KPI Views (ANSI / SQLite / Postgres-ready)
-- Tracks:
--   1. vw_weekly_exec_kpis        — Weekly executive scorecard
--   2. vw_distributor_scorecard   — Regional distributor SLA & inventory health
--   3. vw_aging_inventory_alerts  — Actionable 61-90d & 90+d overhang alerts
--   4. vw_promoter_funnel_summary — Footfall -> Engaged -> Demo -> Converted
--   5. vw_return_diagnostics      — Store-level return rates & damage clusters
--   6. vw_stockout_risk_ranked    — Composite risk score feeding GenAI triage
-- =============================================================================

DROP VIEW IF EXISTS vw_weekly_exec_kpis;
CREATE VIEW vw_weekly_exec_kpis AS
WITH inv AS (
    SELECT
        week_num,
        week_start,
        COUNT(*) AS sku_dist_pairs,
        SUM(stockout_flag) AS stockout_events,
        ROUND(100.0 * SUM(stockout_flag) / NULLIF(COUNT(*), 0), 2) AS stockout_rate_pct,
        SUM(lost_units_est) AS est_lost_units_inv,
        SUM(CASE WHEN aging_bucket = '90+d' THEN inventory_value_cost ELSE 0 END) AS aging_90plus_value,
        SUM(inventory_value_cost) AS total_inv_value
    FROM fact_weekly_inventory
    GROUP BY week_num, week_start
),
po AS (
    SELECT
        week_num,
        ROUND(100.0 * SUM(fulfilled_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS fill_rate_pct,
        ROUND(100.0 * SUM(otif_flag) / NULLIF(COUNT(*), 0), 2) AS otif_rate_pct,
        ROUND(AVG(delay_days), 2) AS avg_delay_days
    FROM fact_distributor_orders
    GROUP BY week_num
),
sales AS (
    SELECT
        week_num,
        SUM(sell_in_units) AS sell_in_units,
        SUM(sell_through_units) AS sell_through_units,
        ROUND(100.0 * SUM(sell_through_units) / NULLIF(SUM(sell_in_units), 0), 2) AS sell_through_rate_pct,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(gross_margin), 2) AS gross_margin
    FROM fact_sales_sellthrough
    GROUP BY week_num
),
pf AS (
    SELECT
        week_num,
        SUM(footfall) AS footfall,
        SUM(demo_count) AS demos,
        SUM(converted_units) AS converted_units,
        ROUND(100.0 * SUM(converted_units) / NULLIF(SUM(footfall), 0), 2) AS footfall_conversion_pct,
        ROUND(100.0 * SUM(converted_units) / NULLIF(SUM(demo_count), 0), 2) AS demo_to_sale_pct
    FROM fact_promoter_funnel
    GROUP BY week_num
),
ret AS (
    SELECT
        week_num,
        SUM(qty_returned) AS returned_units,
        ROUND(SUM(return_value), 2) AS return_value
    FROM fact_store_returns
    GROUP BY week_num
)
SELECT
    inv.week_num,
    inv.week_start,
    inv.stockout_rate_pct,
    inv.stockout_events,
    COALESCE(po.fill_rate_pct, 100.0) AS fill_rate_pct,
    COALESCE(po.otif_rate_pct, 100.0) AS otif_rate_pct,
    COALESCE(po.avg_delay_days, 0.0) AS avg_delay_days,
    sales.sell_in_units,
    sales.sell_through_units,
    sales.sell_through_rate_pct,
    sales.net_revenue,
    sales.gross_margin,
    inv.aging_90plus_value,
    ROUND(100.0 * inv.aging_90plus_value / NULLIF(inv.total_inv_value, 0), 2) AS aging_90plus_share_pct,
    pf.footfall_conversion_pct,
    pf.demo_to_sale_pct,
    COALESCE(ret.returned_units, 0) AS returned_units,
    ROUND(100.0 * COALESCE(ret.returned_units, 0) / NULLIF(sales.sell_through_units, 0), 2) AS return_rate_pct
FROM inv
LEFT JOIN po ON po.week_num = inv.week_num
LEFT JOIN sales ON sales.week_num = inv.week_num
LEFT JOIN pf ON pf.week_num = inv.week_num
LEFT JOIN ret ON ret.week_num = inv.week_num
ORDER BY inv.week_num;

DROP VIEW IF EXISTS vw_distributor_scorecard;
CREATE VIEW vw_distributor_scorecard AS
WITH inv AS (
    SELECT
        distributor_id,
        ROUND(100.0 * SUM(stockout_flag) / NULLIF(COUNT(*), 0), 2) AS stockout_rate_pct,
        SUM(lost_units_est) AS total_lost_units,
        ROUND(AVG(avg_inventory_age_days), 1) AS avg_inv_age_days
    FROM fact_weekly_inventory
    GROUP BY distributor_id
),
latest_inv AS (
    SELECT
        distributor_id,
        ROUND(SUM(inventory_value_cost), 2) AS latest_inv_value,
        ROUND(SUM(CASE WHEN aging_bucket = '90+d' THEN inventory_value_cost ELSE 0 END), 2) AS latest_aging_90plus_value
    FROM fact_weekly_inventory
    WHERE week_num = (SELECT MAX(week_num) FROM fact_weekly_inventory)
    GROUP BY distributor_id
),
po AS (
    SELECT
        distributor_id,
        COUNT(*) AS total_pos,
        ROUND(100.0 * SUM(fulfilled_qty) / NULLIF(SUM(ordered_qty), 0), 2) AS fill_rate_pct,
        ROUND(100.0 * SUM(otif_flag) / NULLIF(COUNT(*), 0), 2) AS otif_rate_pct,
        ROUND(AVG(delay_days), 2) AS avg_delay_days
    FROM fact_distributor_orders
    GROUP BY distributor_id
),
sales AS (
    SELECT
        distributor_id,
        SUM(sell_through_units) AS sell_through_units,
        ROUND(SUM(net_revenue), 2) AS net_revenue
    FROM fact_sales_sellthrough
    GROUP BY distributor_id
),
pf AS (
    SELECT
        distributor_id,
        ROUND(100.0 * SUM(converted_units) / NULLIF(SUM(demo_count), 0), 2) AS demo_to_sale_pct
    FROM fact_promoter_funnel
    GROUP BY distributor_id
),
ret AS (
    SELECT
        distributor_id,
        SUM(qty_returned) AS returned_units,
        ROUND(SUM(return_value), 2) AS return_value
    FROM fact_store_returns
    GROUP BY distributor_id
)
SELECT
    d.distributor_id,
    d.distributor_name,
    d.region,
    d.city,
    d.tier,
    d.sla_lead_time_days,
    inv.stockout_rate_pct,
    po.fill_rate_pct,
    po.otif_rate_pct,
    po.avg_delay_days,
    inv.total_lost_units,
    inv.avg_inv_age_days,
    li.latest_inv_value,
    li.latest_aging_90plus_value,
    sales.sell_through_units,
    sales.net_revenue,
    pf.demo_to_sale_pct,
    COALESCE(ret.returned_units, 0) AS returned_units,
    ROUND(100.0 * COALESCE(ret.returned_units, 0) / NULLIF(sales.sell_through_units, 0), 2) AS return_rate_pct
FROM dim_distributor d
LEFT JOIN inv ON inv.distributor_id = d.distributor_id
LEFT JOIN latest_inv li ON li.distributor_id = d.distributor_id
LEFT JOIN po ON po.distributor_id = d.distributor_id
LEFT JOIN sales ON sales.distributor_id = d.distributor_id
LEFT JOIN pf ON pf.distributor_id = d.distributor_id
LEFT JOIN ret ON ret.distributor_id = d.distributor_id
ORDER BY inv.stockout_rate_pct DESC;

DROP VIEW IF EXISTS vw_aging_inventory_alerts;
CREATE VIEW vw_aging_inventory_alerts AS
SELECT
    i.week_num,
    i.week_start,
    d.distributor_id,
    d.distributor_name,
    d.region,
    s.sku_id,
    s.sku_name,
    s.category,
    s.abc_tier,
    i.closing_stock,
    i.gross_demand_qty,
    ROUND(i.closing_stock / NULLIF(i.gross_demand_qty, 0.0), 1) AS weeks_of_cover,
    i.avg_inventory_age_days,
    i.aging_bucket,
    i.inventory_value_cost,
    CASE
        WHEN i.avg_inventory_age_days >= 90 AND i.inventory_value_cost >= 75000 THEN 'CRITICAL - Liquidate / Rebalance'
        WHEN i.avg_inventory_age_days >= 90 THEN 'HIGH - Bundle / Markdown'
        ELSE 'WATCH - Pause Replenishment'
    END AS alert_action
FROM fact_weekly_inventory i
JOIN dim_distributor d ON d.distributor_id = i.distributor_id
JOIN dim_sku s ON s.sku_id = i.sku_id
WHERE i.week_num = (SELECT MAX(week_num) FROM fact_weekly_inventory)
  AND i.aging_bucket IN ('61-90d', '90+d')
  AND i.closing_stock > 0
ORDER BY i.inventory_value_cost DESC;

DROP VIEW IF EXISTS vw_promoter_funnel_summary;
CREATE VIEW vw_promoter_funnel_summary AS
SELECT
    d.region,
    pf.category,
    SUM(pf.footfall) AS total_footfall,
    SUM(pf.engaged_count) AS total_engaged,
    SUM(pf.demo_count) AS total_demos,
    SUM(pf.converted_units) AS total_converted,
    ROUND(100.0 * SUM(pf.engaged_count) / NULLIF(SUM(pf.footfall), 0), 2) AS engage_rate_pct,
    ROUND(100.0 * SUM(pf.demo_count) / NULLIF(SUM(pf.engaged_count), 0), 2) AS demo_rate_pct,
    ROUND(100.0 * SUM(pf.converted_units) / NULLIF(SUM(pf.demo_count), 0), 2) AS demo_to_sale_pct,
    ROUND(100.0 * SUM(pf.converted_units) / NULLIF(SUM(pf.footfall), 0), 2) AS footfall_conversion_pct,
    ROUND(AVG(pf.oos_skus_encountered), 2) AS avg_oos_encountered
FROM fact_promoter_funnel pf
JOIN dim_distributor d ON d.distributor_id = pf.distributor_id
GROUP BY d.region, pf.category;

DROP VIEW IF EXISTS vw_return_diagnostics;
CREATE VIEW vw_return_diagnostics AS
SELECT
    d.distributor_id,
    d.distributor_name,
    d.region,
    s.sku_id,
    s.sku_name,
    r.return_reason,
    COUNT(*) AS rma_events,
    SUM(r.qty_returned) AS units_returned,
    ROUND(SUM(r.return_value), 2) AS total_return_value
FROM fact_store_returns r
JOIN dim_distributor d ON d.distributor_id = r.distributor_id
JOIN dim_sku s ON s.sku_id = r.sku_id
GROUP BY d.distributor_id, d.distributor_name, d.region, s.sku_id, s.sku_name, r.return_reason
ORDER BY total_return_value DESC;

-- Composite Stockout Risk Ranking (Trailing 4 Weeks) -> Feeds GenAI Weekly Ops Memo
DROP VIEW IF EXISTS vw_stockout_risk_ranked;
CREATE VIEW vw_stockout_risk_ranked AS
WITH max_wk AS (SELECT MAX(week_num) AS mw FROM fact_weekly_inventory),
recent_inv AS (
    SELECT
        i.distributor_id,
        i.sku_id,
        SUM(i.stockout_days) AS stockout_days_4w,
        SUM(i.lost_units_est) AS lost_units_4w,
        AVG(i.gross_demand_qty) AS avg_weekly_demand_4w,
        SUM(CASE WHEN i.week_num = (SELECT mw FROM max_wk) THEN i.closing_stock ELSE 0 END) AS current_on_hand,
        SUM(CASE WHEN i.week_num = (SELECT mw FROM max_wk) THEN i.in_transit_qty ELSE 0 END) AS current_in_transit,
        SUM(CASE WHEN i.week_num = (SELECT mw FROM max_wk) THEN i.safety_stock_qty ELSE 0 END) AS safety_stock_target
    FROM fact_weekly_inventory i, max_wk
    WHERE i.week_num >= max_wk.mw - 3
    GROUP BY i.distributor_id, i.sku_id
),
recent_po AS (
    SELECT
        p.distributor_id,
        p.sku_id,
        COUNT(*) AS po_count_6w,
        ROUND(100.0 * SUM(p.fulfilled_qty) / NULLIF(SUM(p.ordered_qty), 0), 1) AS fill_rate_6w_pct,
        ROUND(AVG(p.delay_days), 1) AS avg_delay_6w_days
    FROM fact_distributor_orders p, max_wk
    WHERE p.week_num >= max_wk.mw - 5
    GROUP BY p.distributor_id, p.sku_id
),
modal_reason AS (
    SELECT distributor_id, sku_id, delay_reason
    FROM (
        SELECT
            p.distributor_id,
            p.sku_id,
            p.delay_reason,
            COUNT(*) AS cnt,
            ROW_NUMBER() OVER (
                PARTITION BY p.distributor_id, p.sku_id
                ORDER BY COUNT(*) DESC, SUM(p.delay_days) DESC, p.delay_reason ASC
            ) AS rn
        FROM fact_distributor_orders p, max_wk
        WHERE p.week_num >= max_wk.mw - 5
          AND p.delay_reason <> 'None'
        GROUP BY p.distributor_id, p.sku_id, p.delay_reason
    ) t
    WHERE rn = 1
)
SELECT
    d.distributor_id,
    d.distributor_name,
    d.region,
    d.tier AS dist_tier,
    s.sku_id,
    s.sku_name,
    s.category,
    s.abc_tier,
    s.mrp,
    r.current_on_hand,
    r.current_in_transit,
    r.safety_stock_target,
    ROUND(r.avg_weekly_demand_4w, 1) AS avg_weekly_demand_4w,
    ROUND((r.current_on_hand + r.current_in_transit) / NULLIF(r.avg_weekly_demand_4w, 0.0), 2) AS total_weeks_of_cover,
    r.stockout_days_4w,
    r.lost_units_4w,
    ROUND(r.lost_units_4w * s.mrp, 0) AS est_revenue_at_risk_4w,
    COALESCE(po.fill_rate_6w_pct, 100.0) AS fill_rate_6w_pct,
    COALESCE(po.avg_delay_6w_days, 0.0) AS avg_delay_6w_days,
    COALESCE(mr.delay_reason, 'Buffer Depletion') AS primary_delay_reason,
    -- Composite risk score (0-100): weighs Hero tier, stockout days, low cover, revenue impact & fill rate gap
    ROUND(
        MIN(100.0,
            (CASE s.abc_tier WHEN 'A-Hero' THEN 25 WHEN 'B-Core' THEN 12 ELSE 4 END)
            + (r.stockout_days_4w * 1.9)
            + ((100.0 - COALESCE(po.fill_rate_6w_pct, 100.0)) * 0.48)
            + (CASE WHEN (r.current_on_hand / NULLIF(r.avg_weekly_demand_4w, 0.0)) < 0.8 THEN 22
                    WHEN (r.current_on_hand / NULLIF(r.avg_weekly_demand_4w, 0.0)) < 1.5 THEN 12 ELSE 0 END)
        ), 1
    ) AS risk_score
FROM recent_inv r
JOIN dim_distributor d ON d.distributor_id = r.distributor_id
JOIN dim_sku s ON s.sku_id = r.sku_id
LEFT JOIN recent_po po ON po.distributor_id = r.distributor_id AND po.sku_id = r.sku_id
LEFT JOIN modal_reason mr ON mr.distributor_id = r.distributor_id AND mr.sku_id = r.sku_id
ORDER BY risk_score DESC, est_revenue_at_risk_4w DESC;
