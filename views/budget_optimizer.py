"""Phase 8: Module 6 — Marketing Budget Optimizer & ROI Calculator View."""

from __future__ import annotations

import html
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner, render_kpi_card
from database.db import delete_budget_item, get_budget_items, upsert_budget_item
from utils.budget_utils import (
    MARKETING_CHANNELS,
    budget_items_to_csv_bytes,
    compute_budget_summary,
    compute_cpa,
    compute_cpc,
    compute_ctr,
    compute_roas,
    enrich_budget_row,
    generate_starter_plan,
    suggest_reallocation,
)
from utils.metrics import format_month_label, validate_month_str
from utils.validators import format_inr


# ---------------------------------------------------------------------------
# Plotly Charts
# ---------------------------------------------------------------------------

def _build_spend_comparison_chart(platform_rows: list[dict]) -> go.Figure:
    """Grouped bar chart comparing Planned Budget vs Actual Spend (₹) per channel."""
    df = pd.DataFrame(platform_rows)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["platform"],
            y=df["planned_budget"],
            name="Planned Budget (₹)",
            marker=dict(color="#6366F1", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Planned: ₹%{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df["platform"],
            y=df["actual_spend"],
            name="Actual Spend (₹)",
            marker=dict(color="#0EA5E9", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Spent: ₹%{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="group",
        height=280,
        margin=dict(t=20, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Amount (₹)"),
        xaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _build_roas_chart(platform_rows: list[dict]) -> go.Figure:
    """Horizontal bar chart showing ROAS (x) by platform with 3x benchmark line."""
    spend_rows = [r for r in platform_rows if float(r.get("actual_spend", 0)) > 0]
    if not spend_rows:
        spend_rows = platform_rows
    df = pd.DataFrame(spend_rows).sort_values("roas", ascending=True)
    colors = ["#10B981" if r >= 3.0 else ("#F59E0B" if r >= 1.5 else "#E11D48") for r in df["roas"]]

    fig = go.Figure(
        data=[
            go.Bar(
                x=df["roas"],
                y=df["platform"],
                orientation="h",
                marker=dict(color=colors, cornerradius=6),
                text=[f"{v:.2f}x" for v in df["roas"]],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>ROAS: %{x:.2f}x<extra></extra>",
            )
        ]
    )
    fig.add_vline(x=3.0, line_dash="dash", line_color="#64748B", annotation_text="3x Target", annotation_position="top right")
    fig.update_layout(
        height=max(245, 44 * len(df) + 70),
        margin=dict(t=22, b=16, l=12, r=48),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="ROAS (x)", rangemode="tozero"),
        yaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _build_allocator_donut(allocations: list[tuple[str, float, str]]) -> go.Figure:
    """Donut chart visualizing live interactive budget allocation."""
    labels = [a[0] for a in allocations]
    values = [a[1] for a in allocations]
    colors = [a[2] for a in allocations]
    total = sum(values)
    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.6,
                marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
                textinfo="percent",
                textfont=dict(size=12, color="#FFFFFF"),
                hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=265,
        margin=dict(t=12, b=12, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=True,
        legend=dict(orientation="h", yanchor="top", y=-0.04, xanchor="center", x=0.5),
        annotations=[
            dict(
                text=f"<b>{format_inr(total)}</b><br><span style='font-size:11px;color:#64748B'>allocated</span>",
                x=0.5,
                y=0.5,
                font=dict(size=14, color="#0F172A", family="Plus Jakarta Sans, sans-serif"),
                showarrow=False,
            )
        ],
    )
    return fig


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

def _render_overview_tab(business: dict, all_items: list[dict]) -> None:
    target_budget = float(business.get("monthly_budget", 0) or 0)
    if not all_items:
        st.info(
            "No campaign budgets saved yet for **"
            f"{business['name']}**. Use **Log Campaign Budget** or **Allocator & Calculator** "
            "to save your monthly channel plan and track **CPC, CPA, CTR & ROAS**!"
        )
        return

    unique_months = sorted({i["month"] for i in all_items}, reverse=True)
    fcol, ecol = st.columns([1.8, 1.2])
    with fcol:
        selected_month = st.selectbox(
            "Filter month",
            options=["All Months"] + unique_months,
            format_func=lambda m: m if m == "All Months" else format_month_label(m),
            key="budget_month_filter",
        )
    filtered = all_items if selected_month == "All Months" else [i for i in all_items if i["month"] == selected_month]
    with ecol:
        st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
        st.download_button(
            "Download Budget Report (CSV)",
            data=budget_items_to_csv_bytes(filtered),
            file_name="growthlens_budget_report.csv",
            mime="text/csv",
            width="stretch",
        )

    summary = compute_budget_summary(filtered, target_budget=target_budget)
    plat_rows = summary["platform_rows"]

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card(
            label="Planned Budget",
            value=format_inr(summary["total_planned"]),
            note=f"Profile target: {format_inr(target_budget)}/mo",
            icon="📋",
            accent_color="#4F46E5",
            icon_bg="#EEF2FF",
        )
    with k2:
        render_kpi_card(
            label="Actual Spend",
            value=format_inr(summary["total_spend"]),
            note=f"{len(plat_rows)} active channel(s)",
            icon="💸",
            accent_color="#0EA5E9",
            icon_bg="#F0F9FF",
        )
    with k3:
        render_kpi_card(
            label="Revenue Attributed",
            value=format_inr(summary["total_revenue"]),
            note=f"{summary['total_conversions']:,} conversion(s)",
            icon="📈",
            accent_color="#10B981",
            icon_bg="#ECFDF5",
        )
    with k4:
        roas_txt = f"{summary['overall_roas']:.2f}x" if summary["total_spend"] > 0 else "—"
        best = summary.get("best_roas_channel")
        render_kpi_card(
            label="Overall ROAS",
            value=roas_txt,
            note=f"Best: {best['platform']} ({best['roas']:.2f}x)" if best else "Revenue ÷ Ad Spend",
            icon="🏆",
            accent_color="#D97706",
            icon_bg="#FFFBEB",
        )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4, gap="medium")
    with m1:
        st.metric("Avg. CPC (Cost/Click)", format_inr(summary["overall_cpc"]) if summary["total_clicks"] > 0 else "—")
    with m2:
        st.metric("Avg. CPA (Cost/Acq.)", format_inr(summary["overall_cpa"]) if summary["total_conversions"] > 0 else "—")
    with m3:
        st.metric("Overall CTR", f"{summary['overall_ctr']:.2f}%" if summary["total_impressions"] > 0 else "—")
    with m4:
        st.metric("Total Clicks", f"{summary['total_clicks']:,}")

    st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Planned Budget vs Actual Spend (₹)</p>
<p class="gl-card-subtitle">Monitor pacing and spot overspending across marketing platforms.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(_build_spend_comparison_chart(plat_rows), width="stretch", config={"displayModeBar": False})
    with c2:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">ROAS by Platform (x)</p>
<p class="gl-card-subtitle">Green ≥ 3x target · Amber 1.5–3x · Rose &lt; 1.5x.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(_build_roas_chart(plat_rows), width="stretch", config={"displayModeBar": False})

    st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

    tips = suggest_reallocation(plat_rows)
    if tips:
        rows_html = "".join(
            f'<div class="gl-check-row" style="align-items:flex-start;flex-direction:column;gap:0.2rem;padding:0.5rem 0;">'
            f'<span class="gl-pill gl-pill-{html.escape(t["tone"])}">{html.escape(t["channel"])}</span>'
            f'<span style="color:#334155;font-size:0.86rem;">{html.escape(t["action"])}</span>'
            f"</div>"
            for t in tips
        )
        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">Budget Optimization Insights</p>
<p class="gl-card-subtitle">Automated reallocation suggestions based on your CPC, CPA, CTR, and ROAS.</p>
{rows_html}
</div>""",
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    st.markdown("#### Channel Performance Breakdown")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Platform": r["platform"],
                    "Planned": format_inr(r["planned_budget"]),
                    "Spent": format_inr(r["actual_spend"]),
                    "Impressions": f"{int(r['impressions']):,}",
                    "Clicks": f"{int(r['clicks']):,}",
                    "CTR": f"{r['ctr']:.2f}%",
                    "CPC": format_inr(r["cpc"]) if r["clicks"] > 0 else "—",
                    "Conversions": int(r["conversions"]),
                    "CPA": format_inr(r["cpa"]) if r["conversions"] > 0 else "—",
                    "Revenue": format_inr(r["revenue"]),
                    "ROAS": f"{r['roas']:.2f}x" if r["actual_spend"] > 0 else "—",
                }
                for r in plat_rows
            ]
        ),
        hide_index=True,
        width="stretch",
    )


def _render_log_tab(business: dict, all_items: list[dict]) -> None:
    biz_id = int(business["id"])
    default_month = datetime.now().strftime("%Y-%m")

    st.markdown("#### Log Monthly Channel Budget & Performance")
    st.caption("Saving the same `Month + Platform` updates that record cleanly in SQLite.")

    with st.form("log_budget_item_form", clear_on_submit=False):
        r1c1, r1c2, r1c3 = st.columns(3)
        with r1c1:
            month = st.text_input("Month (YYYY-MM) *", value=default_month, placeholder="2026-12")
            planned_budget = st.number_input("Planned Budget (₹)", min_value=0.0, value=0.0, step=500.0, format="%.0f")
        with r1c2:
            platform = st.selectbox("Platform *", MARKETING_CHANNELS)
            actual_spend = st.number_input("Actual Spend (₹)", min_value=0.0, value=0.0, step=500.0, format="%.0f")
        with r1c3:
            revenue = st.number_input("Attributed Revenue (₹)", min_value=0.0, value=0.0, step=1000.0, format="%.0f")
            conversions = st.number_input("Conversions / Sales", min_value=0, value=0, step=1)

        r2c1, r2c2, r2c3 = st.columns(3)
        with r2c1:
            impressions = st.number_input("Impressions", min_value=0, value=0, step=500)
        with r2c2:
            clicks = st.number_input("Clicks", min_value=0, value=0, step=25)
        with r2c3:
            notes = st.text_input("Notes (optional)", placeholder="e.g., Search brand keywords")

        submitted = st.form_submit_button("Save Campaign Budget", type="primary")

    if submitted:
        if not validate_month_str(month):
            st.error("Month must use YYYY-MM format (example: 2026-12).")
        else:
            upsert_budget_item(
                biz_id,
                {
                    "month": month.strip(),
                    "platform": platform,
                    "planned_budget": planned_budget,
                    "actual_spend": actual_spend,
                    "impressions": impressions,
                    "clicks": clicks,
                    "conversions": conversions,
                    "revenue": revenue,
                    "notes": notes,
                },
            )
            roas = compute_roas(revenue, actual_spend)
            st.session_state["budget_flash"] = (
                "success",
                f"Saved {platform} ({format_month_label(month.strip())}) — ROAS: {roas:.2f}x.",
            )
            st.rerun()

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
    st.markdown(f"#### Saved Budget Entries ({len(all_items)})")
    if not all_items:
        st.caption("No campaign budgets saved yet.")
        return

    enriched = [enrich_budget_row(i) for i in all_items]
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Month": format_month_label(r["month"]),
                    "Platform": r["platform"],
                    "Planned": format_inr(r["planned_budget"]),
                    "Spent": format_inr(r["actual_spend"]),
                    "Clicks": int(r["clicks"]),
                    "CTR": f"{r['ctr']:.2f}%",
                    "CPC": format_inr(r["cpc"]) if r["clicks"] > 0 else "—",
                    "Conv.": int(r["conversions"]),
                    "CPA": format_inr(r["cpa"]) if r["conversions"] > 0 else "—",
                    "Revenue": format_inr(r["revenue"]),
                    "ROAS": f"{r['roas']:.2f}x" if r["actual_spend"] > 0 else "—",
                }
                for r in enriched
            ]
        ),
        hide_index=True,
        width="stretch",
    )

    d1, d2, _ = st.columns([2.6, 1.3, 3.1])
    with d1:
        options = {
            int(r["id"]): f"{format_month_label(r['month'])} — {r['platform']} ({format_inr(r['planned_budget'])})"
            for r in enriched
        }
        del_id = st.selectbox(
            "Select entry to delete",
            options=list(options.keys()),
            format_func=lambda iid: options[iid],
            label_visibility="collapsed",
            key="del_budget_sel",
        )
    with d2:
        if st.button("Delete Entry", key="del_budget_btn", width="stretch"):
            delete_budget_item(del_id)
            st.session_state["budget_flash"] = ("info", "Deleted budget entry.")
            st.rerun()


def _render_allocator_tab(business: dict) -> None:
    biz_id = int(business["id"])
    saved_budget = float(business.get("monthly_budget", 0) or 0)
    default_total = saved_budget if saved_budget > 0 else 15000.0
    starter = generate_starter_plan(default_total)

    st.markdown("#### Interactive Monthly Budget Allocator")
    st.caption(
        "Adjust channel shares and save the monthly plan directly to SQLite. "
        "Defaults mirror the **40% / 33% / 13% / 13%** starter split (₹15,000 → ₹6k / ₹5k / ₹2k / ₹2k)."
    )

    left, right = st.columns([1.2, 1.0], gap="large")
    with left:
        plan_month = st.text_input("Target Month (YYYY-MM)", value=datetime.now().strftime("%Y-%m"), key="alloc_month")
        total_budget = st.number_input(
            "Total Monthly Budget (₹)",
            min_value=0.0,
            value=default_total,
            step=1000.0,
            format="%.0f",
            key="alloc_total",
        )
        g_ads = st.slider("Google Ads (%)", 0, 100, 40, key="alloc_g")
        m_ads = st.slider("Meta Ads (%)", 0, 100, 33, key="alloc_m")
        seo_pct = st.slider("SEO (%)", 0, 100, 13, key="alloc_seo")
        content_pct = st.slider("Content Marketing (%)", 0, 100, 14, key="alloc_content")

        total_pct = g_ads + m_ads + seo_pct + content_pct
        if total_pct != 100:
            st.warning(f"Allocation sums to **{total_pct}%** — adjust sliders so they total **100%**.")
        else:
            st.success("Allocation totals **100%** — ready to save!")

        allocations = [
            ("Google Ads", round(total_budget * (g_ads / 100.0)), "#4F46E5"),
            ("Meta Ads", round(total_budget * (m_ads / 100.0)), "#0EA5E9"),
            ("SEO", round(total_budget * (seo_pct / 100.0)), "#10B981"),
            ("Content Marketing", round(total_budget * (content_pct / 100.0)), "#F59E0B"),
        ]
        # Keep sum exact when percentages total 100
        if total_pct == 100 and total_budget > 0:
            diff = round(total_budget) - sum(a[1] for a in allocations)
            allocations[0] = (allocations[0][0], allocations[0][1] + diff, allocations[0][2])

        if st.button("Save Planned Budget to SQLite", type="primary", disabled=(total_pct != 100)):
            if not validate_month_str(plan_month):
                st.error("Target month must use YYYY-MM format.")
            else:
                for name, amount, _ in allocations:
                    upsert_budget_item(
                        biz_id,
                        {
                            "month": plan_month.strip(),
                            "platform": name,
                            "planned_budget": amount,
                            "actual_spend": 0.0,
                            "impressions": 0,
                            "clicks": 0,
                            "conversions": 0,
                            "revenue": 0.0,
                            "notes": "Saved from Budget Allocator",
                        },
                    )
                st.session_state["budget_flash"] = (
                    "success",
                    f"Saved 4-channel budget plan ({format_inr(total_budget)}) for {format_month_label(plan_month.strip())}.",
                )
                st.rerun()

    with right:
        with st.container(border=True):
            st.plotly_chart(_build_allocator_donut(allocations), width="stretch", config={"displayModeBar": False})
            st.dataframe(
                pd.DataFrame(
                    [
                        {"Platform": name, "Amount": format_inr(amt)}
                        for name, amt, _ in allocations
                    ]
                ),
                hide_index=True,
                width="stretch",
            )

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("#### Quick CPC · CPA · CTR · ROAS Calculator")
    st.caption("Test ad scenarios instantly (example: **₹5,000** spend generating **₹20,000** revenue = **4.00x ROAS**).")

    qc1, qc2, qc3, qc4 = st.columns(4)
    with qc1:
        q_spend = st.number_input("Ad Spend (₹)", min_value=0.0, value=5000.0, step=500.0, format="%.0f", key="q_spend")
    with qc2:
        q_impr = st.number_input("Impressions", min_value=0, value=25000, step=1000, key="q_impr")
    with qc3:
        q_clicks = st.number_input("Clicks", min_value=0, value=500, step=50, key="q_clicks")
    with qc4:
        q_convs = st.number_input("Conversions", min_value=0, value=20, step=1, key="q_convs")
    q_rev = st.number_input("Revenue Generated (₹)", min_value=0.0, value=20000.0, step=1000.0, format="%.0f", key="q_rev")

    r1, r2, r3, r4 = st.columns(4, gap="medium")
    with r1:
        render_kpi_card("CPC", format_inr(compute_cpc(q_spend, q_clicks)), "Spend ÷ Clicks", "🖱️", "#4F46E5", "#EEF2FF")
    with r2:
        render_kpi_card("CPA", format_inr(compute_cpa(q_spend, q_convs)), "Spend ÷ Conversions", "🎯", "#0EA5E9", "#F0F9FF")
    with r3:
        render_kpi_card("CTR", f"{compute_ctr(q_clicks, q_impr):.2f}%", "Clicks ÷ Impressions × 100", "📊", "#D97706", "#FFFBEB")
    with r4:
        render_kpi_card("ROAS", f"{compute_roas(q_rev, q_spend):.2f}x", "Revenue ÷ Ad Spend", "🚀", "#10B981", "#ECFDF5")


def render_budget_optimizer_page(active_business: dict | None) -> None:
    """Entry point for Module 6: Marketing Budget Optimizer."""
    render_page_header(
        title="Marketing Budget Optimizer",
        subtitle="Plan monthly channel budgets and optimize CPC, CPA, CTR, and ROAS.",
        badges=[("Phase 8 • Live", "emerald"), ("CPC · CPA · CTR · ROAS", "indigo")],
    )

    flash = st.session_state.pop("budget_flash", None)
    if flash:
        kind, msg = flash
        if kind == "success":
            st.success(msg)
        else:
            st.info(msg)

    if active_business is None:
        st.info(
            "Create a **Business Profile** first so your monthly budget plans and campaign "
            "ROI stats save permanently in SQLite."
        )
        if st.button("+ Create Business Profile", type="primary"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
        return

    render_active_business_banner(active_business)
    all_items = get_budget_items(int(active_business["id"]))

    tab_overview, tab_log, tab_alloc = st.tabs(
        [
            "Budget Overview & ROI",
            f"Log Campaign Budget ({len(all_items)})",
            "Allocator & Calculator",
        ]
    )

    with tab_overview:
        _render_overview_tab(active_business, all_items)
    with tab_log:
        _render_log_tab(active_business, all_items)
    with tab_alloc:
        _render_allocator_tab(active_business)
