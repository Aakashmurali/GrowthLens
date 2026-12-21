"""Validation and formatting utilities for GrowthLens."""

from __future__ import annotations

import re
from urllib.parse import urlparse


INDUSTRY_OPTIONS: list[str] = [
    "Clothing & Apparel",
    "Food & Restaurant",
    "Education & Coaching",
    "E-Commerce & Retail",
    "Digital Marketing Agency",
    "Healthcare & Wellness",
    "Real Estate & Construction",
    "Beauty & Salon",
    "Automotive & Services",
    "SaaS & Technology",
    "Local Services",
    "Other",
]

GOAL_OPTIONS: list[str] = [
    "Generate More Qualified Leads",
    "Increase Website Sales & Conversions",
    "Improve Local Online Visibility (SEO)",
    "Grow Social Media Engagement",
    "Optimize Marketing Budget & ROAS",
    "Launch a New Product or Store",
    "Build Overall Brand Awareness",
]


def normalize_url(url: str) -> str:
    """Normalize a website URL by adding https:// when scheme is omitted."""
    cleaned = url.strip()
    if not cleaned:
        return ""
    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"https://{cleaned}"
    return cleaned


def is_valid_url(url: str) -> bool:
    """Return True if URL is empty or syntactically valid HTTP(S) URL."""
    cleaned = url.strip()
    if not cleaned:
        return True
    normalized = normalize_url(cleaned)
    parsed = urlparse(normalized)
    if parsed.scheme not in ("http", "https"):
        return False
    host = parsed.netloc
    return bool(host) and "." in host and " " not in host


def is_valid_email(email: str) -> bool:
    """Return True if email is empty or matches standard email structure."""
    cleaned = email.strip()
    if not cleaned:
        return True
    return bool(re.match(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$", cleaned))


def is_valid_phone(phone: str) -> bool:
    """Return True if phone is empty or contains 7–15 digits after stripping punctuation."""
    cleaned = phone.strip()
    if not cleaned:
        return True
    digits = re.sub(r"\D", "", cleaned)
    return 7 <= len(digits) <= 15


def validate_business_payload(data: dict) -> list[str]:
    """Validate business profile form data and return list of user-facing errors."""
    errors: list[str] = []

    name = str(data.get("name", "")).strip()
    if len(name) < 2:
        errors.append("Business name must be at least 2 characters.")

    industry = str(data.get("industry", "")).strip()
    if not industry:
        errors.append("Please select or enter an industry.")

    location = str(data.get("location", "")).strip()
    if len(location) < 2:
        errors.append("Location (city/region) is required.")

    budget = data.get("monthly_budget", 0)
    try:
        budget_val = float(budget)
        if budget_val < 0:
            errors.append("Monthly marketing budget cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Monthly marketing budget must be a valid number.")

    if not is_valid_url(str(data.get("website_url", ""))):
        errors.append("Website URL looks invalid (example: https://yourbusiness.in).")

    if not is_valid_email(str(data.get("contact_email", ""))):
        errors.append("Contact email address looks invalid.")

    if not is_valid_phone(str(data.get("contact_phone", ""))):
        errors.append("Contact phone number should contain 7 to 15 digits.")

    return errors


def format_inr(amount: float | int | None) -> str:
    """Format a number in Indian Rupee notation (e.g., ₹15,000 or ₹1,25,000)."""
    if amount is None:
        return "₹0"
    value = round(float(amount))
    negative = value < 0
    s = str(abs(value))
    if len(s) > 3:
        last_three = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        formatted = ",".join(reversed(groups)) + "," + last_three
    else:
        formatted = s
    return f"-₹{formatted}" if negative else f"₹{formatted}"


def compute_profile_completeness(business: dict | None) -> tuple[int, list[str], list[str]]:
    """Calculate profile completeness percentage plus completed & missing field labels."""
    if not business:
        return 0, [], ["Business profile not created yet"]

    tracked_fields = [
        ("name", "Business Name"),
        ("industry", "Industry"),
        ("location", "Location"),
        ("website_url", "Website URL"),
        ("target_audience", "Target Audience"),
        ("monthly_budget", "Monthly Budget"),
        ("primary_goal", "Primary Goal"),
        ("description", "Business Description"),
        ("instagram_handle", "Instagram Handle"),
        ("contact_email", "Contact Email"),
    ]

    completed: list[str] = []
    missing: list[str] = []

    for key, label in tracked_fields:
        val = business.get(key)
        if key == "monthly_budget":
            if val is not None and float(val) > 0:
                completed.append(label)
            else:
                missing.append(label)
        else:
            if val and str(val).strip():
                completed.append(label)
            else:
                missing.append(label)

    score = round((len(completed) / len(tracked_fields)) * 100)
    return score, completed, missing
