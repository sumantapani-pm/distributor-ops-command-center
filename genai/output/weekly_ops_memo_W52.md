# RupeeRisk Ops — Weekly Business Review Memo (Week 52, 2026-12-21)

> **Engine:** `deterministic_grounded_engine` | **Status:** `DRAFT — PENDING HUMAN REVIEW` | **Generated:** `2026-12-29T19:06:14+00:00`
> **Disclosure:** Helio Retail Systems (100% synthetic data, zero proprietary employer or customer data). Reviewed by Sumanta Pani.

## 1. Executive KPI Snapshot (Week-over-Week)

| KPI | Week 52 | Week 51 | WoW Delta | Status |
| :--- | ---: | ---: | ---: | :--- |
| **Stockout Rate** | 6.85% | 10.56% | -3.71 pp | ALERT (>5%) |
| **PO Fill Rate** | 94.79% | 94.34% | +0.45 pp | WATCH (<95%) |
| **OTIF Rate** | 80.08% | 76.81% | +3.27 pp | ON TARGET |
| **Net Sell-Through Revenue** | INR 41,968,705 | INR 41,946,475 | +0.1% | ACTIVE |
| **Demo-to-Sale Conversion** | 42.28% | 41.01% | +1.27 pp | MONITOR |
| **90+ Day Aging Inventory** | INR 1,212,344 (2.29%) | INR 1,100,470 | +111,874 | ESCALATE |
| **Store Return Rate** | 2.87% | 2.59% | +0.28 pp | WATCH (>2.8%) |

## 2. Top-3 Stockout Risks and Root-Cause Notes

### ACT-01 · `P1-CRITICAL` — PA-101 VoltPack 20000mAh PD at Brahmaputra Trade Point (East)
- **Composite Risk Score:** `78.4/100` | **4w Revenue at Risk:** `INR 102,459`
- **Primary Signal:** `Logistics Delay`
- **Root Cause:** In-transit lane delay (7.3 days avg delay, 102 units currently in transit) with 0 on-hand units causing 8 stockout days in 4 weeks.
- **Recommended Action:** Expedite in-transit ASN (102 units) via priority carrier and raise a buffer PO of 20 units.
- **Draft Subject:** *"[WBR Action - W52] Stockout Risk: PA-101 VoltPack 20000mAh PD at Brahmaputra Trade Point"*

### ACT-02 · `P1-CRITICAL` — PC-103 HydroFloss Oral Jet at Aravalli Trade Links (North)
- **Composite Risk Score:** `75.4/100` | **4w Revenue at Risk:** `INR 236,445`
- **Primary Signal:** `Forecast Spike`
- **Root Cause:** Demand ran above EDI baseline (53.8 units/wk avg) without a pre-registered promo buffer, driving 9 stockout days and INR 236,445 revenue at risk.
- **Recommended Action:** Sync local promo calendar into EDI feed, lift safety stock by 25% for 4 weeks, and dispatch 40 replenishment units.
- **Draft Subject:** *"[WBR Action - W52] Stockout Risk: PC-103 HydroFloss Oral Jet at Aravalli Trade Links"*

### ACT-03 · `P2-HIGH` — PC-108 ScaleIQ Body Analyzer at Vindhya Wholesale Grid (Central)
- **Composite Risk Score:** `71.6/100` | **4w Revenue at Risk:** `INR 23,783`
- **Primary Signal:** `Logistics Delay`
- **Root Cause:** Replenishment freeze over-correction (24 OOS days in 4w despite 100.0% PO fill rate). Automated aging guard paused reorders before safety stock recalibration.
- **Recommended Action:** Review demand floor manually before issuing a small pilot PO (20 units) or routing demand to the nearest Tier-1 hub.
- **Draft Subject:** *"[WBR Action - W52] Stockout Risk: PC-108 ScaleIQ Body Analyzer at Vindhya Wholesale Grid"*

## 3. Stockouts vs. Promoter Conversion

| Category OOS Band | Store-Category Weeks | Avg Demo-to-Sale Conversion |
| :--- | ---: | ---: |
| 0 OOS | 10,135 | 43.97% |
| 1-2 OOS | 7,955 | 39.85% |
| 3+ OOS | 1,462 | 29.95% |

## 4. Aging Stock and Return Watchlist

- **ACT-04 (Aging Inventory (90+d))** — AW-108 FitRing Sleep Track at Aravalli Trade Links: 28 units aged 166.0 days (9.0 wks cover, INR 164,477 tied working capital). **Action:** Keep replenishment paused, propose a 15% bundle markdown with an A-Hero SKU, or evaluate inter-hub transfer to faster Tier-1 Metro stores.
- **ACT-05 (Quality / Transit Returns)** — SH-104 GlideBot Vac S3 at Kaveri Trade Hub: 46 RMA events (72 units, INR 855,373) driven by 'Damaged in Transit' on GlideBot Vac S3. **Action:** Run carrier packaging audit, enforce double-wall carton SOP on SH-104 shipments, and inspect the affected batch.

## 5. Human Review Checklist

No outbound distributor email or emergency PO runs automatically. Each draft requires reviewer sign-off:

- [ ] **ACT-01** (P1-CRITICAL) — `PENDING_REVIEW` — *PA-101 at Brahmaputra Trade Point*
- [ ] **ACT-02** (P1-CRITICAL) — `PENDING_REVIEW` — *PC-103 at Aravalli Trade Links*
- [ ] **ACT-03** (P2-HIGH) — `PENDING_REVIEW` — *PC-108 at Vindhya Wholesale Grid*
- [ ] **ACT-04** (P2-HIGH) — `PENDING_REVIEW` — *AW-108 at Aravalli Trade Links*
- [ ] **ACT-05** (P2-HIGH) — `PENDING_REVIEW` — *SH-104 at Kaveri Trade Hub*

```bash
# Approve an action item from CLI:
python3 genai/weekly_ops_memo.py --approve ACT-01 --reviewer "Sumanta Pani"
```
