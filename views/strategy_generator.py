"""Phase 9: Module 7 — Marketing Strategy Generator View."""

from __future__ import annotations

import html
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner
from database.db import (
    delete_strategy,
    get_budget_items,
    get_competitors,
    get_leads,
    get_monthly_metrics,
    get_seo_audits,
    get_social_posts,
    get_strategies,
    save_strategy,
)
from utils.strategy_engine import (
    CHALLENGE_OPTIONS,
    generate_growth_strategy,
    strategy_to_csv_bytes,
    strategy_to_markdown,
)


def _score_color(score: int) -> str:
    if score >= 75:
        return "#10B981"
    if score >= 45:
        return "#F59E0B"
    return "#4F46E5"


def _build_growth_gauge(score: int) -> go.Figure:
    color = _score_color(score)
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "/100", "font": {"size": 28, "color": "#0F172A", "family": "Plus Jakarta Sans, sans-serif"}},
            title={"text": "<b>Growth Readiness</b>", "font": {"size": 14, "color": color}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#CBD5E1"},
                "bar": {"color": color, "thickness": 0.72},
                "bgcolor": "#F1F5F9",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 45], "color": "#EEF2FF"},
                    {"range": [45, 75], "color": "#FEF3C7"},
                    {"range": [75, 100], "color": "#D1FAE5"},
                ],
            },
        )
    )
    fig.update_layout(height=230, margin=dict(t=32, b=10, l=22, r=22), paper_bgcolor="rgba(0,0,0,0)")
    return fig


