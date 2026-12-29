# RupeeRisk Ops: Human-in-the-Loop Triage SOP Playbook

**Owner:** Sumanta Pani (Commercial & Supply Chain Operations)  
**Cadence:** Every Monday 09:00 IST (SQL refresh, draft risk memo generation, human review by 12:00 IST)  
**Dataset:** Helio Retail Systems (100% synthetic data, zero proprietary employer or customer data)

## 1. Escalation SLA Matrix

| Risk Tier | Trigger Condition | Draft Output | Approver | Dispatch SLA |
| :--- | :--- | :--- | :--- | :--- |
| **P1-CRITICAL** | Composite Risk Score >= 72 or Hero SKU (`A-Hero`) under 0.8 wks on-hand | Draft emergency PO or split-hub transfer note | Head of Supply Planning | 4 hours |
| **P2-HIGH** | Risk Score 55–71, 90+d Aging > INR 75,000, or Transit Return cluster > 2x baseline | Draft distributor follow-up, bundle markdown, or QA audit | Regional Ops Manager | 24 hours |
| **P3-WATCH** | Aging 61–90d or OTIF < 80% for 2 consecutive weeks | Flag in BI Watchlist; pause non-critical replenishment | Channel Ops Analyst | Weekly cycle |

## 2. Review Controls
1. **SQL Grounding:** Draft generation consumes only pre-aggregated JSON from verified SQL views (`vw_stockout_risk_ranked`, `vw_aging_inventory_alerts`, `vw_return_diagnostics`). It cannot invent SKU names, prices, or stock counts.
2. **Human Sign-Off:** No outbound PO, ERP writeback, or distributor email runs without changing status from `PENDING_REVIEW` to `APPROVED` with reviewer name and timestamp.
3. **Exception Review:** Aging replenishment pauses must be checked against `C-LongTail` stockout alerts so automated holds do not create zero-stock gaps (as seen on `PC-108` at `D13 Vindhya Wholesale Grid`).
4. **Feedback Tracking:** Edited or escalated drafts are logged so safety-stock targets and delay-reason rules can be tuned weekly.
