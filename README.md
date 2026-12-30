# RupeeRisk Ops

Context-Aware Distributor Triage & Revenue-at-Risk Engine

**[Live WBR Dashboard](https://sumantapani-pm.github.io/distributor-ops-command-center/)** | **[Case Study & PRD](docs/PRD_CASE_STUDY.md)** | **[W52 Ops Brief](genai/output/weekly_ops_memo_W52.md)** | **[SQL KPI Views](sql/02_kpi_views.sql)**

Origin / Phase 1 Discovery: [retail-pulse-ai](https://github.com/sumantapani-pm/retail-pulse-ai) · Portfolio Hub: [sumantapani-pm.github.io](https://sumantapani-pm.github.io/)

*Disclosure: Built on Helio Retail Systems (100% synthetic data, zero proprietary data); Sumanta Pani owns problem framing, SQL validation, and operational recommendations, with AI-assisted coding used during build.*

Counting raw stockout events in multi-tier retail distribution hides where revenue and field promoter ROI are actually lost, so RupeeRisk Ops converts weekly inventory, purchase order, sell-through, promoter funnel, and return logs into a SQL-backed Weekly Business Review (WBR) dashboard and human-reviewed triage queue. Across a 171,026-row synthetic retail star schema, it tracks INR 223.85 Cr in net sell-through revenue, a 9.20% overall stockout rate, and a 14.02 pp drop in promoter conversion when categories hit 3+ OOS SKUs.

**Tech Stack:** Python · SQLite · PostgreSQL · BigQuery · SQL KPI Views · Standalone HTML/JS · GitHub Pages

![RupeeRisk Ops Architecture Overview](docs/architecture_overview.svg)

---

## Context & My Role

I have spent 11+ years working in Indian retail, telecom, and distributor operations, running territories, distributor networks, and store teams. My strength sits on the business and operations side: framing the right problem, defining practical metrics, checking business logic, and designing weekly review workflows that teams actually use. I led those areas across this project family, with AI-assisted coding used to build the scripts and web pages. All numbers come from synthetic data (`Helio Retail Systems`), with zero employer or customer records used.

---

## FY26 Verified Headline Metrics (171,026-Row Synthetic Warehouse)

All figures below are computed directly from the 52-week SQLite star schema (`data/ops_command_center.db`, rebuilt deterministically via `python3 data/generate_dataset.py` with seed `20261229`).

| Metric | FY26 Value | Context / Breakdown |
| :--- | ---: | :--- |
| **Net Sell-Through Revenue** | **INR 223.85 Cr** | 381,118 units sold across 120 stores (`INR 92.17 Cr` gross margin) |
| **Overall Stockout Rate** | **9.20%** | **29.04%** Festive Peak (W42–W46) vs. **7.08%** non-festive |
| **PO Fill Rate** | **94.86%** | 13,772 distributor purchase orders (`92.00%` Festive W42–W46) |
| **OTIF Rate** | **75.56%** | `70.41%` Festive W42–W46; avg PO delay `1.06` days |
| **Demo-to-Sale Conversion** | **40.89%** | **14.02 pp drop at 3+ OOS SKUs** (`43.97%` -> `39.85%` -> `29.95%`) |
| **Store Return Rate** | **2.85%** | 9,247 RMA events (`10,878` units, `INR 6.30 Cr` value) |
| **90+d Aging Inventory (W52)** | **INR 12.12 L** | 450 units across 24 SKU-distributor pairs (`D02` and `D13`) |
| **Transit Damage Cluster** | **140 units** | `SH-104 GlideBot Vac S3` network-wide transit damage, led by `D05 Kaveri Trade Hub` (`72` units damaged + `44` packaging issues) |

<p><strong>Executive Overview (FY26 Stockouts, Fill Rate, Revenue &amp; Top Risk Pairs)</strong><br />
<img src="https://raw.githubusercontent.com/sumantapani-pm/distributor-ops-command-center/main/docs/screenshots/wbr-executive-overview.jpg" alt="RupeeRisk Ops Executive Overview" width="100%" /></p>

<p><strong>Distributor SLA Scorecard (15 Distributors Ranked by Risk &amp; OTIF)</strong><br />
<img src="https://raw.githubusercontent.com/sumantapani-pm/distributor-ops-command-center/main/docs/screenshots/wbr-distributor-scorecard.jpg" alt="RupeeRisk Ops Distributor Scorecard" width="100%" /></p>

<p><strong>Promoter Funnel, Aging Inventory &amp; Returns Diagnostics</strong><br />
<img src="https://raw.githubusercontent.com/sumantapani-pm/distributor-ops-command-center/main/docs/screenshots/wbr-funnel-aging-returns.jpg" alt="RupeeRisk Ops Funnel, Aging and Returns" width="100%" /></p>

<p><strong>Week 52 Human-in-the-Loop Triage Queue &amp; Draft Sign-Off</strong><br />
<img src="https://raw.githubusercontent.com/sumantapani-pm/distributor-ops-command-center/main/docs/screenshots/wbr-weekly-triage-hitl.jpg" alt="RupeeRisk Ops Weekly Triage HITL Console" width="100%" /></p>

### Key Weekly Business Review Takeaways

1. **Availability drives promoter conversion:** Across 19,552 store-category weeks, demo-to-sale conversion drops from **43.97%** (`0 OOS`) to **39.85%** (`1-2 OOS`) and **29.95%** (`3+ OOS`) — a **14.02 pp** decline.
2. **Festive peaks amplify supply bottlenecks:** During W42–W46, stockout rate quadruples compared to non-festive weeks (`29.04%` vs. `7.08%`) while OTIF slips to `70.41%`.
3. **Blanket aging holds need human review:** `PC-108 ScaleIQ Body Analyzer` at `D13 Vindhya Wholesale Grid` recorded 24 stockout days over 4 weeks despite a `100.0%` PO fill rate because an automated aging freeze paused replenishment too early.
4. **Return diagnostics pinpoint lane issues:** `SH-104 GlideBot Vac S3` accounts for **140 transit-damaged units** across the network, led by `D05 Kaveri Trade Hub`, calling for a carton and carrier audit rather than a blanket SKU markdown.

---

## Architecture

```text
data/generate_dataset.py (Python stdlib, seed 20261229, 171,026 rows, 52 ISO weeks)
        |
        v
Star-Schema Warehouse (PostgreSQL 15+ / BigQuery DDL + local SQLite mirror)
  4 Dimensions: dim_date (364), dim_sku (36), dim_distributor (15), dim_store (120)
  5 Facts:      fact_weekly_inventory (28,080), fact_distributor_orders (13,772),
                fact_sales_sellthrough (99,840), fact_promoter_funnel (19,552),
                fact_store_returns (9,247)
        |
        v
6 Analytical SQL KPI Views (sql/02_kpi_views.sql)
  vw_weekly_exec_kpis, vw_distributor_scorecard, vw_aging_inventory_alerts,
  vw_promoter_funnel_summary, vw_return_diagnostics, vw_stockout_risk_ranked
        |
   +----+------------------------------------+
   v                                         v
Enterprise WBR Dashboard                  Weekly Ops Memo & HITL Queue
(index.html / bi/command_center_          (genai/weekly_ops_memo.py ->
 dashboard.html + Power BI / Looker        optional Gemini/OpenAI API or
 Studio DAX & calculated fields guide)     deterministic SQL-grounded engine)
```

---

## Repository Structure

```text
distributor-ops-command-center/
├── index.html                        # Standalone light enterprise WBR dashboard (GitHub Pages root)
├── README.md                         # Project overview & verified FY26 KPI summary
├── .gitignore                        # Excludes generated SQLite binary & raw CSVs
├── data/
│   ├── generate_dataset.py           # Deterministic 171,026-row star-schema generator
│   └── dataset_manifest.json         # Seed, table counts & modeled operational scenarios
├── sql/
│   ├── 01_schema_postgres.sql        # PostgreSQL 15+ DDL & indexes
│   ├── 01_schema_bigquery.sql        # Partitioned & clustered BigQuery DDL
│   └── 02_kpi_views.sql              # 6 analytical KPI & risk-ranking SQL views
├── bi/
│   ├── command_center_dashboard.html # Identical copy of root index.html
│   ├── export_dashboard_data.py      # SQLite -> JSON aggregate exporter
│   ├── dashboard_compact.json        # Real SQL-aggregated payload embedded in dashboard
│   └── powerbi_looker_guide.md       # Power BI DAX & Looker Studio field definitions
├── genai/
│   ├── weekly_ops_memo.py            # Weekly ops memo & HITL action queue generator
│   ├── sop_playbook.md               # Escalation SLA matrix & review controls
│   └── output/
│       ├── weekly_ops_memo_W52.md    # Generated Week 52 WBR memo
│       └── hitl_action_queue.json    # Structured 5-item HITL review queue
├── docs/
│   └── PRD_CASE_STUDY.md             # 1-page PRD / Case Study (GitHub ready)
├── tests/
│   └── verify_pipeline.py            # Automated data, SQL, anomaly & HITL verification
└── archive/
    └── colab_starter/                # Retired 8,640-row starter notebook, charts & sample memo
```

---

## Reproduce Locally (Zero External Python Dependencies)

Heavy generated binaries (`data/ops_command_center.db`, `data/raw/*.csv`, and `bi/dashboard_data.json`) are excluded via `.gitignore` and rebuild deterministically from code:

```bash
# 1. Rebuild the 171,026-row synthetic CSVs and SQLite warehouse
python3 data/generate_dataset.py

# 2. Regenerate the Week 52 WBR memo and HITL review queue
python3 genai/weekly_ops_memo.py

# Optional live LLM mode (uses stdlib urllib, falls back to SQL-grounded engine if unset)
# export GEMINI_API_KEY="your-key"   # or OPENAI_API_KEY
# python3 genai/weekly_ops_memo.py

# 3. Demo human-in-the-loop CLI sign-off
python3 genai/weekly_ops_memo.py --approve ACT-01 --reviewer "Sumanta Pani"

# 4. Re-export SQL aggregates for the dashboard
python3 bi/export_dashboard_data.py

# 5. Run end-to-end verification tests
python3 tests/verify_pipeline.py
```

---

## Methodology, Ownership & Archive Note

- **Synthetic Data Disclosure:** All distributor names, store records, SKUs, POs, promoter logs, and INR figures represent **Helio Retail Systems (100% synthetic data, zero proprietary employer or customer data)**.
- **Ownership & AI Disclosure:** Problem framing, KPI definitions, SQL validation, and operational recommendations are owned and reviewed by **Sumanta Pani**, with AI-assisted coding used during build.
- **Retired Starter Version:** The initial 8,640-row Google Colab prototype (`INR 8.76 Cr` illustrative run) is preserved under [`archive/colab_starter/`](archive/colab_starter/) for version history only. Do not compare archive figures against the active 171,026-row FY26 warehouse (`INR 223.85 Cr`).