def _build_score_breakdown_chart(breakdown: dict[str, int]) -> go.Figure:
    max_map = {
        "Profile Foundation": 20,
        "Website & SEO": 25,
        "Social Engagement": 20,
        "Lead Pipeline": 20,
        "Budget & Competitors": 15,
    }
    pillars = list(breakdown.keys())
    pct_scores = [round((breakdown[p] / max_map.get(p, 20)) * 100) for p in pillars]

    fig = go.Figure(
        data=[
            go.Bar(
                x=pct_scores,
                y=pillars,
                orientation="h",
                marker=dict(color="#4F46E5", cornerradius=6),
                text=[f"{breakdown[p]}/{max_map.get(p, 20)}" for p in pillars],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Score: %{x}%<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=230,
        margin=dict(t=10, b=12, l=12, r=42),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(range=[0, 118], showgrid=True, gridcolor="#EEF2F7", title="Readiness (%)"),
        yaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _render_strategy_report(strategy: dict) -> None:
    score = int(strategy.get("growth_score", 0) or 0)
    signals = strategy.get("signals", {}) or {}
    breakdown = signals.get("score_breakdown", {}) or {}
    recs = strategy.get("recommendations", []) or []
    roadmap = strategy.get("roadmap", {}) or {}

    st.markdown(
        f"""<div class="gl-biz-banner" style="border-left-color:{_score_color(score)};margin-top:0.8rem;">
<div>
<p class="gl-biz-name" style="font-size:1.1rem;">{html.escape(str(strategy.get("title", "Growth Strategy")))}</p>
<p style="font-size:0.86rem;color:#475569;margin:0.25rem 0 0 0;">{html.escape(str(strategy.get("summary", "")).replace("**", ""))}</p>
</div>
<div class="gl-header-badges">
<span class="gl-pill gl-pill-emerald">Score: {score}/100</span>
<span class="gl-pill gl-pill-indigo">{len(recs)} Actions</span>
</div>
</div>""",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1.0, 1.35], gap="large")
    with c1:
        with st.container(border=True):
            st.plotly_chart(_build_growth_gauge(score), width="stretch", config={"displayModeBar": False})
    with c2:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Score Breakdown by Growth Pillar</p>
<p class="gl-card-subtitle">Weighted from your live SQLite data across all GrowthLens modules.</p>""",
                unsafe_allow_html=True,
            )
            if breakdown:
                st.plotly_chart(_build_score_breakdown_chart(breakdown), width="stretch", config={"displayModeBar": False})

    # Export buttons
    e1, e2, _ = st.columns([1.6, 1.6, 3.8])
    with e1:
        st.download_button(
            "Download Strategy (Markdown)",
            data=strategy_to_markdown(strategy).encode("utf-8"),
            file_name="growthlens_strategy_plan.md",
            mime="text/markdown",
            width="stretch",
        )
    with e2:
        st.download_button(
            "Download Actions (CSV)",
            data=strategy_to_csv_bytes(strategy),
            file_name="growthlens_strategy_actions.csv",
            mime="text/csv",
            width="stretch",
        )

    st.markdown("#### Prioritized Growth Recommendations")
    for prio, pill_cls, heading in (
        ("High", "gl-pill-amber", "High Priority (Do First)"),
        ("Medium", "gl-pill-sky", "Medium Priority (Growth Drivers)"),
        ("Low", "gl-pill-emerald", "Quick Wins & Scale Opportunities"),
    ):
        group = [r for r in recs if r.get("priority") == prio]
        if not group:
            continue
        with st.expander(f"{heading} ({len(group)})", expanded=(prio == "High")):
            cards = []
            for r in group:
                cards.append(
                    f'<div class="gl-check-row" style="align-items:flex-start;flex-direction:column;gap:0.25rem;padding:0.7rem 0;">'
                    f'<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;">'
                    f'<span class="gl-pill {pill_cls}">{html.escape(prio)}</span>'
                    f'<span class="gl-pill gl-pill-indigo">{html.escape(str(r.get("pillar", "")))}</span>'
                    f'<strong style="color:#0F172A;font-size:0.88rem;">{html.escape(str(r.get("problem", "")))}</strong>'
                    f'</div>'
                    f'<div style="font-size:0.85rem;color:#334155;">✅ <strong>Action:</strong> {html.escape(str(r.get("action", "")))}</div>'
                    f'<div style="font-size:0.8rem;color:#64748B;">🎯 <strong>Impact:</strong> {html.escape(str(r.get("impact", "")))} &nbsp;·&nbsp; <strong>Track:</strong> {html.escape(str(r.get("metric", "")))}</div>'
                    f'</div>'
                )
            st.markdown("".join(cards), unsafe_allow_html=True)

    st.markdown("#### Execution Roadmap")
    r1, r2 = st.columns(2, gap="large")
    with r1:
        items_30 = "".join(
            f'<div class="gl-check-row"><span style="font-size:0.85rem;color:#1E293B;">☐ {html.escape(s)}</span></div>'
            for s in roadmap.get("days_30", [])
        )
        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">30-Day Quick-Win Plan</p>
<p class="gl-card-subtitle">Immediate weekly execution checklist.</p>
{items_30}
</div>""",
            unsafe_allow_html=True,
        )
    with r2:
        items_90 = "".join(
            f'<div class="gl-check-row"><span style="font-size:0.85rem;color:#1E293B;">☐ {html.escape(s)}</span></div>'
            for s in roadmap.get("days_90", [])
        )
        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">90-Day Growth Plan</p>
<p class="gl-card-subtitle">Scale winning channels and compound organic reach.</p>
{items_90}
</div>""",
            unsafe_allow_html=True,
        )


def render_strategy_generator_page(active_business: dict | None) -> None:
    """Entry point for Module 7: Marketing Strategy Generator."""
    render_page_header(
        title="Marketing Strategy Generator",
        subtitle="Synthesize signals from all GrowthLens modules into prioritized actions and a 30/90-day roadmap.",
        badges=[("Phase 9 • Live", "emerald"), ("Cross-Module Engine", "indigo")],
    )

    if active_business is None:
        st.info(
            "Create a **Business Profile** first so GrowthLens can tailor strategies to your "
            "industry, city, audience, and live marketing data."
        )
        if st.button("+ Create Business Profile", type="primary"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
        return

    render_active_business_banner(active_business)
    biz_id = int(active_business["id"])

    monthly_metrics = get_monthly_metrics(biz_id)
    seo_audits = get_seo_audits(biz_id)
    competitors = get_competitors(biz_id)
    social_posts = get_social_posts(biz_id)
    leads = get_leads(biz_id)
    budget_items = get_budget_items(biz_id)
    saved_strategies = get_strategies(biz_id)

    tab_gen, tab_history = st.tabs(
        ["Generate Strategy", f"Saved Strategies ({len(saved_strategies)})"]
    )

    with tab_gen:
        # Show connected data sources strip
        badges_html = []
        for label, is_connected, detail in (
            ("Profile", True, "Connected"),
            ("Metrics", bool(monthly_metrics), f"{len(monthly_metrics)} mo"),
            ("SEO", bool(seo_audits), f"{seo_audits[0]['seo_score']}/100" if seo_audits else "None"),
            ("Competitors", bool(competitors), f"{len(competitors)}"),
            ("Social", bool(social_posts), f"{len(social_posts)} posts"),
            ("Leads", bool(leads), f"{len(leads)}"),
            ("Budget", bool(budget_items), f"{len(budget_items)}"),
        ):
            cls = "gl-pill-emerald" if is_connected else "gl-pill-slate"
            badges_html.append(f'<span class="gl-pill {cls}">{html.escape(label)}: {html.escape(detail)}</span>')
        st.markdown(
            f'<div class="gl-header-badges" style="margin-bottom:0.85rem;">{"".join(badges_html)}</div>',
            unsafe_allow_html=True,
        )

        with st.form("generate_strategy_form"):
            title = st.text_input(
                "Strategy Plan Title",
                value=f"{active_business['name']} — Growth Plan ({datetime.now().strftime('%b %Y')})",
            )
            challenges = st.multiselect(
                "Current Marketing Challenges (optional)",
                options=CHALLENGE_OPTIONS,
                help="Select any pain points to emphasize tailored recommendations.",
            )
            custom_note = st.text_input(
                "Custom Focus or Upcoming Campaign (optional)",
                placeholder="e.g., Launching festive collection next month, want 2x WhatsApp orders",
            )
            submitted = st.form_submit_button("Generate & Save Growth Strategy", type="primary")

        if submitted:
            strategy = generate_growth_strategy(
                business=active_business,
                monthly_metrics=monthly_metrics,
                seo_audits=seo_audits,
                competitors=competitors,
                social_posts=social_posts,
                leads=leads,
                budget_items=budget_items,
                selected_challenges=challenges,
                title=title,
                custom_note=custom_note,
            )
            sid = save_strategy(biz_id, strategy)
            strategy["id"] = sid
            st.session_state["last_strategy"] = strategy
            st.success(
                f"Generated strategy! Growth Readiness Score: **{strategy['growth_score']}/100** "
                "(saved to SQLite history)."
            )
            saved_strategies = get_strategies(biz_id)

        active_report = st.session_state.get("last_strategy")
        if active_report is None and saved_strategies:
            active_report = saved_strategies[0]

        if active_report:
            _render_strategy_report(active_report)
        else:
            st.caption("Click **Generate & Save Growth Strategy** above to produce your tailored growth plan.")

    with tab_history:
        if not saved_strategies:
            st.caption("No strategies saved yet.")
            return

        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Date (UTC)": s["created_at"],
                        "Title": s["title"],
                        "Score": f"{int(s['growth_score'])}/100",
                        "Recommendations": len(s.get("recommendations", [])),
                    }
                    for s in saved_strategies
                ]
            ),
            hide_index=True,
            width="stretch",
        )

        c1, c2, c3 = st.columns([2.8, 1.1, 1.1])
        with c1:
            options = {
                int(s["id"]): f"#{s['id']} · {s['created_at'][:10]} · {s['title']} ({s['growth_score']}/100)"
                for s in saved_strategies
            }
            sel_id = st.selectbox(
                "Select saved strategy",
                options=list(options.keys()),
                format_func=lambda sid: options[sid],
                label_visibility="collapsed",
                key="strat_hist_sel",
            )
        with c2:
            if st.button("View Plan", key="strat_view_btn", width="stretch"):
                chosen = next((s for s in saved_strategies if int(s["id"]) == sel_id), None)
                if chosen:
                    st.session_state["last_strategy"] = chosen
                    st.info(f"Loaded strategy #{sel_id} — open **Generate Strategy** tab to inspect it.")
        with c3:
            if st.button("Delete Plan", key="strat_del_btn", width="stretch"):
                delete_strategy(sel_id)
                last = st.session_state.get("last_strategy")
                if last and last.get("id") == sel_id:
                    st.session_state.pop("last_strategy", None)
                st.rerun()
