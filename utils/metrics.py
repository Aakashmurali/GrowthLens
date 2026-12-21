"""Phase 3: Marketing metrics calculation, validation, and CSV import helpers."""

from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any

import pandas as pd

DEFAULT_TRAFFIC_SOURCES: list[str] = [
    "Organic Search (Google)",
    "Paid Search (Google Ads)",
    "Social Media (Instagram / Meta)",
    "Direct",
    "Referral",
    "Email Marketing",
    "Other",
]

REQUIRED_CSV_COLUMNS = ("month", "visitors", "leads", "marketing_spend")
OPTIONAL_CSV_COLUMNS = ("conversions", "revenue", "notes")


def validate_month_str(month_str: str) -> bool:
    """Return True if string matches strict YYYY-MM format with month 01..12."""
    cleaned = str(month_str).strip()
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", cleaned):
        return False
    return True


def format_month_label(month_str: str) -> str:
    """Format '2026-12' as 'Dec 2026'."""
    try:
        return datetime.strptime(str(month_str).strip(), "%Y-%m").strftime("%b %Y")
    except ValueError:
        return str(month_str)


def compute_conversion_rate(leads: float | int, visitors: float | int) -> float:
    """Compute visitor-to-lead conversion rate percentage."""
    if not visitors or float(visitors) <= 0:
        return 0.0
    return round((float(leads) / float(visitors)) * 100.0, 2)


def compute_lead_to_customer_rate(conversions: float | int, leads: float | int) -> float:
    """Compute lead-to-customer conversion rate percentage."""
    if not leads or float(leads) <= 0:
        return 0.0
    return round((float(conversions) / float(leads)) * 100.0, 2)


def compute_cpl(spend: float | int, leads: float | int) -> float:
    """Compute Cost Per Lead (₹)."""
    if not leads or float(leads) <= 0:
        return 0.0
    return round(float(spend) / float(leads), 2)


def compute_roas(revenue: float | int, spend: float | int) -> float:
    """Compute Return On Ad Spend multiplier (e.g., 4.0 for 4x)."""
    if not spend or float(spend) <= 0:
        return 0.0
    return round(float(revenue) / float(spend), 2)


def pct_change(current: float, previous: float) -> float | None:
    """Return percentage change from previous to current, or None when baseline is 0."""
    if previous is None or float(previous) == 0.0:
        return None
    return round(((float(current) - float(previous)) / float(previous)) * 100.0, 1)


