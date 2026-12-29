# Power BI & Looker Studio Setup Guide

This guide connects the SQL star schema (`ops_analytics` in PostgreSQL 15+ or BigQuery) directly to **Power BI** or **Looker Studio** to replicate the interactive HTML Command Center (`bi/command_center_dashboard.html`).

---

## 1. Star-Schema Data Model Relationships

```
dim_date (date_key / week_start) ── 1:* ──┐
dim_sku (sku_id)                 ── 1:* ──┼── fact_weekly_inventory
dim_distributor (distributor_id) ── 1:* ──┼── fact_distributor_orders
dim_store (store_id)             ── 1:* ──┼── fact_sales_sellthrough
                                          ├── fact_promoter_funnel (joins dim_date, dim_store, dim_distributor)
                                          └── fact_store_returns
```

*Set all relationship cross-filter directions to **Single (Dimension → Fact)** to prevent ambiguous paths.*

---

## 2. Power BI DAX Measures

```dax
Stockout Rate % =
DIVIDE(
    SUM(fact_weekly_inventory[stockout_flag]),
    COUNTROWS(fact_weekly_inventory),
    0
)

PO Fill Rate % =
DIVIDE(
    SUM(fact_distributor_orders[fulfilled_qty]),
    SUM(fact_distributor_orders[ordered_qty]),
    0
)

OTIF Rate % =
DIVIDE(
    SUM(fact_distributor_orders[otif_flag]),
    COUNTROWS(fact_distributor_orders),
    0
)

Sell-Through Rate % =
DIVIDE(
    SUM(fact_sales_sellthrough[sell_through_units]),
    SUM(fact_sales_sellthrough[sell_in_units]),
    0
)

Demo-to-Sale % =
DIVIDE(
    SUM(fact_promoter_funnel[converted_units]),
    SUM(fact_promoter_funnel[demo_count]),
    0
)

Return Rate % =
DIVIDE(
    SUM(fact_store_returns[qty_returned]),
    SUM(fact_sales_sellthrough[sell_through_units]),
    0
)

Aging 90+d Value (Latest Week) =
VAR MaxWk = MAX(fact_weekly_inventory[week_num])
RETURN
CALCULATE(
    SUM(fact_weekly_inventory[inventory_value_cost]),
    fact_weekly_inventory[week_num] = MaxWk,
    fact_weekly_inventory[aging_bucket] = "90+d"
)

Gross Margin % =
DIVIDE(
    SUM(fact_sales_sellthrough[gross_margin]),
    SUM(fact_sales_sellthrough[net_revenue]),
    0
)
```

---

## 3. Looker Studio Calculated Fields (BigQuery Native Connector)

Connect BigQuery views (`vw_weekly_exec_kpis`, `vw_distributor_scorecard`, `vw_aging_inventory_alerts`, `vw_promoter_funnel_summary`, `vw_return_diagnostics`, `vw_stockout_risk_ranked`) directly as separate data sources, and add:

| Field Name | Formula | Display Format |
| :--- | :--- | :--- |
| `Stockout Rate` | `SUM(stockout_events) / NULLIF(SUM(sku_dist_pairs), 0)` | Percent (2 dp) |
| `PO Fill Rate` | `SUM(fulfilled_qty) / NULLIF(SUM(ordered_qty), 0)` | Percent (2 dp) |
| `Demo to Sale` | `SUM(converted_units) / NULLIF(SUM(demo_count), 0)` | Percent (2 dp) |
| `Return Rate` | `SUM(qty_returned) / NULLIF(SUM(sell_through_units), 0)` | Percent (2 dp) |
| `OOS Severity Band` | `CASE WHEN oos_skus_encountered = 0 THEN "0 OOS" WHEN oos_skus_encountered <= 2 THEN "1-2 OOS" ELSE "3+ OOS" END` | Text |

---

## 4. Recommended 4-Page Layout
1. **Executive Overview:** 6 KPI scorecards + Dual-axis weekly Stockout vs. Fill Rate trend (Festive W42–46 reference band) + Category Revenue/Lost Sales + Top-6 Risk Table.
2. **Distributor SLA Scorecard:** Sortable matrix with conditional formatting (Red >12% stockout / <92% fill rate) + click-to-cross-filter region slicer.
3. **Funnel, Aging & Returns:** Funnel chart (Footfall → Engaged → Demo → Sale), OOS Impact bar chart, Stacked Regional Aging Buckets, Return Root-Cause Pareo, and `SH-104` RMA Drilldown.
4. **Weekly Triage & Human Review:** Review `genai/output/weekly_ops_memo_W52.md` alongside the standalone WBR dashboard (`index.html` / `bi/command_center_dashboard.html`) so reviewers sign off on drafts before dispatch.
