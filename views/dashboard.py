"""Module 1: Dynamic Business Overview Dashboard (Phase 1, 2 & 3)."""

from __future__ import annotations

import html
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from components.header import render_page_header
from components.ui_cards import (
    render_active_business_banner,
    render_kpi_card,
    render_module_card,
    render_onboarding_hero,
    render_section_heading,
)
from database.db import (
    bulk_upsert_monthly_metrics,
    delete_monthly_metric,
    delete_traffic_source,
    get_monthly_metrics,
    get_traffic_sources,
    upsert_monthly_metric,
    upsert_traffic_source,
)
from utils.metrics import (
    DEFAULT_TRAFFIC_SOURCES,
    compute_conversion_rate,
    compute_dashboard_summary,
    compute_roas,
    format_month_label,
    generate_sample_metrics_csv,
    parse_monthly_metrics_csv,
    validate_metric_payload,
    validate_month_str,
)
from utils.modules import CORE_EIGHT_MODULES, ROADMAP_PHASES
from utils.validators import compute_profile_completeness, format_inr


# ---------------------------------------------------------------------------
# Plotly Chart Builders
# ---------------------------------------------------------------------------

def _build_budget_donut(monthly_budget: float) -> go.Figure:
    """Illustrative starter budget split matching the ₹15,000 example (6k/5k/2k/2k)."""
    weights = [
        ("Google Ads", 6 / 15, "#4F46E5"),
        ("Meta Ads", 5 / 15, "#0EA5E9"),
        ("SEO", 2 / 15, "#10B981"),
        ("Content Marketing", 2 / 15, "#F59E0B"),
    ]
    labels = [w[0] for w in weights]
    raw_values = [round(monthly_budget * w[1]) for w in weights]
    raw_values[0] += round(monthly_budget) - sum(raw_values)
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


