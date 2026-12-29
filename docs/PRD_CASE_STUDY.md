# PRD & Case Study: RupeeRisk Ops: Context-Aware Distributor Triage & Revenue-at-Risk Engine

> **Disclosure:** **Helio Retail Systems (100% synthetic data, zero proprietary employer or customer data).** Problem framing, SQL validation, and operational recommendations are owned and reviewed by **Sumanta Pani**, with AI-assisted coding used during build.  
> **Live Dashboard:** [GitHub Pages WBR Dashboard](https://sumantapani-pm.github.io/distributor-ops-command-center/) · **Source Repo:** [sumantapani-pm/distributor-ops-command-center](https://github.com/sumantapani-pm/distributor-ops-command-center) · **Weekly Memo:** [weekly_ops_memo_W52.md](../genai/output/weekly_ops_memo_W52.md) · **SQL Views:** [02_kpi_views.sql](../sql/02_kpi_views.sql)

---

## 1. Problem Statement

Multi-tier retail and consumer-electronics networks often rely on fragmented spreadsheets for distributor stock, PO delays, store returns, and promoter sales. Counting raw stockout events treats a slow accessory the same as a high-value Hero SKU, hides why fill rates slipped, and misses how shelf gaps reduce field promoter conversion.

**Objective:** Build a reproducible Weekly Business Review (WBR) system linking a normalized SQL warehouse, a light enterprise dashboard, and a human-reviewed triage queue so supply chain leads act on revenue at risk rather than alert volume.

---

## 2. Architecture & Data Model

```text
data/generate_dataset.py (Python stdlib, seed 20261229, 171,026 rows, 52 ISO weeks)
        |
        v
Star-Schema Warehouse (PostgreSQL 15+ / BigQuery DDL + SQLite mirror)
  Dimensions: dim_date (364), dim_sku (36), dim_distributor (15), dim_store (120)
  Facts:      weekly_inventory (28,080), distributor_orders (13,772),
              sales_sellthrough (99,840), promoter_funnel (19,552), store_returns (9,247)
        |
        v
6 Analytical SQL KPI Views -> Enterprise WBR Dashboard (index.html / Power BI / Looker Studio)
                           -> Weekly Memo & HITL Queue (PENDING_REVIEW -> APPROVED / ESCALATED)
```

---

## 3. Verified FY26 KPI Baseline (Synthetic Dataset)

| KPI | Definition / Source | FY26 Actual | Festive (W42–W46) | Target SLA |
| :--- | :--- | ---: | ---: | :--- |
| **Net Sell-Through Revenue** | `SUM(net_revenue)` (`381,118` units) | **INR 223.85 Cr** | Surge wave | Growth |
| **Stockout Rate** | `stockout_flag / total_sku_dist_pairs` | **9.20%** | **29.04%** | <= 5.0% |
| **PO Fill Rate** | `fulfilled_qty / ordered_qty` | **94.86%** | **92.00%** | >= 95.0% |
| **OTIF Rate** | `otif_flag / total_pos` | **75.56%** | **70.41%** | >= 80.0% |
| **Demo-to-Sale Conversion** | `converted_units / demo_count` | **40.89%** | Drops on OOS | >= 42.0% |
| **Store Return Rate** | `qty_returned / sell_through_units` | **2.85%** | `INR 6.30 Cr` RMA | <= 2.5% |
| **90+d Aging Inventory (W52)** | Cost value where `aging_bucket = '90+d'` | **INR 12.12 L** | 450 units / 24 pairs | < 1.5% share |

---

## 4. Operational Findings from the Synthetic Warehouse

1. **Promoter conversion drops 14.02 pp under severe OOS:** Across `19,552` store-category weeks, demo-to-sale conversion falls from **43.97%** (`0 OOS`) to **39.85%** (`1-2 OOS`) and **29.95%** (`3+ OOS`).
2. **Festive peak stresses replenishment:** Non-festive stockout rate averages **7.08%**, rising to **29.04%** during W42–W46 as fill rate softens to **92.00%** and OTIF falls to **70.41%**.
3. **Top-3 W52 stockout risks flagged in the triage queue:**
   - `ACT-01 (P1)` **PA-101 VoltPack 20000mAh PD at Brahmaputra Trade Point (East):** Risk `78.4/100`, 0 on-hand, 102 in transit (`Logistics Delay`, 7.3d avg delay), `INR 1.02 L` 4w revenue at risk.
   - `ACT-02 (P1)` **PC-103 HydroFloss Oral Jet at Aravalli Trade Links (North):** Risk `75.4/100`, 9 OOS days, `INR 2.36 L` 4w revenue at risk (`Forecast Spike`).
   - `ACT-03 (P2)` **PC-108 ScaleIQ Body Analyzer at Vindhya Wholesale Grid (Central):** Risk `71.6/100`, 24 OOS days despite `100.0%` PO fill rate due to an automated aging freeze pausing reorders too early.
4. **Aging overhang and transit damage:** `INR 12.12 L` in `90+d` aging stock sits concentrated at `D02 Aravalli Trade Links` and `D13 Vindhya Wholesale Grid` (`AW-108 FitRing Sleep Track`, 166–173d). Network-wide, **140 units** of `SH-104 GlideBot Vac S3` were returned as transit-damaged, led by `D05 Kaveri Trade Hub` (`72` units damaged + `44` packaging issues).

---

## 5. Human-in-the-Loop Triage Controls

- **SQL-grounded context:** Draft memos and emails cite only pre-aggregated JSON outputs from verified SQL views.
- **Explicit reviewer approval:** Items start in `PENDING_REVIEW` and cannot execute unattended; reviewers edit copy, adjust recommended buffer PO quantities, and record **Approve** or **Escalate** status via the WBR dashboard or CLI (`--approve ACT-01 --reviewer "Sumanta Pani"`).

---

## 6. Before vs. After Impact *(Modeled Benchmarks)*

> *Note: Values below are modeled targets derived from the synthetic dataset and multi-tier retail workflows, not historical employer results.*

| Operational Dimension | Before (Spreadsheet-Led) | After (RupeeRisk Ops WBR + HITL) | Modeled Change |
| :--- | :--- | :--- | :--- |
| **Weekly Triage Prep Time** | ~6–8 hrs manual joins & emails | ~35–45 mins human review & sign-off | ~85% less prep time |
| **Stockout Risk Detection** | 5–7 days post-week close | Next-day Monday 09:00 refresh | 4–6 days earlier |
| **Peak Hero Stockout Rate** | 29.04% (Festive W42–46 baseline) | 14–16% target with pre-peak split POs | 45–50% lower peak OOS |
| **Demo-to-Sale Recovery** | 29.95% in 3+ OOS categories | 39.85%–43.97% target band | +4 to +10 pp lift |
| **Aging & RMA Escalation** | Quarterly warehouse review | Weekly automated alert & QA audit note | 60+ days faster |

---

## 7. Next Steps

1. Schedule daily PostgreSQL or BigQuery incremental loads with dbt null/invariant tests.
2. Connect approved `hitl_action_queue.json` entries to Slack approval modals and draft-PO webhooks.
3. Log reviewer edits against initial drafts to tune safety-stock thresholds by category and zone.