def compute_dashboard_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate KPIs and month-over-month deltas from chronologically sorted metric rows."""
    if not rows:
        return {
            "has_data": False,
            "months_count": 0,
            "total_visitors": 0,
            "total_leads": 0,
            "total_conversions": 0,
            "total_spend": 0.0,
            "total_revenue": 0.0,
            "avg_conversion_rate": 0.0,
            "lead_to_customer_rate": 0.0,
            "avg_cpl": 0.0,
            "overall_roas": 0.0,
            "latest": None,
            "previous": None,
            "deltas": {},
        }

    ordered = sorted(rows, key=lambda r: str(r.get("month", "")))
    total_visitors = sum(int(r.get("visitors", 0) or 0) for r in ordered)
    total_leads = sum(int(r.get("leads", 0) or 0) for r in ordered)
    total_conversions = sum(int(r.get("conversions", 0) or 0) for r in ordered)
    total_spend = sum(float(r.get("marketing_spend", 0.0) or 0.0) for r in ordered)
    total_revenue = sum(float(r.get("revenue", 0.0) or 0.0) for r in ordered)

    latest = ordered[-1]
    previous = ordered[-2] if len(ordered) >= 2 else None

    deltas: dict[str, float | None] = {}
    if previous is not None:
        latest_conv = compute_conversion_rate(latest.get("leads", 0), latest.get("visitors", 0))
        prev_conv = compute_conversion_rate(previous.get("leads", 0), previous.get("visitors", 0))
        deltas = {
            "visitors": pct_change(latest.get("visitors", 0), previous.get("visitors", 0)),
            "leads": pct_change(latest.get("leads", 0), previous.get("leads", 0)),
            "conversion_rate": round(latest_conv - prev_conv, 2),
            "marketing_spend": pct_change(
                latest.get("marketing_spend", 0), previous.get("marketing_spend", 0)
            ),
            "revenue": pct_change(latest.get("revenue", 0), previous.get("revenue", 0)),
            "conversions": pct_change(latest.get("conversions", 0), previous.get("conversions", 0)),
        }

    return {
        "has_data": True,
        "months_count": len(ordered),
        "total_visitors": total_visitors,
        "total_leads": total_leads,
        "total_conversions": total_conversions,
        "total_spend": total_spend,
        "total_revenue": total_revenue,
        "avg_conversion_rate": compute_conversion_rate(total_leads, total_visitors),
        "lead_to_customer_rate": compute_lead_to_customer_rate(total_conversions, total_leads),
        "avg_cpl": compute_cpl(total_spend, total_leads),
        "overall_roas": compute_roas(total_revenue, total_spend),
        "latest": latest,
        "previous": previous,
        "deltas": deltas,
    }


def validate_metric_payload(data: dict[str, Any]) -> list[str]:
    """Validate a single monthly metrics entry."""
    errors: list[str] = []
    month = str(data.get("month", "")).strip()
    if not validate_month_str(month):
        errors.append("Month must use YYYY-MM format (example: 2026-12).")

    for field, label in (
        ("visitors", "Website visitors"),
        ("leads", "Total leads"),
        ("conversions", "Conversions"),
        ("marketing_spend", "Marketing spend"),
        ("revenue", "Revenue"),
    ):
        val = data.get(field, 0)
        try:
            if float(val) < 0:
                errors.append(f"{label} cannot be negative.")
        except (TypeError, ValueError):
            errors.append(f"{label} must be a valid number.")

    return errors


def parse_monthly_metrics_csv(file_bytes: bytes | str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse and validate a CSV of monthly marketing metrics.

    Returns ``(valid_rows, errors)``. Accepts case-insensitive column headers.
    """
    errors: list[str] = []
    try:
        if isinstance(file_bytes, bytes):
            df = pd.read_csv(io.BytesIO(file_bytes))
        else:
            df = pd.read_csv(io.StringIO(file_bytes))
    except Exception as exc:
        return [], [f"Could not read CSV file: {exc}"]

    if df.empty:
        return [], ["CSV file contains no rows."]

    # Normalize column headers
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    missing = [col for col in REQUIRED_CSV_COLUMNS if col not in df.columns]
    if missing:
        return [], [
            f"Missing required CSV column(s): {', '.join(missing)}. "
            "Required: month, visitors, leads, marketing_spend. "
            "Optional: conversions, revenue, notes."
        ]

    valid_rows: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        line_no = idx + 2  # Account for 1-indexed header row
        month_raw = str(row.get("month", "")).strip()
        if not validate_month_str(month_raw):
            errors.append(f"Row {line_no}: Invalid month '{month_raw}' (expected YYYY-MM).")
            continue

        def _num(col_name: str, is_int: bool = False) -> float | int | None:
            if col_name not in df.columns or pd.isna(row.get(col_name)):
                return 0 if is_int else 0.0
            raw = str(row.get(col_name)).replace(",", "").replace("₹", "").strip()
            if raw == "":
                return 0 if is_int else 0.0
            try:
                val = float(raw)
                if val < 0:
                    return None
                return int(round(val)) if is_int else round(val, 2)
            except ValueError:
                return None

        visitors = _num("visitors", is_int=True)
        leads = _num("leads", is_int=True)
        conversions = _num("conversions", is_int=True)
        spend = _num("marketing_spend", is_int=False)
        revenue = _num("revenue", is_int=False)

        if any(v is None for v in (visitors, leads, conversions, spend, revenue)):
            errors.append(
                f"Row {line_no} ({month_raw}): Numeric fields must be non-negative numbers."
            )
            continue

        notes_val = ""
        if "notes" in df.columns and not pd.isna(row.get("notes")):
            notes_val = str(row.get("notes")).strip()

        valid_rows.append(
            {
                "month": month_raw,
                "visitors": visitors,
                "leads": leads,
                "conversions": conversions,
                "marketing_spend": spend,
                "revenue": revenue,
                "notes": notes_val,
            }
        )

    return valid_rows, errors


def generate_sample_metrics_csv() -> str:
    """Return a downloadable CSV template illustrating the expected schema."""
    sample = (
        "month,visitors,leads,conversions,marketing_spend,revenue,notes\n"
        "2026-10,8420,210,42,15000,48000,Diwali promo kickoff\n"
        "2026-11,10680,305,68,20000,72500,Increased Instagram Reels spend\n"
        "2026-12,12450,386,89,25000,98000,Year-end festive campaign\n"
    )
    return sample
