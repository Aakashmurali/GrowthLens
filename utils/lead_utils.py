"""Phase 7: Lead Management CRM constants, validation, pipeline analytics & CSV helpers."""

from __future__ import annotations

import io
from datetime import date, datetime
from typing import Any

import pandas as pd

from utils.validators import is_valid_email, is_valid_phone

LEAD_STATUSES: list[str] = ["New", "Contacted", "Interested", "Converted", "Lost"]

LEAD_SOURCES: list[str] = [
    "Website Form",
    "Instagram DM",
    "Facebook Ads",
    "Google Ads",
    "WhatsApp",
    "Walk-in",
    "Referral",
    "Email Inquiry",
    "Other",
]

STATUS_COLORS: dict[str, str] = {
    "New": "#6366F1",
    "Contacted": "#0EA5E9",
    "Interested": "#F59E0B",
    "Converted": "#10B981",
    "Lost": "#94A3B8",
}

STATUS_PILL_CLASS: dict[str, str] = {
    "New": "gl-pill-indigo",
    "Contacted": "gl-pill-sky",
    "Interested": "gl-pill-amber",
    "Converted": "gl-pill-emerald",
    "Lost": "gl-pill-slate",
}


def validate_optional_date(date_str: str) -> bool:
    """Return True if blank or valid YYYY-MM-DD date string."""
    cleaned = str(date_str).strip()
    if not cleaned:
        return True
    try:
        datetime.strptime(cleaned, "%Y-%m-%d")
        return len(cleaned) == 10
    except ValueError:
        return False


def validate_lead_payload(data: dict[str, Any]) -> list[str]:
    """Validate a single lead entry and return list of user-facing errors."""
    errors: list[str] = []
    name = str(data.get("name", "")).strip()
    if len(name) < 2:
        errors.append("Customer name must be at least 2 characters.")
    if not is_valid_email(str(data.get("email", ""))):
        errors.append("Customer email address looks invalid.")
    if not is_valid_phone(str(data.get("phone", ""))):
        errors.append("Phone number should contain 7 to 15 digits.")
    if str(data.get("status", "New")) not in LEAD_STATUSES:
        errors.append(f"Status must be one of: {', '.join(LEAD_STATUSES)}.")
    if not validate_optional_date(str(data.get("follow_up_date", ""))):
        errors.append("Follow-up date must use YYYY-MM-DD format (example: 2026-12-28).")
    try:
        if float(data.get("estimated_value", 0) or 0) < 0:
            errors.append("Estimated value cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Estimated value must be a valid number.")
    return errors


def get_follow_up_alerts(leads: list[dict[str, Any]], today: date | None = None) -> tuple[list[dict], list[dict]]:
    """Return (overdue_leads, due_today_leads) excluding Converted and Lost leads."""
    ref_str = (today or date.today()).strftime("%Y-%m-%d")
    overdue: list[dict] = []
    due_today: list[dict] = []

    for lead in leads:
        if lead.get("status") in ("Converted", "Lost"):
            continue
        fdate = str(lead.get("follow_up_date", "") or "").strip()
        if not fdate or not validate_optional_date(fdate):
            continue
        if fdate < ref_str:
            overdue.append(lead)
        elif fdate == ref_str:
            due_today.append(lead)

    overdue.sort(key=lambda r: str(r.get("follow_up_date", "")))
    return overdue, due_today


def compute_lead_summary(leads: list[dict[str, Any]], today: date | None = None) -> dict[str, Any]:
    """Compute CRM pipeline KPIs from saved lead records."""
    if not leads:
        return {
            "has_data": False,
            "total_leads": 0,
            "converted_count": 0,
            "active_count": 0,
            "lost_count": 0,
            "conversion_rate": 0.0,
            "pipeline_value": 0.0,
            "converted_value": 0.0,
            "overdue_count": 0,
            "due_today_count": 0,
        }

    total = len(leads)
    converted = [l for l in leads if l.get("status") == "Converted"]
    lost = [l for l in leads if l.get("status") == "Lost"]
    active = [l for l in leads if l.get("status") not in ("Converted", "Lost")]

    overdue, due_today = get_follow_up_alerts(leads, today=today)
    pipeline_val = sum(float(l.get("estimated_value", 0.0) or 0.0) for l in active)
    converted_val = sum(float(l.get("estimated_value", 0.0) or 0.0) for l in converted)
    conv_rate = round((len(converted) / total) * 100.0, 2) if total > 0 else 0.0

    return {
        "has_data": True,
        "total_leads": total,
        "converted_count": len(converted),
        "active_count": len(active),
        "lost_count": len(lost),
        "conversion_rate": conv_rate,
        "pipeline_value": pipeline_val,
        "converted_value": converted_val,
        "overdue_count": len(overdue),
        "due_today_count": len(due_today),
    }


