"""Module 1: Business Overview Dashboard (Phase 1 & 2 Foundation)."""

from __future__ import annotations

import html
import plotly.graph_objects as go
import streamlit as st

from components.header import render_page_header
from components.ui_cards import (
    render_active_business_banner,
    render_kpi_card,
    render_module_card,
    render_onboarding_hero,
    render_section_heading,
)
from utils.modules import CORE_EIGHT_MODULES, ROADMAP_PHASES
from utils.validators import compute_profile_completeness, format_inr


def _build_budget_donut(monthly_budget: float) -> go.Figure:
    """Create an illustrative channel allocation donut chart from the saved ₹ budget."""
    weights = [
        ("Google Ads", 6 / 15, "#4F46E5"),
        ("Meta Ads", 5 / 15, "#0EA5E9"),
        ("SEO", 2 / 15, "#10B981"),
        ("Content Marketing", 2 / 15, "#F59E0B"),
    ]
    labels = [w[0] for w in weights]
    raw_values = [round(monthly_budget * w[1]) for w in weights]
    # Keep total exact after rounding
    diff = round(monthly_budget) - sum(raw_values)
    raw_values[0] += diff
    colors = [w[2] for w in weights]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=raw_values,
                hole=0.62,
                marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
                textinfo="percent",
                textfont=dict(size=12, color="#FFFFFF", family="Inter, sans-serif"),
                hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(t=12, b=12, l=12, r=12),
        height=250,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.04,
            xanchor="center",
            x=0.5,
            font=dict(size=11.5, color="#475569"),
        ),
        annotations=[
            dict(
                text=f"<b>{format_inr(monthly_budget)}</b><br><span style='font-size:11px;color:#64748B'>per month</span>",
                x=0.5,
                y=0.5,
                font=dict(size=14, color="#0F172A", family="Plus Jakarta Sans, sans-serif"),
                showarrow=False,
            )
        ],
    )
    return fig


def _render_module_grid() -> None:
    """Render all 8 GrowthLens modules in a clean 4-column responsive grid."""
    render_section_heading("GrowthLens 8-Module Architecture")
    rows = [CORE_EIGHT_MODULES[:4], CORE_EIGHT_MODULES[4:]]
    for row in rows:
        cols = st.columns(4, gap="medium")
        for col, mod in zip(cols, row):
            with col:
                render_module_card(
                    icon=mod.icon,
                    title=mod.title,
                    description=mod.short_desc,
                    status_label=mod.phase_label if mod.status == "Upcoming" else mod.status,
                    badge_variant=mod.badge_variant,
                )
                if st.button(f"Open {mod.nav_label}", key=f"dash_go_{mod.key}", width="stretch"):
                    st.session_state["current_page"] = mod.key
                    st.rerun()
        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)


def _render_empty_onboarding() -> None:
    """Render clean onboarding dashboard when SQLite has zero businesses."""
    render_onboarding_hero()

    cta_col, sec_col, _ = st.columns([2.2, 1.8, 4.0])
    with cta_col:
        if st.button("+ Create First Business Profile", type="primary", width="stretch"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
    with sec_col:
        if st.button("Explore Module Roadmap", width="stretch"):
            st.session_state["current_page"] = "seo_intelligence"
            st.rerun()

    render_section_heading("How GrowthLens Works")
    s1, s2, s3, s4 = st.columns(4, gap="medium")
    steps = [
        ("1", "Business Profile", "Save your name, industry, location, website, audience & ₹ budget in SQLite.", "#4F46E5", "#EEF2FF"),
        ("2", "Data Collection", "Connect website audits, CSV social exports, leads & campaign spend.", "#0EA5E9", "#F0F9FF"),
        ("3", "Smart Analysis", "Measure SEO health, competitor gaps, engagement rate & ROAS.", "#10B981", "#ECFDF5"),
        ("4", "Growth Plan", "Get prioritized action items and export PDF/CSV growth reports.", "#D97706", "#FFFBEB"),
    ]
    for col, (num, title, desc, accent, bg) in zip((s1, s2, s3, s4), steps):
        with col:
            render_kpi_card(
                label=f"Step {num}",
                value=title,
                note=desc,
                icon=num,
                accent_color=accent,
                icon_bg=bg,
            )

    _render_module_grid()


def _render_active_dashboard(business: dict) -> None:
    """Render dashboard anchored on the user's real saved SQLite business profile."""
    render_active_business_banner(business)

    monthly_budget = float(business.get("monthly_budget", 0) or 0)
    score, completed, missing = compute_profile_completeness(business)

    # Top KPI row: honest separation between live SQLite data and upcoming Phase 3+ metrics
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card(
            label="Monthly Budget (Saved)",
            value=format_inr(monthly_budget),
            note="Live from SQLite Business Profile",
            icon="💰",
            accent_color="#10B981",
            icon_bg="#ECFDF5",
        )
    with k2:
        render_kpi_card(
            label="Profile Readiness",
            value=f"{score}%",
            note=f"{len(completed)} of {len(completed) + len(missing)} profile fields set",
            icon="🎯",
            accent_color="#4F46E5",
            icon_bg="#EEF2FF",
        )
    with k3:
        render_kpi_card(
            label="Website Visitors",
            value="—",
            note="Connect analytics in Phase 3",
            icon="🌐",
            accent_color="#0EA5E9",
            icon_bg="#F0F9FF",
        )
    with k4:
        render_kpi_card(
            label="Total Leads / Conv.",
            value="—",
            note="Lead tracking launches in Phase 7",
            icon="👥",
            accent_color="#D97706",
            icon_bg="#FFFBEB",
        )

    st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)

    left, right = st.columns([1.15, 1.0], gap="large")

    with left:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Suggested Initial Budget Split</p>
