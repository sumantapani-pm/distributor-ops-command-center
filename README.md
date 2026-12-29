# RupeeRisk Ops: Context-Aware Distributor Triage & Revenue-at-Risk Engine


An end-to-end retail and distributor operations analytics project built with Python, SQLite (MySQL-compatible SQL), Matplotlib, and automated weekly risk memo generation. Built entirely on **100% synthetic data** (zero proprietary company data) to model multi-distributor inventory shortages, fill rates, promoter conversion, and revenue at risk.

## Why I Built This
Across 11+ years in commercial and retail operations (scaling multi-unit teams and distributor networks across consumer electronics and retail), stockouts rarely hurt equally across SKUs. Tracking only stockout count hides where money is actually lost. This project translates daily operations logs into decision-ready KPIs and a human-in-the-loop weekly risk memo.

## Key Business Insight (180-Day Synthetic Run)
Total estimated revenue at risk across all 6 SKUs: **INR 876.06 Lakhs (INR 8.76 Crore)**.

| SKU ID | Product | Category | Lost Units | Est. Lost Revenue (INR) | Stockout Rate (%) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| SKU102 | Phone Pro 256GB | Smartphone | 1,172 | 2,81,28,000 | 33.8% |
| SKU101 | Phone A1 128GB | Smartphone | 1,889 | 2,73,90,500 | 34.4% |
| SKU105 | Tablet Core | Tablet | 999 | 1,64,83,500 | 36.1% |
| SKU103 | Smart Band X | Wearable | 2,044 | 61,29,956 | 32.8% |
| SKU104 | Earbuds Lite | Audio | 2,978 | 59,53,022 | 35.2% |
| SKU106 | Power Bank 20K | Accessory | 2,349 | 35,21,151 | 32.7% |

**Decision takeaway:** **Earbuds Lite** recorded the highest missed unit count (2,978 units), yet **Phone Pro 256GB** drove nearly 4.7x more estimated lost revenue (INR 281.28 Lakhs) on only 1,172 missed units. Prioritizing replenishment by **lost revenue impact** rather than raw stockout frequency protects far more top-line value.

## Charts

<img src="https://raw.githubusercontent.com/sumantapani-pm/distributor-ops-command-center/main/chart_stockout_by_distributor.png" alt="Distributor Stockout Rate" width="100%">

<img src="https://raw.githubusercontent.com/sumantapani-pm/distributor-ops-command-center/main/chart_lost_revenue_by_sku.png" alt="Estimated Lost Revenue by SKU" width="100%">



## Repository Contents
- `01_distributor_ops_command_center.ipynb` : Google Colab notebook generating synthetic data (8 distributors, 6 SKUs, 180 days = 8,640 rows), SQLite KPI queries, charts, and automated weekly ops memo.
- `chart_stockout_by_distributor.png` : High-risk distributor view by stockout rate.
- `chart_lost_revenue_by_sku.png` : Revenue at risk by SKU (INR Lakhs).
- `weekly_ops_memo_sample.txt` : Draft weekly leadership risk memo requiring human review before action.

## Methodology & Transparency
- **Data:** 100% synthetic (generated with fixed seed `42` in Python for reproducibility). No real employer or distributor data was used.
- **SQL layer:** Uses Python's built-in `sqlite3` for zero-setup portability in Colab; query syntax (`SELECT`, `JOIN`, `GROUP BY`, `ORDER BY`) transfers directly to MySQL.
- **AI-assisted workflow:** Developed using AI-assisted coding (Gemini / Google Colab). Problem framing, KPI definitions, SQL logic validation, and operational recommendations are owned and reviewed by me.

## Planned Next Steps
1. Add distributor-level lead-time and safety-stock simulation to test reorder thresholds.
2. Add an interactive dashboard layer (Google Looker Studio / Power BI Desktop).
3. Integrate human-verified replenishment tracking before closing stockout alerts.

