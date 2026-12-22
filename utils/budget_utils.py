"""Phase 8: Marketing Budget Optimizer calculations, reallocation rules & CSV export."""

from __future__ import annotations

import io
from typing import Any

import pandas as pd

MARKETING_CHANNELS: list[str] = [
    "Google Ads",
    "Meta Ads",
    "SEO",
    "Content Marketing",
    "YouTube Ads",
    "Influencer Marketing",
    "Email / WhatsApp",
    "Other",
]

# Exact starter split matching ₹15,000 example: ₹6k / ₹5k / ₹2k / ₹2k
STARTER_WEIGHTS: list[tuple[str, float, str]] = [
    ("Google Ads", 6 / 15, "#4F46E5"),
    ("Meta Ads", 5 / 15, "#0EA5E9"),
    ("SEO", 2 / 15, "#10B981"),
    ("Content Marketing", 2 / 15, "#F59E0B"),
]


def compute_cpc(spend: float | int, clicks: float | int) -> float:
    """Cost Per Click (₹) = Spend / Clicks."""
    if not clicks or float(clicks) <= 0:
        return 0.0
    return round(float(spend) / float(clicks), 2)


def compute_cpa(spend: float | int, conversions: float | int) -> float:
    """Cost Per Acquisition (₹) = Spend / Conversions."""
    if not conversions or float(conversions) <= 0:
        return 0.0
    return round(float(spend) / float(conversions), 2)


def compute_ctr(clicks: float | int, impressions: float | int) -> float:
    """Click Through Rate (%) = (Clicks / Impressions) * 100."""
    if not impressions or float(impressions) <= 0:
        return 0.0
    return round((float(clicks) / float(impressions)) * 100.0, 2)


def compute_roas(revenue: float | int, spend: float | int) -> float:
    """Return On Ad Spend (x) = Revenue / Spend."""
    if not spend or float(spend) <= 0:
        return 0.0
    return round(float(revenue) / float(spend), 2)


