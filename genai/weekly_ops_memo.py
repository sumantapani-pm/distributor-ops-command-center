#!/usr/bin/env python3
"""
Weekly Ops Memo & Distributor Triage Generator (Human-in-the-Loop)
Project: RupeeRisk Ops: Context-Aware Distributor Triage & Revenue-at-Risk Engine
Synthetic Dataset: Helio Retail Systems (100% synthetic data, zero proprietary employer or customer data)

Reads SQL KPI views from SQLite, extracts top-3 stockout risks, summarizes
root causes from PO delay and demand signals, flags aging inventory and return
clusters, and drafts distributor action notes for human review.

Supports:
  - Optional Gemini API via GEMINI_API_KEY env var (stdlib urllib)
  - Optional OpenAI API via OPENAI_API_KEY env var (stdlib urllib)
  - Deterministic SQL-grounded engine when no API key is configured

Usage:
  python3 genai/weekly_ops_memo.py
  python3 genai/weekly_ops_memo.py --approve ACT-01 --reviewer "Sumanta Pani"
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "ops_command_center.db"
SQL_VIEWS_PATH = ROOT_DIR / "sql" / "02_kpi_views.sql"
OUT_DIR = ROOT_DIR / "genai" / "output"
MEMO_MD_PATH = OUT_DIR / "weekly_ops_memo_W52.md"
QUEUE_JSON_PATH = OUT_DIR / "hitl_action_queue.json"


def ensure_views(conn: sqlite3.Connection) -> None:
    conn.executescript(SQL_VIEWS_PATH.read_text(encoding="utf-8"))


def fetch_grounded_context(conn: sqlite3.Connection) -> dict:
    conn.row_factory = sqlite3.Row
    exec_weeks = [dict(r) for r in conn.execute("SELECT * FROM vw_weekly_exec_kpis ORDER BY week_num DESC LIMIT 4")]
    latest = exec_weeks[0]
    prev = exec_weeks[1] if len(exec_weeks) > 1 else latest

    top_risks = [dict(r) for r in conn.execute("SELECT * FROM vw_stockout_risk_ranked LIMIT 5")]
    aging_alerts = [dict(r) for r in conn.execute("SELECT * FROM vw_aging_inventory_alerts LIMIT 5")]
    return_clusters = [dict(r) for r in conn.execute("SELECT * FROM vw_return_diagnostics LIMIT 5")]

    pf_compare = [dict(r) for r in conn.execute("""
        SELECT
            CASE WHEN oos_skus_encountered = 0 THEN '0 OOS'
                 WHEN oos_skus_encountered BETWEEN 1 AND 2 THEN '1-2 OOS'
                 ELSE '3+ OOS' END AS oos_band,
            COUNT(*) AS store_cat_weeks,
            ROUND(100.0 * SUM(converted_units) / NULLIF(SUM(demo_count), 0), 2) AS demo_to_sale_pct
        FROM fact_promoter_funnel
        GROUP BY oos_band
        ORDER BY MIN(oos_skus_encountered)
    """)]

    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "latest_week": latest,
        "prev_week": prev,
        "top_stockout_risks": top_risks,
        "aging_alerts": aging_alerts,
        "return_clusters": return_clusters,
        "promoter_oos_impact": pf_compare,
    }


def diagnose_root_cause(risk: dict) -> tuple[str, str, int]:
    """Deterministic diagnostic rules mapping SQL signals to root cause and action."""
    reason = risk["primary_delay_reason"]
    on_hand = risk["current_on_hand"]
    in_transit = risk["current_in_transit"]
    avg_demand = max(1.0, risk["avg_weekly_demand_4w"])
    rec_po = max(20, int(round((avg_demand * 3.0 - (on_hand + in_transit)) / 5.0) * 5))
    if rec_po < 20:
        rec_po = max(20, int(round(avg_demand * 1.5 / 5.0) * 5))

    if risk["abc_tier"] == "C-LongTail" and risk["fill_rate_6w_pct"] >= 95.0:
        root = (
            f"Replenishment freeze over-correction ({risk['stockout_days_4w']} OOS days in 4w despite "
            f"{risk['fill_rate_6w_pct']}% PO fill rate). Automated aging guard paused reorders before safety stock recalibration."
        )
        action = (
            f"Review demand floor manually before issuing a small pilot PO ({rec_po} units) or routing demand to the nearest Tier-1 hub."
        )
    elif reason == "Upstream Supply Constraint":
        root = (
            f"Upstream supplier short-shipped POs (6w fill rate {risk['fill_rate_6w_pct']}%, avg delay "
            f"{risk['avg_delay_6w_days']} days), leaving {on_hand} units on hand vs. {risk['safety_stock_target']} safety target."
        )
        action = (
            f"Split-allocate {rec_po} units from backup DC or sibling hub and log a supplier SLA review."
        )
    elif reason == "Logistics Delay":
        root = (
            f"In-transit lane delay ({risk['avg_delay_6w_days']} days avg delay, {in_transit} units currently in transit) "
            f"with {on_hand} on-hand units causing {risk['stockout_days_4w']} stockout days in 4 weeks."
        )
        action = (
            f"Expedite in-transit ASN ({in_transit} units) via priority carrier and raise a buffer PO of {rec_po} units."
        )
    elif reason == "Forecast Spike":
        root = (
            f"Demand ran above EDI baseline ({avg_demand:.1f} units/wk avg) without a pre-registered promo buffer, "
            f"driving {risk['stockout_days_4w']} stockout days and INR {risk['est_revenue_at_risk_4w']:,.0f} revenue at risk."
        )
        action = (
            f"Sync local promo calendar into EDI feed, lift safety stock by 25% for 4 weeks, and dispatch {rec_po} replenishment units."
        )
    else:
        root = (
            f"Buffer depletion with {risk['fill_rate_6w_pct']}% fill rate and {risk['stockout_days_4w']} stockout days "
            f"in the trailing 4 weeks (primary delay flag: {reason})."
        )
        action = f"Confirm next PO arrival ETA and dispatch {rec_po} supplemental units within 48 hours."

    return root, action, rec_po


def build_action_queue(ctx: dict) -> list[dict]:
    queue = []
    for idx, r in enumerate(ctx["top_stockout_risks"][:3], start=1):
        root, rec_action, rec_po = diagnose_root_cause(r)
        action_id = f"ACT-{idx:02d}"
        subject = (
            f"[WBR Action - W{ctx['latest_week']['week_num']}] "
            f"Stockout Risk: {r['sku_id']} {r['sku_name']} at {r['distributor_name']}"
        )
        body = (
            f"Hi {r['distributor_name']} Ops Team,\n\n"
            f"Our Week {ctx['latest_week']['week_num']} review flagged {r['sku_name']} ({r['sku_id']}, {r['abc_tier']}) "
            f"with a composite risk score of {r['risk_score']}/100.\n\n"
            f"Metrics (Trailing 4 Weeks):\n"
            f"- Current On-Hand / In-Transit: {r['current_on_hand']} / {r['current_in_transit']} units (Safety Target: {r['safety_stock_target']})\n"
            f"- Avg Weekly Demand: {r['avg_weekly_demand_4w']} units ({r['total_weeks_of_cover']} wks total cover)\n"
            f"- Stockout Days: {r['stockout_days_4w']} | Est. Revenue at Risk: INR {r['est_revenue_at_risk_4w']:,.0f}\n"
            f"- 6-Week PO Fill Rate: {r['fill_rate_6w_pct']}% (Avg Delay: {r['avg_delay_6w_days']} days)\n\n"
            f"Root-Cause Note:\n{root}\n\n"
            f"Proposed Action (Pending Human Approval):\n{rec_action}\n\n"
            f"Please confirm ASN ETA and revised dispatch schedule within 24 hours.\n\n"
            f"Regards,\nHelio Retail Supply Chain Ops"
        )
        queue.append({
            "action_id": action_id,
            "priority": "P1-CRITICAL" if r["risk_score"] >= 72 else "P2-HIGH",
            "category": "Stockout Risk",
            "distributor_id": r["distributor_id"],
            "distributor_name": r["distributor_name"],
            "region": r["region"],
            "sku_id": r["sku_id"],
            "sku_name": r["sku_name"],
            "risk_score": r["risk_score"],
            "est_revenue_at_risk_inr": r["est_revenue_at_risk_4w"],
            "recommended_po_qty": rec_po,
            "primary_delay_reason": r["primary_delay_reason"],
            "root_cause": root,
            "recommended_sop_action": rec_action,
            "draft_email_subject": subject,
            "draft_email_body": body,
            "status": "PENDING_REVIEW",
            "approved_by": None,
            "approved_at": None,
        })

    if ctx["aging_alerts"]:
        ag = ctx["aging_alerts"][0]
        queue.append({
            "action_id": "ACT-04",
            "priority": "P2-HIGH",
            "category": "Aging Inventory (90+d)",
            "distributor_id": ag["distributor_id"],
            "distributor_name": ag["distributor_name"],
            "region": ag["region"],
            "sku_id": ag["sku_id"],
            "sku_name": ag["sku_name"],
            "risk_score": 68.0,
            "est_revenue_at_risk_inr": round(ag["inventory_value_cost"]),
            "recommended_po_qty": 0,
            "primary_delay_reason": f"Overstock / {ag['avg_inventory_age_days']}d Avg Age",
            "root_cause": f"{ag['closing_stock']} units aged {ag['avg_inventory_age_days']} days ({ag['weeks_of_cover']} wks cover, INR {ag['inventory_value_cost']:,.0f} tied working capital).",
            "recommended_sop_action": "Keep replenishment paused, propose a 15% bundle markdown with an A-Hero SKU, or evaluate inter-hub transfer to faster Tier-1 Metro stores.",
            "draft_email_subject": f"[Aging Review - W{ctx['latest_week']['week_num']}] Working Capital Hold: {ag['sku_id']} at {ag['distributor_name']}",
            "draft_email_body": (
                f"Hi {ag['distributor_name']} Commercial Team,\n\n"
                f"{ag['sku_name']} ({ag['sku_id']}) holds {ag['closing_stock']} units aged {ag['avg_inventory_age_days']} days "
                f"(INR {ag['inventory_value_cost']:,.0f} at cost, {ag['weeks_of_cover']} wks cover).\n\n"
                f"Proposed Action: Keep POs paused, review inclusion in the Year-End Bundle Campaign (15% co-funded markdown), "
                f"and evaluate transferring 50% of stock to North/West Tier-1 hubs.\n\nRegards,\nHelio Retail Supply Chain Ops"
            ),
            "status": "PENDING_REVIEW",
            "approved_by": None,
            "approved_at": None,
        })

    if ctx["return_clusters"]:
        rc = ctx["return_clusters"][0]
        queue.append({
            "action_id": "ACT-05",
            "priority": "P2-HIGH",
            "category": "Quality / Transit Returns",
            "distributor_id": rc["distributor_id"],
            "distributor_name": rc["distributor_name"],
            "region": rc["region"],
            "sku_id": rc["sku_id"],
            "sku_name": rc["sku_name"],
            "risk_score": 66.5,
            "est_revenue_at_risk_inr": round(rc["total_return_value"]),
            "recommended_po_qty": 0,
            "primary_delay_reason": rc["return_reason"],
            "root_cause": f"{rc['rma_events']} RMA events ({rc['units_returned']} units, INR {rc['total_return_value']:,.0f}) driven by '{rc['return_reason']}' on {rc['sku_name']}.",
            "recommended_sop_action": "Run carrier packaging audit, enforce double-wall carton SOP on SH-104 shipments, and inspect the affected batch.",
            "draft_email_subject": f"[Quality Audit - W{ctx['latest_week']['week_num']}] {rc['return_reason']} Cluster: {rc['sku_id']} at {rc['distributor_name']}",
            "draft_email_body": (
                f"Hi {rc['distributor_name']} Warehouse & QA Lead,\n\n"
                f"We flagged an elevated return cluster on {rc['sku_name']} ({rc['sku_id']}): {rc['units_returned']} units "
                f"(INR {rc['total_return_value']:,.0f} return value) attributed to '{rc['return_reason']}'.\n\n"
                f"Proposed Action: Hold outgoing dispatch for carton drop-test inspection, audit freight carrier handling, "
                f"and share inspection photos of the next 5 outbound pallets.\n\nRegards,\nHelio Retail QA & Ops"
            ),
            "status": "PENDING_REVIEW",
            "approved_by": None,
            "approved_at": None,
        })

    return queue


def try_llm_memo(ctx: dict) -> tuple[str | None, str]:
    """Optionally call Gemini or OpenAI API if configured in environment."""
    prompt = (
        "You are a retail supply chain operations analyst writing a plain, grounded Weekly Business Review memo "
        "in Markdown for RupeeRisk Ops (Helio Retail Systems, 100% synthetic data). Cite only numbers from DATA_JSON; "
        "avoid hype, buzzwords, and exclamation marks. Include: 1) Executive Snapshot with WoW delta, "
        "2) Top-3 Stockout Risks with Root Cause and Recommended Action, 3) Promoter Conversion vs. OOS Impact, "
        "4) Aging & Return Watchlist, 5) Human Approval Checklist.\n\n"
        f"DATA_JSON:\n{json.dumps(ctx, indent=2)}"
    )

    gemini_key = os.environ.get("GEMINI_API_KEY")
    if gemini_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return text, "gemini-2.0-flash"
        except (urllib.error.URLError, KeyError, IndexError, TimeoutError):
            pass

    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        url = "https://api.openai.com/v1/chat/completions"
        payload = json.dumps({
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"], "gpt-4o-mini"
        except (urllib.error.URLError, KeyError, IndexError, TimeoutError):
            pass

    return None, "deterministic_grounded_engine"


def render_deterministic_memo(ctx: dict, queue: list[dict], engine_label: str) -> str:
    lw = ctx["latest_week"]
    pw = ctx["prev_week"]
    so_delta = round(lw["stockout_rate_pct"] - pw["stockout_rate_pct"], 2)
    fr_delta = round(lw["fill_rate_pct"] - pw["fill_rate_pct"], 2)
    rev_delta_pct = round(100.0 * (lw["net_revenue"] - pw["net_revenue"]) / max(1.0, pw["net_revenue"]), 1)

    lines = [
        f"# RupeeRisk Ops — Weekly Business Review Memo (Week {lw['week_num']}, {lw['week_start']})",
        "",
        f"> **Engine:** `{engine_label}` | **Status:** `DRAFT — PENDING HUMAN REVIEW` | **Generated:** `{ctx['generated_at']}`",
        "> **Disclosure:** Helio Retail Systems (100% synthetic data, zero proprietary employer or customer data). Reviewed by Sumanta Pani.",
        "",
        "## 1. Executive KPI Snapshot (Week-over-Week)",
        "",
        f"| KPI | Week {lw['week_num']} | Week {pw['week_num']} | WoW Delta | Status |",
        "| :--- | ---: | ---: | ---: | :--- |",
        f"| **Stockout Rate** | {lw['stockout_rate_pct']}% | {pw['stockout_rate_pct']}% | {so_delta:+.2f} pp | {'ALERT (>5%)' if lw['stockout_rate_pct'] > 5 else 'ON TARGET'} |",
        f"| **PO Fill Rate** | {lw['fill_rate_pct']}% | {pw['fill_rate_pct']}% | {fr_delta:+.2f} pp | {'WATCH (<95%)' if lw['fill_rate_pct'] < 95 else 'HEALTHY'} |",
        f"| **OTIF Rate** | {lw['otif_rate_pct']}% | {pw['otif_rate_pct']}% | {lw['otif_rate_pct'] - pw['otif_rate_pct']:+.2f} pp | {'ALERT (<80%)' if lw['otif_rate_pct'] < 80 else 'ON TARGET'} |",
        f"| **Net Sell-Through Revenue** | INR {lw['net_revenue']:,.0f} | INR {pw['net_revenue']:,.0f} | {rev_delta_pct:+.1f}% | ACTIVE |",
        f"| **Demo-to-Sale Conversion** | {lw['demo_to_sale_pct']}% | {pw['demo_to_sale_pct']}% | {lw['demo_to_sale_pct'] - pw['demo_to_sale_pct']:+.2f} pp | MONITOR |",
        f"| **90+ Day Aging Inventory** | INR {lw['aging_90plus_value']:,.0f} ({lw['aging_90plus_share_pct']}%) | INR {pw['aging_90plus_value']:,.0f} | {lw['aging_90plus_value'] - pw['aging_90plus_value']:+,.0f} | {'ESCALATE' if lw['aging_90plus_share_pct'] > 1.5 else 'WATCH'} |",
        f"| **Store Return Rate** | {lw['return_rate_pct']}% | {pw['return_rate_pct']}% | {lw['return_rate_pct'] - pw['return_rate_pct']:+.2f} pp | {'WATCH (>2.8%)' if lw['return_rate_pct'] > 2.8 else 'NORMAL'} |",
        "",
        "## 2. Top-3 Stockout Risks and Root-Cause Notes",
        "",
    ]

    for item in queue[:3]:
        lines.extend([
            f"### {item['action_id']} · `{item['priority']}` — {item['sku_id']} {item['sku_name']} at {item['distributor_name']} ({item['region']})",
            f"- **Composite Risk Score:** `{item['risk_score']}/100` | **4w Revenue at Risk:** `INR {item['est_revenue_at_risk_inr']:,.0f}`",
            f"- **Primary Signal:** `{item['primary_delay_reason']}`",
            f"- **Root Cause:** {item['root_cause']}",
            f"- **Recommended Action:** {item['recommended_sop_action']}",
            f"- **Draft Subject:** *\"{item['draft_email_subject']}\"*",
            "",
        ])

    lines.extend([
        "## 3. Stockouts vs. Promoter Conversion",
        "",
        "| Category OOS Band | Store-Category Weeks | Avg Demo-to-Sale Conversion |",
        "| :--- | ---: | ---: |",
    ])
    for row in ctx["promoter_oos_impact"]:
        lines.append(f"| {row['oos_band']} | {row['store_cat_weeks']:,} | {row['demo_to_sale_pct']}% |")

    lines.extend([
        "",
        "## 4. Aging Stock and Return Watchlist",
        "",
    ])
    for item in queue[3:]:
        lines.extend([
            f"- **{item['action_id']} ({item['category']})** — {item['sku_id']} {item['sku_name']} at {item['distributor_name']}: "
            f"{item['root_cause']} **Action:** {item['recommended_sop_action']}",
        ])

    lines.extend([
        "",
        "## 5. Human Review Checklist",
        "",
        "No outbound distributor email or emergency PO runs automatically. Each draft requires reviewer sign-off:",
        "",
    ])
    for item in queue:
        lines.append(f"- [ ] **{item['action_id']}** ({item['priority']}) — `{item['status']}` — *{item['sku_id']} at {item['distributor_name']}*")

    lines.extend([
        "",
        "```bash",
        "# Approve an action item from CLI:",
        "python3 genai/weekly_ops_memo.py --approve ACT-01 --reviewer \"Sumanta Pani\"",
        "```",
    ])
    return "\n".join(lines) + "\n"


def approve_action(action_id: str, reviewer: str) -> None:
    if not QUEUE_JSON_PATH.exists():
        raise FileNotFoundError(f"Queue not found at {QUEUE_JSON_PATH}. Run generator first.")
    data = json.loads(QUEUE_JSON_PATH.read_text(encoding="utf-8"))
    found = False
    for item in data["actions"]:
        if item["action_id"] == action_id:
            item["status"] = "APPROVED"
            item["approved_by"] = reviewer
            item["approved_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            found = True
            break
    if not found:
        raise ValueError(f"Action ID '{action_id}' not found in queue.")
    QUEUE_JSON_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Approved {action_id} by {reviewer} -> updated {QUEUE_JSON_PATH.relative_to(ROOT_DIR)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="RupeeRisk Ops Weekly Memo & HITL Queue Generator")
    parser.add_argument("--approve", help="Action ID to approve (e.g. ACT-01)")
    parser.add_argument("--reviewer", default="Sumanta Pani", help="Name of human reviewer approving action")
    args = parser.parse_args()

    if args.approve:
        approve_action(args.approve, args.reviewer)
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    ensure_views(conn)
    ctx = fetch_grounded_context(conn)
    conn.close()

    queue = build_action_queue(ctx)
    llm_text, engine = try_llm_memo(ctx)
    memo_md = llm_text if llm_text else render_deterministic_memo(ctx, queue, engine)

    MEMO_MD_PATH.write_text(memo_md, encoding="utf-8")
    QUEUE_JSON_PATH.write_text(
        json.dumps(
            {
                "generated_at": ctx["generated_at"],
                "week_num": ctx["latest_week"]["week_num"],
                "week_start": ctx["latest_week"]["week_start"],
                "engine": engine,
                "hitl_policy": "All distributor emails and emergency POs require explicit human sign-off before dispatch.",
                "actions": queue,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Generated Weekly Ops Memo ({engine}): {MEMO_MD_PATH.relative_to(ROOT_DIR)}")
    print(f"Generated HITL Action Queue ({len(queue)} items): {QUEUE_JSON_PATH.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()