def _build_visitors_leads_chart(rows: list[dict]) -> go.Figure:
    """Dual-axis chart showing monthly website visitors (bars) and leads (line)."""
    labels = [format_month_label(r["month"]) for r in rows]
    visitors = [int(r.get("visitors", 0) or 0) for r in rows]
    leads = [int(r.get("leads", 0) or 0) for r in rows]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=labels,
            y=visitors,
            name="Website Visitors",
            marker=dict(color="#4F46E5", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Visitors: %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=labels,
            y=leads,
            name="Total Leads",
            mode="lines+markers",
            line=dict(color="#10B981", width=3),
            marker=dict(size=8, color="#10B981", line=dict(color="#FFFFFF", width=2)),
            hovertemplate="<b>%{x}</b><br>Leads: %{y:,.0f}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_layout(
        margin=dict(t=16, b=16, l=12, r=12),
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        hovermode="x unified",
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    fig.update_yaxes(
        title_text="Visitors",
        showgrid=True,
        gridcolor="#EEF2F7",
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text="Leads",
        showgrid=False,
        secondary_y=True,
    )
    fig.update_xaxes(showgrid=False)
    return fig


def _build_spend_revenue_chart(rows: list[dict]) -> go.Figure:
    """Grouped bar chart comparing marketing spend vs generated revenue (₹)."""
    labels = [format_month_label(r["month"]) for r in rows]
    spend = [float(r.get("marketing_spend", 0) or 0) for r in rows]
    revenue = [float(r.get("revenue", 0) or 0) for r in rows]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=labels,
            y=spend,
            name="Marketing Spend (₹)",
            marker=dict(color="#F59E0B", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Spend: ₹%{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=labels,
            y=revenue,
            name="Revenue (₹)",
            marker=dict(color="#0EA5E9", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Revenue: ₹%{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="group",
        margin=dict(t=16, b=16, l=12, r=12),
        height=280,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        hovermode="x unified",
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Amount (₹)"),
        xaxis=dict(showgrid=False),
    )
    return fig


def _build_conversion_rate_chart(rows: list[dict]) -> go.Figure:
    """Area/line chart showing monthly visitor-to-lead conversion rate (%)."""
    labels = [format_month_label(r["month"]) for r in rows]
    rates = [
        compute_conversion_rate(r.get("leads", 0), r.get("visitors", 0)) for r in rows
    ]

    fig = go.Figure(
        data=[
            go.Scatter(
                x=labels,
                y=rates,
                mode="lines+markers",
                fill="tozeroy",
                fillcolor="rgba(79, 70, 229, 0.12)",
                line=dict(color="#4F46E5", width=3),
                marker=dict(size=8, color="#4F46E5", line=dict(color="#FFFFFF", width=2)),
                name="Conversion Rate (%)",
                hovertemplate="<b>%{x}</b><br>Conv. Rate: %{y:.2f}%<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(t=16, b=16, l=12, r=12),
        height=280,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Rate (%)", rangemode="tozero"),
        xaxis=dict(showgrid=False),
    )
    return fig


def _build_traffic_sources_chart(source_rows: list[dict]) -> go.Figure:
    """Horizontal bar chart aggregating visitors by traffic source."""
    df = pd.DataFrame(source_rows)
    grouped = (
        df.groupby("source_name", as_index=False)[["visitors", "leads"]]
        .sum()
        .sort_values("visitors", ascending=True)
    )
    palette = ["#64748B", "#F59E0B", "#0EA5E9", "#10B981", "#6366F1", "#4F46E5"]
    colors = [palette[i % len(palette)] for i in range(len(grouped))]

    fig = go.Figure(
        data=[
            go.Bar(
                x=grouped["visitors"],
                y=grouped["source_name"],
                orientation="h",
                marker=dict(color=colors, cornerradius=6),
                text=[f"{int(v):,}" for v in grouped["visitors"]],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Visitors: %{x:,.0f}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(t=12, b=12, l=12, r=36),
        height=max(240, 48 * len(grouped) + 60),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
        xaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Visitors"),
        yaxis=dict(showgrid=False),
    )
    return fig


# ---------------------------------------------------------------------------
# Shared Dashboard Sections
# ---------------------------------------------------------------------------

def _delta_tuple(val: float | None, suffix: str = "%", invert: bool = False) -> tuple[str | None, str]:
    """Format a MoM delta into (display_text, tone)."""
    if val is None:
        return None, "flat"
    arrow = "▲" if val > 0 else ("▼" if val < 0 else "•")
    sign = "+" if val > 0 else ""
    text = f"{arrow} {sign}{val}{suffix}"
    if val == 0:
        return text, "flat"
    is_good = val < 0 if invert else val > 0
    return text, "pos" if is_good else "neg"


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


# ---------------------------------------------------------------------------
# Tab Views for Active Business
# ---------------------------------------------------------------------------

def _render_overview_tab(
    business: dict,
    metrics_rows: list[dict],
    traffic_rows: list[dict],
) -> None:
    monthly_budget = float(business.get("monthly_budget", 0) or 0)
    score, completed, missing = compute_profile_completeness(business)
    summary = compute_dashboard_summary(metrics_rows)

    if summary["has_data"]:
        latest = summary["latest"]
        prev = summary["previous"]
        latest_lbl = format_month_label(latest["month"])
        prev_lbl = format_month_label(prev["month"]) if prev else None
        deltas = summary["deltas"]

        v_delta, v_tone = _delta_tuple(deltas.get("visitors"))
        l_delta, l_tone = _delta_tuple(deltas.get("leads"))
        c_delta, c_tone = _delta_tuple(deltas.get("conversion_rate"), suffix=" pp")
        s_delta, s_tone = _delta_tuple(deltas.get("marketing_spend"), invert=False)

        latest_conv = compute_conversion_rate(latest["leads"], latest["visitors"])
        note_suffix = f"vs {prev_lbl}" if prev_lbl else f"{latest_lbl} (log 2+ months for MoM)"

        k1, k2, k3, k4 = st.columns(4, gap="medium")
        with k1:
            render_kpi_card(
                label=f"Website Visitors ({latest_lbl})",
                value=f"{int(latest['visitors']):,}",
                note=note_suffix,
                icon="🌐",
                accent_color="#4F46E5",
                icon_bg="#EEF2FF",
                delta_text=v_delta,
                delta_tone=v_tone,
            )
        with k2:
            render_kpi_card(
                label=f"Total Leads ({latest_lbl})",
                value=f"{int(latest['leads']):,}",
                note=note_suffix,
                icon="👥",
                accent_color="#10B981",
                icon_bg="#ECFDF5",
                delta_text=l_delta,
                delta_tone=l_tone,
            )
        with k3:
            render_kpi_card(
                label=f"Conversion Rate ({latest_lbl})",
                value=f"{latest_conv:.2f}%",
                note="Leads ÷ Website Visitors",
                icon="🎯",
                accent_color="#0EA5E9",
                icon_bg="#F0F9FF",
                delta_text=c_delta,
                delta_tone=c_tone,
            )
        with k4:
            render_kpi_card(
                label=f"Marketing Spend ({latest_lbl})",
                value=format_inr(latest["marketing_spend"]),
                note=f"Saved budget: {format_inr(monthly_budget)}/mo",
                icon="💰",
                accent_color="#D97706",
                icon_bg="#FFFBEB",
                delta_text=s_delta,
                delta_tone=s_tone,
            )

        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

        # Compact cumulative insight strip
        s1, s2, s3, s4 = st.columns(4, gap="medium")
        with s1:
            st.metric(
                f"Cumulative Visitors ({summary['months_count']} mo)",
                f"{summary['total_visitors']:,}",
            )
        with s2:
            st.metric("Total Revenue (₹)", format_inr(summary["total_revenue"]))
        with s3:
            st.metric(
                "Avg. Cost Per Lead (CPL)",
                format_inr(summary["avg_cpl"]) if summary["total_leads"] > 0 else "—",
            )
        with s4:
            st.metric(
                "Overall ROAS",
                f"{summary['overall_roas']:.2f}x" if summary["total_spend"] > 0 else "—",
            )

        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

        # Primary trend chart
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Monthly Visitors &amp; Leads Performance</p>
<p class="gl-card-subtitle">Live SQLite data — dual-axis view tracking traffic volume alongside lead generation.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                _build_visitors_leads_chart(metrics_rows),
                width="stretch",
                config={"displayModeBar": False},
            )

        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

        # Spend vs Revenue & Conversion Rate
        c_left, c_right = st.columns(2, gap="large")
        with c_left:
            with st.container(border=True):
                st.markdown(
                    """<p class="gl-card-title">Marketing Spend vs Revenue (₹)</p>
<p class="gl-card-subtitle">Compare monthly ad investment against attributed sales revenue.</p>""",
                    unsafe_allow_html=True,
                )
                st.plotly_chart(
                    _build_spend_revenue_chart(metrics_rows),
                    width="stretch",
                    config={"displayModeBar": False},
                )
        with c_right:
            with st.container(border=True):
                st.markdown(
                    """<p class="gl-card-title">Conversion Rate Trend (%)</p>
<p class="gl-card-subtitle">Percentage of website visitors converting into leads each month.</p>""",
                    unsafe_allow_html=True,
                )
                st.plotly_chart(
                    _build_conversion_rate_chart(metrics_rows),
                    width="stretch",
                    config={"displayModeBar": False},
                )

    else:
        # Honest empty state when business exists but no metrics logged yet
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
                note="Log metrics or upload CSV to activate",
                icon="🌐",
                accent_color="#0EA5E9",
                icon_bg="#F0F9FF",
            )
        with k4:
            render_kpi_card(
                label="Total Leads / Conv.",
                value="—",
                note="Log metrics or upload CSV to activate",
                icon="👥",
                accent_color="#D97706",
                icon_bg="#FFFBEB",
            )

        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)
        st.info(
            "No monthly performance metrics logged yet for **"
            f"{business['name']}**. Open the **Log Monthly Metrics** tab above to enter your "
            "first month or upload a CSV file — all KPI cards, MoM deltas, and Plotly trend "
            "charts will update automatically!"
        )

    st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

    # Traffic Sources Breakdown (when present)
    if traffic_rows:
        with st.container(border=True):
            t_col1, t_col2 = st.columns([2.2, 1.0])
            with t_col1:
                st.markdown(
                    """<p class="gl-card-title">Traffic Sources Breakdown</p>
<p class="gl-card-subtitle">Aggregated visitors by acquisition channel from saved SQLite data.</p>""",
                    unsafe_allow_html=True,
                )
            with t_col2:
                unique_months = sorted({r["month"] for r in traffic_rows}, reverse=True)
                filter_opt = st.selectbox(
                    "Filter month",
                    options=["All Months"] + unique_months,
                    format_func=lambda m: m if m == "All Months" else format_month_label(m),
                    label_visibility="collapsed",
                    key="dash_traffic_filter",
                )
            filtered = (
                traffic_rows
                if filter_opt == "All Months"
                else [r for r in traffic_rows if r["month"] == filter_opt]
            )
            st.plotly_chart(
                _build_traffic_sources_chart(filtered),
                width="stretch",
                config={"displayModeBar": False},
            )
        st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

    # Budget Allocation & Profile Readiness row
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


def _render_metrics_entry_tab(business: dict, metrics_rows: list[dict]) -> None:
    biz_id = int(business["id"])
    default_month = datetime.now().strftime("%Y-%m")

    col_form, col_csv = st.columns([1.25, 1.0], gap="large")

    with col_form:
        st.markdown("#### Log or Update Monthly Metrics")
        st.caption(
            "Saving a month that already exists updates its values cleanly inside SQLite."
        )
        with st.form("log_monthly_metric_form", clear_on_submit=False):
            m1, m2 = st.columns(2)
            with m1:
                month = st.text_input(
                    "Month (YYYY-MM) *",
                    value=default_month,
                    placeholder="2026-12",
                )
                visitors = st.number_input(
                    "Website Visitors",
                    min_value=0,
                    value=0,
                    step=100,
                )
                conversions = st.number_input(
                    "Conversions (Customers / Sales)",
                    min_value=0,
                    value=0,
                    step=1,
                )
            with m2:
                marketing_spend = st.number_input(
                    "Marketing Spend (₹)",
                    min_value=0.0,
                    value=float(business.get("monthly_budget", 0) or 0),
                    step=500.0,
                    format="%.0f",
                )
                leads = st.number_input(
                    "Total Leads",
                    min_value=0,
                    value=0,
                    step=10,
                )
                revenue = st.number_input(
                    "Attributed Revenue (₹)",
                    min_value=0.0,
                    value=0.0,
                    step=1000.0,
                    format="%.0f",
                )
            notes = st.text_input(
                "Campaign Notes (optional)",
                value="",
                placeholder="e.g., Ran Diwali Instagram Reels + Google Search ads",
            )
            submitted = st.form_submit_button("Save Monthly Metrics", type="primary")

        if submitted:
            payload = {
                "month": month,
                "visitors": visitors,
                "leads": leads,
                "conversions": conversions,
                "marketing_spend": marketing_spend,
                "revenue": revenue,
                "notes": notes,
            }
            errors = validate_metric_payload(payload)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                upsert_monthly_metric(biz_id, payload)
                st.session_state["dash_flash"] = (
                    "success",
                    f"Saved metrics for {format_month_label(month.strip())} to SQLite.",
                )
                st.rerun()

    with col_csv:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Bulk Import via CSV</p>
<p class="gl-card-subtitle">Upload multiple months at once. Required columns: <code>month</code>, <code>visitors</code>, <code>leads</code>, <code>marketing_spend</code>.</p>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                label="Download Sample CSV Template",
                data=generate_sample_metrics_csv(),
                file_name="growthlens_monthly_metrics_template.csv",
                mime="text/csv",
                width="stretch",
            )
            st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
            uploaded = st.file_uploader(
                "Upload metrics CSV",
                type=["csv"],
                key="monthly_metrics_csv_uploader",
            )
            if uploaded is not None:
                valid_rows, parse_errors = parse_monthly_metrics_csv(uploaded.getvalue())
                for err in parse_errors:
                    st.warning(err)
                if valid_rows:
                    st.caption(f"Preview: **{len(valid_rows)}** valid row(s) ready to import.")
                    st.dataframe(
                        pd.DataFrame(valid_rows),
                        hide_index=True,
                        width="stretch",
                    )
                    if st.button(
                        f"Import {len(valid_rows)} Row(s) to SQLite",
                        type="primary",
                        key="confirm_csv_import",
                        width="stretch",
                    ):
                        imported = bulk_upsert_monthly_metrics(biz_id, valid_rows)
                        st.session_state["dash_flash"] = (
                            "success",
                            f"Imported {imported} month(s) of metrics into SQLite!",
                        )
                        st.rerun()

    st.markdown("<div style='height:1.1rem;'></div>", unsafe_allow_html=True)
    st.markdown(f"#### Saved Monthly Records ({len(metrics_rows)})")

    if not metrics_rows:
        st.caption("No monthly metrics saved yet.")
        return

    display_df = pd.DataFrame(
        [
            {
                "Month": format_month_label(r["month"]),
                "Visitors": int(r["visitors"]),
                "Leads": int(r["leads"]),
                "Conv. Rate": f"{compute_conversion_rate(r['leads'], r['visitors']):.2f}%",
                "Conversions": int(r["conversions"]),
                "Spend": format_inr(r["marketing_spend"]),
                "Revenue": format_inr(r["revenue"]),
                "ROAS": f"{compute_roas(r['revenue'], r['marketing_spend']):.2f}x"
                if float(r["marketing_spend"] or 0) > 0
                else "—",
                "Notes": r.get("notes", ""),
            }
            for r in reversed(metrics_rows)
        ]
    )
    st.dataframe(display_df, hide_index=True, width="stretch")

    # Quick delete control
    del_col1, del_col2, _ = st.columns([2.2, 1.2, 3.6])
    with del_col1:
        del_options = {
            int(r["id"]): f"{format_month_label(r['month'])} ({r['month']})"
            for r in reversed(metrics_rows)
        }
        del_id = st.selectbox(
            "Select month to delete",
            options=list(del_options.keys()),
            format_func=lambda mid: del_options[mid],
            label_visibility="collapsed",
            key="delete_metric_select",
        )
    with del_col2:
        if st.button("Delete Selected Month", key="delete_metric_btn"):
            delete_monthly_metric(del_id)
            st.session_state["dash_flash"] = ("info", "Deleted selected monthly metric row.")
            st.rerun()


def _render_traffic_sources_tab(business: dict, traffic_rows: list[dict]) -> None:
    biz_id = int(business["id"])
    default_month = datetime.now().strftime("%Y-%m")

    st.markdown("#### Log Traffic Source Breakdown")
    st.caption("Track where your website visitors come from each month (Google Search, Ads, Instagram, Direct, etc.).")

    with st.form("log_traffic_source_form", clear_on_submit=False):
        t1, t2, t3 = st.columns(3)
        with t1:
            month = st.text_input(
                "Month (YYYY-MM) *",
                value=default_month,
                placeholder="2026-12",
                key="traffic_month_input",
            )
        with t2:
            source = st.selectbox(
                "Traffic Source *",
                options=DEFAULT_TRAFFIC_SOURCES,
                key="traffic_source_select",
            )
        with t3:
            custom_source = st.text_input(
                "Custom Source (if 'Other')",
                value="",
                placeholder="e.g., WhatsApp Broadcast",
            )
        n1, n2 = st.columns(2)
        with n1:
            visitors = st.number_input("Visitors *", min_value=0, value=0, step=50, key="traffic_visitors")
        with n2:
            leads = st.number_input("Leads (optional)", min_value=0, value=0, step=5, key="traffic_leads")

        submitted = st.form_submit_button("Save Traffic Source", type="primary")

    if submitted:
        final_source = custom_source.strip() if source == "Other" and custom_source.strip() else source
        if not validate_month_str(month):
            st.error("Month must use YYYY-MM format (example: 2026-12).")
        elif not final_source:
            st.error("Please select or enter a traffic source.")
        else:
            upsert_traffic_source(biz_id, month.strip(), final_source, int(visitors), int(leads))
            st.session_state["dash_flash"] = (
                "success",
                f"Saved '{final_source}' ({format_month_label(month.strip())}) to SQLite.",
            )
            st.rerun()

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
    st.markdown(f"#### Saved Traffic Sources ({len(traffic_rows)})")

    if not traffic_rows:
        st.caption("No traffic source entries saved yet.")
        return

    df = pd.DataFrame(
        [
            {
                "Month": format_month_label(r["month"]),
                "Source": r["source_name"],
                "Visitors": int(r["visitors"]),
                "Leads": int(r["leads"]),
                "Conv. Rate": f"{compute_conversion_rate(r['leads'], r['visitors']):.2f}%",
            }
            for r in traffic_rows
        ]
    )
    st.dataframe(df, hide_index=True, width="stretch")

    d1, d2, _ = st.columns([2.6, 1.4, 3.0])
    with d1:
        options = {
            int(r["id"]): f"{format_month_label(r['month'])} — {r['source_name']} ({int(r['visitors']):,})"
            for r in traffic_rows
        }
        del_src_id = st.selectbox(
            "Select traffic source entry to delete",
            options=list(options.keys()),
            format_func=lambda sid: options[sid],
            label_visibility="collapsed",
            key="delete_traffic_select",
        )
    with d2:
        if st.button("Delete Entry", key="delete_traffic_btn"):
            delete_traffic_source(del_src_id)
            st.session_state["dash_flash"] = ("info", "Deleted traffic source entry.")
            st.rerun()


def render_dashboard_page(active_business: dict | None) -> None:
    """Entry point for Module 1: Dynamic Business Overview Dashboard."""
    badges = [("Phase 1–3 Live", "emerald")]
    if active_business:
        badges.append(("SQLite Connected", "indigo"))
    else:
        badges.append(("Empty Database", "amber"))

    render_page_header(
        title="Business Overview Dashboard",
        subtitle="Track monthly marketing KPIs, traffic sources, budget readiness, and growth trends.",
        badges=badges,
    )

    flash = st.session_state.pop("dash_flash", None)
    if flash:
        kind, msg = flash
        if kind == "success":
            st.success(msg)
        else:
            st.info(msg)

    if active_business is None:
        _render_empty_onboarding()
        return

    render_active_business_banner(active_business)

    biz_id = int(active_business["id"])
    metrics_rows = get_monthly_metrics(biz_id)
    traffic_rows = get_traffic_sources(biz_id)

    tab_overview, tab_metrics, tab_traffic = st.tabs(
        [
            "Overview",
            f"Log Monthly Metrics ({len(metrics_rows)})",
            f"Traffic Sources ({len(traffic_rows)})",
        ]
    )

    with tab_overview:
        _render_overview_tab(active_business, metrics_rows, traffic_rows)
    with tab_metrics:
        _render_metrics_entry_tab(active_business, metrics_rows)
    with tab_traffic:
        _render_traffic_sources_tab(active_business, traffic_rows)