<p class="gl-card-subtitle">Illustrative starter split based on your saved monthly budget (full optimizer arrives in Phase 8).</p>""",
                unsafe_allow_html=True,
            )
            if monthly_budget > 0:
                fig = _build_budget_donut(monthly_budget)
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                st.info("Set a monthly marketing budget in your Business Profile to preview channel allocation.")
                if st.button("Set Marketing Budget", key="dash_set_budget", type="primary"):
                    st.session_state["current_page"] = "business_profile"
                    st.rerun()

    with right:
        missing_html = (
            "".join(
                f'<span class="gl-pill gl-pill-amber" style="margin:2px;">+ {html.escape(m)}</span>'
                for m in missing
            )
            if missing
            else '<span class="gl-pill gl-pill-emerald">All tracked fields completed!</span>'
        )

        channels = [
            ("Website", bool(business.get("website_url"))),
            ("Instagram", bool(business.get("instagram_handle"))),
            ("Facebook", bool(business.get("facebook_page"))),
            ("LinkedIn", bool(business.get("linkedin_url"))),
            ("YouTube", bool(business.get("youtube_channel"))),
        ]
        channel_rows = "".join(
            f'<div class="gl-check-row">'
            f'<span style="color:#334155;font-weight:500;">{html.escape(label)}</span>'
            f'<span class="gl-pill {"gl-pill-emerald" if connected else "gl-pill-slate"}">'
            f'{"Connected" if connected else "Not added"}</span>'
            f"</div>"
            for label, connected in channels
        )

        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">Profile Completeness &amp; Channels</p>
<p class="gl-card-subtitle">More complete profiles produce sharper SEO, social, and strategy insights.</p>
<div style="display:flex;justify-content:space-between;align-items:center;font-size:0.84rem;font-weight:600;color:#0F172A;">
<span>Overall Readiness</span>
<span>{score}%</span>
</div>
<div class="gl-progress-track">
<div class="gl-progress-fill" style="width:{score}%;"></div>
</div>
<div style="margin-bottom:0.85rem;">{missing_html}</div>
<div style="font-size:0.76rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#64748B;margin-bottom:0.25rem;">Digital Channels</div>
{channel_rows}
</div>""",
            unsafe_allow_html=True,
        )
        if missing:
            if st.button("Complete Business Profile", key="dash_complete_profile", width="stretch"):
                st.session_state["editing_business_id"] = int(business["id"])
                st.session_state["current_page"] = "business_profile"
                st.rerun()

    _render_module_grid()

    render_section_heading("Development Roadmap Progress")
    with st.expander("View all 10 GrowthLens development phases", expanded=False):
        r1, r2 = st.columns(2)
        for idx, (phase, name, status) in enumerate(ROADMAP_PHASES):
            col = r1 if idx < 5 else r2
            pill = (
                "gl-pill-emerald"
                if status == "Complete"
                else ("gl-pill-indigo" if status == "Next" else "gl-pill-slate")
            )
            with col:
                st.markdown(
                    f"""<div class="gl-check-row">
<span><strong>{html.escape(phase)}</strong> — {html.escape(name)}</span>
<span class="gl-pill {pill}">{html.escape(status)}</span>
</div>""",
                    unsafe_allow_html=True,
                )


def render_dashboard_page(active_business: dict | None) -> None:
    """Entry point for Module 1: Business Overview Dashboard."""
    badges = [("Phase 1 & 2 Ready", "emerald")]
    if active_business:
        badges.append(("SQLite Connected", "indigo"))
    else:
        badges.append(("Empty Database", "amber"))

    render_page_header(
        title="Business Overview Dashboard",
        subtitle="Understand your digital marketing foundation and monitor GrowthLens module readiness.",
        badges=badges,
    )

    if active_business is None:
        _render_empty_onboarding()
    else:
        _render_active_dashboard(active_business)