def compute_stage_breakdown(leads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Count leads and estimated value per pipeline stage in funnel order."""
    rows: list[dict[str, Any]] = []
    for stage in LEAD_STATUSES:
        items = [l for l in leads if l.get("status") == stage]
        rows.append(
            {
                "Status": stage,
                "Count": len(items),
                "Value": sum(float(i.get("estimated_value", 0.0) or 0.0) for i in items),
            }
        )
    return rows


def compute_source_breakdown(leads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate lead counts & conversion rate grouped by acquisition source."""
    if not leads:
        return []
    by_source: dict[str, list[dict[str, Any]]] = {}
    for lead in leads:
        src = str(lead.get("source", "Other") or "Other").strip()
        by_source.setdefault(src, []).append(lead)

    rows: list[dict[str, Any]] = []
    for src, items in by_source.items():
        conv = sum(1 for i in items if i.get("status") == "Converted")
        rows.append(
            {
                "Source": src,
                "Total Leads": len(items),
                "Converted": conv,
                "Conversion Rate (%)": round((conv / len(items)) * 100.0, 1) if items else 0.0,
                "Value": sum(float(i.get("estimated_value", 0.0) or 0.0) for i in items),
            }
        )
    rows.sort(key=lambda r: (-r["Total Leads"], -r["Conversion Rate (%)"]))
    return rows


def parse_leads_csv(file_bytes: bytes | str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse and validate a CSV of customer leads."""
    errors: list[str] = []
    try:
        df = pd.read_csv(io.BytesIO(file_bytes) if isinstance(file_bytes, bytes) else io.StringIO(file_bytes))
    except Exception as exc:
        return [], [f"Could not read CSV file: {exc}"]

    if df.empty:
        return [], ["CSV file contains no rows."]

    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    if "name" not in df.columns:
        return [], [
            "Missing required column: name. "
            "Optional: phone, email, source, status, estimated_value, follow_up_date, notes."
        ]

    status_map = {s.lower(): s for s in LEAD_STATUSES}
    valid: list[dict[str, Any]] = []

    def _cell(row: pd.Series, col: str) -> str:
        if col not in df.columns or pd.isna(row.get(col)):
            return ""
        return str(row.get(col)).strip()

    for idx, row in df.iterrows():
        line_no = idx + 2
        name = _cell(row, "name")
        if len(name) < 2:
            errors.append(f"Row {line_no}: Customer name is required (min 2 chars).")
            continue

        raw_status = _cell(row, "status") or "New"
        normalized_status = status_map.get(raw_status.lower())
        if not normalized_status:
            errors.append(f"Row {line_no} ({name}): Invalid status '{raw_status}' (use {', '.join(LEAD_STATUSES)}).")
            continue

        raw_val = _cell(row, "estimated_value").replace(",", "").replace("₹", "").strip()
        try:
            est_val = float(raw_val) if raw_val else 0.0
            if est_val < 0:
                raise ValueError("negative")
        except ValueError:
            errors.append(f"Row {line_no} ({name}): estimated_value must be a non-negative number.")
            continue

        follow_up = _cell(row, "follow_up_date")
        if follow_up and not validate_optional_date(follow_up):
            errors.append(f"Row {line_no} ({name}): Invalid follow_up_date '{follow_up}' (expected YYYY-MM-DD).")
            continue

        email = _cell(row, "email")
        if email and not is_valid_email(email):
            errors.append(f"Row {line_no} ({name}): Invalid email '{email}'.")
            continue

        phone = _cell(row, "phone")
        if phone and not is_valid_phone(phone):
            errors.append(f"Row {line_no} ({name}): Invalid phone '{phone}'.")
            continue

        valid.append(
            {
                "name": name,
                "phone": phone,
                "email": email,
                "source": _cell(row, "source") or "Website Form",
                "status": normalized_status,
                "estimated_value": round(est_val, 2),
                "follow_up_date": follow_up,
                "notes": _cell(row, "notes"),
            }
        )
    return valid, errors


def generate_leads_csv_template() -> str:
    """Downloadable sample CSV template for bulk lead import."""
    return (
        "name,phone,email,source,status,estimated_value,follow_up_date,notes\n"
        "Priya Nair,+91 98765 43210,priya@example.com,Instagram DM,Interested,4500,2026-12-26,Asked about bridal silk saree\n"
        "Karthik Raja,+91 98400 11223,karthik@example.com,Website Form,New,2800,2026-12-23,Submitted festive kurta inquiry\n"
        "Divya S,+91 94430 55667,divya@example.com,Google Ads,Converted,6200,,Confirmed order via WhatsApp\n"
    )


def leads_to_csv_bytes(leads: list[dict[str, Any]]) -> bytes:
    """Serialize saved leads to downloadable UTF-8 CSV bytes."""
    buf = io.StringIO()
    pd.DataFrame(leads).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")