def enrich_budget_row(item: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a budget item enriched with CPC, CPA, CTR, ROAS & utilization."""
    planned = float(item.get("planned_budget", 0.0) or 0.0)
    spend = float(item.get("actual_spend", 0.0) or 0.0)
    impr = int(item.get("impressions", 0) or 0)
    clicks = int(item.get("clicks", 0) or 0)
    convs = int(item.get("conversions", 0) or 0)
    revenue = float(item.get("revenue", 0.0) or 0.0)

    out = dict(item)
    out["cpc"] = compute_cpc(spend, clicks)
    out["cpa"] = compute_cpa(spend, convs)
    out["ctr"] = compute_ctr(clicks, impr)
    out["roas"] = compute_roas(revenue, spend)
    out["utilization_pct"] = round((spend / planned) * 100.0, 1) if planned > 0 else 0.0
    out["variance"] = round(planned - spend, 2)
    return out


def compute_budget_summary(items: list[dict[str, Any]], target_budget: float = 0.0) -> dict[str, Any]:
    """Aggregate KPIs across filtered budget items."""
    if not items:
        return {
            "has_data": False,
            "total_planned": 0.0,
            "total_spend": 0.0,
            "total_revenue": 0.0,
            "total_impressions": 0,
            "total_clicks": 0,
            "total_conversions": 0,
            "overall_cpc": 0.0,
            "overall_cpa": 0.0,
            "overall_ctr": 0.0,
            "overall_roas": 0.0,
            "remaining_from_target": float(target_budget or 0.0),
            "best_roas_channel": None,
            "platform_rows": [],
        }

    total_planned = sum(float(i.get("planned_budget", 0.0) or 0.0) for i in items)
    total_spend = sum(float(i.get("actual_spend", 0.0) or 0.0) for i in items)
    total_revenue = sum(float(i.get("revenue", 0.0) or 0.0) for i in items)
    total_impr = sum(int(i.get("impressions", 0) or 0) for i in items)
    total_clicks = sum(int(i.get("clicks", 0) or 0) for i in items)
    total_convs = sum(int(i.get("conversions", 0) or 0) for i in items)

    # Aggregate by platform for charts & optimization advice
    by_plat: dict[str, dict[str, Any]] = {}
    for i in items:
        plat = str(i.get("platform", "Other"))
        slot = by_plat.setdefault(
            plat,
            {
                "platform": plat,
                "planned_budget": 0.0,
                "actual_spend": 0.0,
                "impressions": 0,
                "clicks": 0,
                "conversions": 0,
                "revenue": 0.0,
            },
        )
        slot["planned_budget"] += float(i.get("planned_budget", 0.0) or 0.0)
        slot["actual_spend"] += float(i.get("actual_spend", 0.0) or 0.0)
        slot["impressions"] += int(i.get("impressions", 0) or 0)
        slot["clicks"] += int(i.get("clicks", 0) or 0)
        slot["conversions"] += int(i.get("conversions", 0) or 0)
        slot["revenue"] += float(i.get("revenue", 0.0) or 0.0)

    platform_rows = [enrich_budget_row(v) for v in by_plat.values()]
    platform_rows.sort(key=lambda r: -r["planned_budget"])

    spend_channels = [r for r in platform_rows if r["actual_spend"] > 0 and r["revenue"] > 0]
    best_roas_channel = max(spend_channels, key=lambda r: r["roas"]) if spend_channels else None

    return {
        "has_data": True,
        "total_planned": total_planned,
        "total_spend": total_spend,
        "total_revenue": total_revenue,
        "total_impressions": total_impr,
        "total_clicks": total_clicks,
        "total_conversions": total_convs,
        "overall_cpc": compute_cpc(total_spend, total_clicks),
        "overall_cpa": compute_cpa(total_spend, total_convs),
        "overall_ctr": compute_ctr(total_clicks, total_impr),
        "overall_roas": compute_roas(total_revenue, total_spend),
        "remaining_from_target": float(target_budget or 0.0) - total_planned,
        "best_roas_channel": best_roas_channel,
        "platform_rows": platform_rows,
    }


def generate_starter_plan(monthly_budget: float) -> list[dict[str, Any]]:
    """Compute starter ₹ amounts matching the 6k/5k/2k/2k split for ₹15,000."""
    total = max(0.0, float(monthly_budget or 0.0))
    amounts = [round(total * w) for _, w, _ in STARTER_WEIGHTS]
    if total > 0:
        amounts[0] += round(total) - sum(amounts)
    return [
        {"platform": name, "weight_pct": round(weight * 100, 1), "amount": float(amt), "color": color}
        for (name, weight, color), amt in zip(STARTER_WEIGHTS, amounts)
    ]


def suggest_reallocation(platform_rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Generate rule-based budget optimization suggestions from channel performance."""
    tips: list[dict[str, str]] = []
    for row in platform_rows:
        plat = row["platform"]
        spend = float(row.get("actual_spend", 0.0) or 0.0)
        planned = float(row.get("planned_budget", 0.0) or 0.0)
        roas = float(row.get("roas", 0.0) or 0.0)
        convs = int(row.get("conversions", 0) or 0)
        ctr = float(row.get("ctr", 0.0) or 0.0)

        if spend > 0 and roas >= 3.0:
            tips.append(
                {
                    "tone": "emerald",
                    "channel": plat,
                    "action": f"Scale Up — Strong ROAS ({roas:.2f}x). Consider shifting 15–20% more budget here.",
                }
            )
        elif spend > 0 and convs == 0 and spend >= 1000:
            tips.append(
                {
                    "tone": "amber",
                    "channel": plat,
                    "action": f"Review Targeting — ₹{spend:,.0f} spent with 0 recorded conversions. Audit landing page & audience.",
                }
            )
        elif spend > 0 and 0 < roas < 1.5:
            tips.append(
                {
                    "tone": "amber",
                    "channel": plat,
                    "action": f"Optimize or Reallocate — Low ROAS ({roas:.2f}x). Refresh creatives or test lower-funnel keywords.",
                }
            )
        elif spend > planned > 0:
            tips.append(
                {
                    "tone": "sky",
                    "channel": plat,
                    "action": f"Over Budget — Spent ₹{spend:,.0f} vs ₹{planned:,.0f} planned ({row['utilization_pct']:.0f}%).",
                }
            )
        elif spend > 0 and 0 < ctr < 1.0 and int(row.get("impressions", 0)) >= 500:
            tips.append(
                {
                    "tone": "indigo",
                    "channel": plat,
                    "action": f"Improve Creative — CTR is {ctr:.2f}%. Test stronger hooks, offers, and visuals.",
                }
            )

    if not tips and platform_rows:
        tips.append(
            {
                "tone": "sky",
                "channel": "All Channels",
                "action": "Log actual spend, clicks, conversions & revenue to unlock automated reallocation insights.",
            }
        )
    return tips


def budget_items_to_csv_bytes(items: list[dict[str, Any]]) -> bytes:
    """Serialize enriched budget rows to downloadable UTF-8 CSV bytes."""
    enriched = [enrich_budget_row(i) for i in items]
    buf = io.StringIO()
    pd.DataFrame(enriched).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")
