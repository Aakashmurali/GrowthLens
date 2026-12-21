"""Reusable HTML-escaped UI cards and banners for GrowthLens."""

from __future__ import annotations

import html
import streamlit as st

from utils.validators import format_inr


def render_kpi_card(
    label: str,
    value: str,
    note: str,
    icon: str,
    accent_color: str = "#4F46E5",
    icon_bg: str = "#EEF2FF",
    delta_text: str | None = None,
    delta_tone: str = "flat",
) -> None:
    """Render a clean KPI metric card with colored top accent stripe and optional delta pill."""
    delta_html = ""
    if delta_text:
        pill_cls = {
            "pos": "gl-pill-emerald",
            "neg": "gl-pill-amber",
            "flat": "gl-pill-slate",
        }.get(delta_tone, "gl-pill-slate")
        delta_html = (
            f'<span class="gl-pill {pill_cls}" style="font-size:0.7rem;padding:0.16rem 0.5rem;margin-left:0.4rem;">'
            f"{html.escape(delta_text)}</span>"
        )

    st.markdown(
        f"""<div class="gl-kpi">
<div class="gl-kpi-accent" style="background:{html.escape(accent_color)};"></div>
<div class="gl-kpi-top">
<span class="gl-kpi-label">{html.escape(label)}</span>
<span class="gl-kpi-icon" style="background:{html.escape(icon_bg)};">{html.escape(icon)}</span>
</div>
<div class="gl-kpi-value">{html.escape(value)}{delta_html}</div>
<div class="gl-kpi-note">{html.escape(note)}</div>
</div>""",
        unsafe_allow_html=True,
    )


def render_active_business_banner(business: dict) -> None:
    """Render the active business summary banner at the top of pages."""
    name = html.escape(str(business.get("name", "")))
    industry = html.escape(str(business.get("industry", "")))
    location = html.escape(str(business.get("location", "")))
    budget = html.escape(format_inr(business.get("monthly_budget", 0)))
    website = str(business.get("website_url", "")).strip()
    audience = str(business.get("target_audience", "")).strip()
    goal = str(business.get("primary_goal", "")).strip()

    website_html = (
        f'<span>🌐 <a href="{html.escape(website)}" target="_blank" rel="noopener noreferrer">'
        f"{html.escape(website)}</a></span>"
        if website
        else '<span>🌐 No website added</span>'
    )
    audience_html = (
        f"<span>👥 {html.escape(audience)}</span>"
        if audience
        else ""
    )
    goal_pill = (
        f'<span class="gl-pill gl-pill-indigo">🎯 {html.escape(goal)}</span>'
        if goal
        else ""
    )

    st.markdown(
        f"""<div class="gl-biz-banner">
<div>
<p class="gl-biz-name">{name}</p>
<div class="gl-biz-meta">
<span>🏷️ {industry}</span>
<span>📍 {location}</span>
{website_html}
{audience_html}
</div>
</div>
<div class="gl-header-badges">
{goal_pill}
<span class="gl-pill gl-pill-emerald">💰 {budget}/mo</span>
</div>
</div>""",
        unsafe_allow_html=True,
    )


def render_onboarding_hero() -> None:
    """Render welcome hero when SQLite database is empty (no business created yet)."""
    st.markdown(
        """<div class="gl-hero">
<span class="gl-hero-kicker">PHASE 1 &amp; 2 FOUNDATION • EMPTY DATABASE READY</span>
<h2>Welcome to GrowthLens — Analyse. Strategize. Grow.</h2>
<p>Your local SQLite database is initialized and ready. Create your first business profile to permanently save your brand details, website URL, target audience, social handles, and monthly marketing budget across every future intelligence module.</p>
</div>""",
        unsafe_allow_html=True,
    )


def render_module_card(
    icon: str,
    title: str,
    description: str,
    status_label: str,
    badge_variant: str = "slate",
) -> None:
    """Render a compact module card for the 8-module GrowthLens overview grid."""
    variant_class = {
        "emerald": "gl-pill-emerald",
        "indigo": "gl-pill-indigo",
        "amber": "gl-pill-amber",
        "sky": "gl-pill-sky",
        "slate": "gl-pill-slate",
    }.get(badge_variant, "gl-pill-slate")

    st.markdown(
        f"""<div class="gl-module-card">
<div class="gl-module-head">
<span class="gl-module-icon">{html.escape(icon)}</span>
<span class="gl-pill {variant_class}">{html.escape(status_label)}</span>
</div>
<p class="gl-module-title">{html.escape(title)}</p>
<p class="gl-module-desc">{html.escape(description)}</p>
</div>""",
        unsafe_allow_html=True,
    )


def render_section_heading(text: str) -> None:
    """Render a clean section title."""
    st.markdown(
        f'<div class="gl-section-heading">{html.escape(text)}</div>',
        unsafe_allow_html=True,
    )
