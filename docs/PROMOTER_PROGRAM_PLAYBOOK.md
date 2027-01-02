# Promoter Management Program (PMP) Operating Playbook

**Offline Retail Execution Architecture | Xiaomi Technology India Pvt. Ltd. (Aug 2020 - Sep 2022) | Kolkata Territory**

**Live Visual Playbook:** [pmp-playbook.html](https://sumantapani-pm.github.io/distributor-ops-command-center/pmp-playbook.html) · **Live WBR Dashboard:** [RupeeRisk Ops](https://sumantapani-pm.github.io/distributor-ops-command-center/) · **Source Repo:** [sumantapani-pm/distributor-ops-command-center](https://github.com/sumantapani-pm/distributor-ops-command-center)

## 1. Executive Summary & Verified 60-Day Impact

| Program Attribute | Verified Scope |
| :--- | :--- |
| **Territory** | Kolkata |
| **Scope** | 30+ High-Volume Retail Stores, 8 Distributors, 60+ Field Workforce |
| **Pilot Window** | 60 Days |
| **Scale** | Adopted Across Adjacent Zones |

### Verified 60-Day Pilot Outcomes

| Metric | Verified Lift | Operational Driver |
| :--- | ---: | :--- |
| **Store Conversions** | **+15%** | Daily footfall-to-conversion governance across 30+ high-volume counters |
| **SKU-Wise Upselling** | **+20%** | Structured pitch and attach benchmarks lifting ASP mix |
| **CRM Engagement** | **+18%** | Store-level CRM / FFM logging discipline audited weekly |
| **Promoter Attrition** | **-30%** | Quality-linked tiered incentive model replacing volume-only payouts |

## 2. Real-World 4-Phase Execution Loop (Weeks 1-8+)

```mermaid
flowchart LR
    P1["Phase 1 (Weeks 1-2): Store-Level Diagnostic Audit - 30+ stores, behavior, CRM compliance, pitch consistency"]
    P2["Phase 2 (Weeks 2-4): Weekly Excel-CRM KPI Spine - CRM / FFM exports synced to FCR, SKU upsell, NPS"]
    P3["Phase 3 (Weeks 4-6): Enablement & Tiered Incentives - Digital training module and quality-weighted payout"]
    P4["Phase 4 (Weeks 6-8+): Governance & Cross-Zone Scale - Weekly review cadence, coaching, adjacent-zone rollout"]

    P1 --> P2 --> P3 --> P4
```

1. **Phase 1 (Weeks 1-2) - Store-Level Diagnostic Audit:** Audited 30+ high-volume stores across Kolkata Territory on promoter floor behavior, assisted engagement quality, CRM / FFM compliance, and demo pitch consistency.
2. **Phase 2 (Weeks 2-4) - Weekly Excel-CRM KPI Spine:** Consolidated daily store CRM / FFM exports into a standardized weekly Excel KPI scorecard tracking Footfall-to-Conversion Ratio (FCR), SKU-wise upsell mix, and point-of-sale NPS.
3. **Phase 3 (Weeks 4-6) - Enablement & Tiered Incentives:** Rolled out a digital training and product-knowledge assessment module paired with a quality-weighted tiered incentive payout structure.
4. **Phase 4 (Weeks 6-8+) - Governance & Cross-Zone Scale:** Institutionalized a weekly review cadence with targeted bottom-quartile coaching and replicated the validated 60-day framework across adjacent retail zones.

## 3. Operating Rhythm & Incentive Realignment

### Field Governance Cadence

| Cadence | Operational Focus | Execution Artifacts |
| :--- | :--- | :--- |
| **Daily** | Floor traffic and capture discipline | Daily footfall count, assisted demo pitches, and mandatory CRM / FFM sell-out logging before store close |
| **Weekly** | Performance variance and coaching | Store-promoter Excel KPI scorecard reconciliation, conversion and SKU upsell variance review, and bottom-quartile floor coaching |
| **Monthly** | Payout audit and regional alignment | Quality-tiered incentive compliance audit, promoter motivation and attrition check-in, and regional best-practice sync |

### Incentive Model Shift

| Dimension | Legacy Volume-Only Model | PMP Quality-Weighted Tier Model |
| :--- | :--- | :--- |
| **Payout Basis** | Raw unit sell-out slabs only | Conversion gate + SKU upsell mix + CRM hygiene + NPS threshold |
| **Floor Behavior** | Promoters push low-effort SKUs without structured demos | Structured needs discovery, attach pitching, and consistent product demos |
| **Data Hygiene** | Irregular CRM / FFM sell-out capture | Mandatory daily CRM / FFM logging tied to tier qualification |
| **Retention Outcome** | Elevated promoter churn from volatile earnings | **-30% promoter attrition** and **+15% store conversions** in 60 days |

## 4. 8-Layer Commercial & BizTech Parameter Matrix

| Layer | Commercial Parameters | Operational Metric / Cadence | Business Outcome |
| :--- | :--- | :--- | :--- |
| **01. Retail Execution & Store Audit** | Field audit score, demo readiness, pitch compliance | 30+ stores audited (Weeks 1-2 baseline and spot checks) | Standardized floor execution and hardware demo readiness |
| **02. Traffic & Funnel Economics** | Daily footfall, assisted interaction rate, Footfall-to-Conversion Ratio (FCR) | Daily store capture; weekly FCR variance review | **+15% store conversions** via structured funnel governance |
| **03. Merchandising & Basket Expansion** | SKU-wise upsell rate, attach rate, Average Selling Price (ASP) mix | Weekly SKU mix scorecard vs store benchmarks | **+20% SKU-wise upselling** and stronger ASP mix |
| **04. Customer Experience & Brand Equity** | Point-of-sale Net Promoter Score (NPS), brand messaging consistency | Weekly POS feedback sampling and mystery checks | Protected brand equity and uniform positioning |
| **05. Field Force & CRM Hygiene** | Daily CRM / FFM logging compliance, sell-out capture accuracy | Daily store-close sync audited weekly | **+18% CRM engagement** and clean sell-through visibility |
| **06. Capability & Enablement** | Digital training completion rate, product knowledge assessment score, pitch certification | Bi-weekly digital module and floor role-play | Faster ramp across 60+ field workforce |
| **07. Incentive & Retention Engineering** | Quality-weighted tiered incentive payout, promoter motivation index, promoter attrition rate | Monthly payout audit tied to quality qualification gates | **-30% promoter attrition** and sustained motivation |
| **08. Program Governance & Scale** | Weekly Excel-CRM KPI dashboard cadence, 60-day pilot gate, adjacent-zone replication | Weekly territory WBR across 8 distributors | Proven 60-day pilot adopted across adjacent zones |

## 5. Field-to-Warehouse Architecture Bridge

```mermaid
flowchart LR
    A["Store Floor & CRM (Aug 2020 - Sep 2022): Footfall, Assisted Pitch, CRM / FFM Logs"]
    B["Weekly Excel KPI Spine: FCR, SKU Upsell Mix, CRM Hygiene, Distributor Delay Checks"]
    C["RupeeRisk Ops Warehouse (171,026 Synthetic Rows): fact_promoter_funnel (19,552 Rows) & 6 SQL Views"]
    D["WBR Triage & Action Queue: -14.02 pp OOS Conversion Drop & HITL PO Sign-Off"]

    A --> B --> C --> D
```

| Offline Field Mechanism (Aug 2020 - Sep 2022) | Synthetic RupeeRisk Ops Warehouse Mapping | Verified Synthetic Benchmark |
| :--- | :--- | :--- |
| **Offline Store Funnel** (Footfall -> Pitch -> Conversion -> Upsell) | `fact_promoter_funnel` across 120 stores and 52 ISO weeks | **19,552 synthetic rows** tracking footfall, engaged shoppers, demos, and conversions |
| **Field Stockout Friction** (Shelf gaps hurting floor conversion) | `vw_promoter_funnel_summary` stratified by OOS SKU count | **-14.02 pp conversion drop** when `3+` SKUs are out of stock (`43.97%` at `0 OOS` vs `29.95%` at `3+ OOS`) |
| **Distributor Supply Governance** (8-distributor weekly stock sync) | `fact_distributor_orders` and `fact_sales_sellthrough` across 15 distributors | **94.86% PO fill rate**, **75.56% OTIF**, **INR 223.85 Cr** net sell-through revenue |

## Data Integrity & NDA Note

The Promoter Management Program operating framework, 8-layer parameter matrix, governance cadence, and verified 60-day outcomes (+15% store conversions, +20% SKU-wise upselling, +18% CRM engagement, -30% promoter attrition) reflect Sumanta Pani's Aug 2020 - Sep 2022 retail operations tenure in Kolkata Territory. All warehouse tables (171,026 rows, 9-table star schema, `fact_promoter_funnel`), distributor names, and financial figures (`INR 223.85 Cr` net sell-through, `94.86%` PO fill rate, `75.56%` OTIF, `-14.02 pp` OOS conversion drop) in this repository use 100% synthetic data (`Helio Retail Systems`) with zero proprietary employer, store, distributor, or customer records.
