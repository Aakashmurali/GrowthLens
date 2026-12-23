"""Phase 10: Module 8 — Executive Reports & Exports Center (PDF + CSV/ZIP Bundle)."""

from __future__ import annotations

import re

import pandas as pd
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner, render_kpi_card
from database.db import (
    get_budget_items,
    get_competitors,
    get_leads,
    get_monthly_metrics,
    get_seo_audits,
    get_social_posts,
    get_strategies,
    get_traffic_sources,
)
from utils.budget_utils import compute_budget_summary, enrich_budget_row
from utils.lead_utils import compute_lead_summary
from utils.metrics import compute_dashboard_summary
from utils.report_generator import (
    ALL_SECTIONS,
    build_csv_bundle_zip,
    build_pdf_report,
)
from utils.social_analytics import compute_social_summary
from utils.strategy_engine import generate_growth_strategy
from utils.validators import format_inr


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", str(name).strip()).strip("_")
    return cleaned or "Business"


def render_reports_insights_page(active_business: dict | None) -> None:
    """Entry point for Module 8: Reports & Insights Center."""
    render_page_header(
        title="Reports & Insights Center",
        subtitle="Compile an executive branded PDF growth report and export all GrowthLens data as CSV or ZIP.",
        badges=[("Phase 10 • Live", "emerald"), ("PDF (ReportLab) + CSV/ZIP", "indigo")],
    )

    if active_business is None:
        st.info(
            "Create a **Business Profile** first to compile executive PDF reports and CSV "
            "export bundles from your saved SQLite workspace."
        )
        if st.button("+ Create Business Profile", type="primary"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
        return

    render_active_business_banner(active_business)
    biz_id = int(active_business["id"])
    safe_biz = _safe_filename(active_business.get("name", "Business"))

    monthly_metrics = get_monthly_metrics(biz_id)
    traffic_sources = get_traffic_sources(biz_id)
    seo_audits = get_seo_audits(biz_id)
    competitors = get_competitors(biz_id)
    social_posts = get_social_posts(biz_id)
    leads = get_leads(biz_id)
    budget_items = get_budget_items(biz_id)
    strategies = get_strategies(biz_id)

    # Data Coverage KPI Row
    total_records = (
        len(monthly_metrics)
        + len(traffic_sources)
        + len(seo_audits)
        + len(competitors)
        + len(social_posts)
        + len(leads)
        + len(budget_items)
        + len(strategies)
    )
    sections_ready = sum(
        [
            1,  # Business Profile
            1 if monthly_metrics else 0,
            1 if seo_audits else 0,
            1 if competitors else 0,
            1 if social_posts else 0,
            1 if leads else 0,
            1 if budget_items else 0,
            1 if strategies else 0,
        ]
    )

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card(
            label="Modules With Data",
            value=f"{sections_ready} / 8",
            note="Empty sections auto-note cleanly",
            icon="📦",
            accent_color="#4F46E5",
            icon_bg="#EEF2FF",
        )
    with k2:
        render_kpi_card(
            label="Total Records",
            value=f"{total_records:,}",
            note="Stored in local SQLite DB",
            icon="🗄️",
            accent_color="#0EA5E9",
            icon_bg="#F0F9FF",
        )
    with k3:
        latest_seo = seo_audits[0] if seo_audits else None
        render_kpi_card(
            label="Latest SEO Score",
            value=f"{int(latest_seo['seo_score'])}/100" if latest_seo else "—",
            note=f"{len(seo_audits)} audit(s) saved",
            icon="🔍",
            accent_color="#10B981",
            icon_bg="#ECFDF5",
        )
    with k4:
        ms = compute_dashboard_summary(monthly_metrics)
        render_kpi_card(
            label="Overall ROAS",
            value=f"{ms['overall_roas']:.2f}x" if ms["has_data"] and ms["total_spend"] > 0 else "—",
            note=f"{len(strategies)} saved strategy plan(s)",
            icon="🚀",
            accent_color="#D97706",
            icon_bg="#FFFBEB",
        )

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    tab_export, tab_preview = st.tabs(["Export PDF & CSV Bundle", "Executive Summary Preview"])

    with tab_export:
        left, right = st.columns([1.25, 1.0], gap="large")

        with left:
            with st.container(border=True):
                st.markdown(
                    """<p class="gl-card-title">1. Executive PDF Growth Report (ReportLab)</p>
<p class="gl-card-subtitle">Select which sections to include in your branded downloadable PDF.</p>""",
                    unsafe_allow_html=True,
                )
                chosen_sections: list[str] = []
                c_a, c_b = st.columns(2)
                for idx, (sec_key, sec_label) in enumerate(ALL_SECTIONS):
                    col = c_a if idx < 4 else c_b
                    with col:
                        if st.checkbox(sec_label, value=True, key=f"pdf_sec_{sec_key}"):
                            chosen_sections.append(sec_key)

                st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
                if not chosen_sections:
                    st.warning("Select at least one section to generate a PDF report.")
                else:
                    if st.button("Generate Executive PDF Report", type="primary", width="stretch"):
                        with st.spinner("Compiling branded GrowthLens PDF report..."):
                            pdf_bytes = build_pdf_report(
                                business=active_business,
                                monthly_metrics=monthly_metrics,
                                traffic_sources=traffic_sources,
                                seo_audits=seo_audits,
                                competitors=competitors,
                                social_posts=social_posts,
                                leads=leads,
                                budget_items=budget_items,
                                strategies=strategies,
                                include_sections=chosen_sections,
                            )
                        st.session_state["generated_pdf_bytes"] = pdf_bytes
                        st.session_state["generated_pdf_name"] = f"GrowthLens_{safe_biz}_Report.pdf"
                        st.success(f"PDF ready ({len(pdf_bytes) / 1024:.1f} KB) — click download below!")

                    if st.session_state.get("generated_pdf_bytes"):
                        st.download_button(
                            label="Download Executive PDF",
                            data=st.session_state["generated_pdf_bytes"],
                            file_name=st.session_state.get("generated_pdf_name", f"GrowthLens_{safe_biz}_Report.pdf"),
                            mime="application/pdf",
                            width="stretch",
                        )

        with right:
            with st.container(border=True):
                st.markdown(
                    """<p class="gl-card-title">2. Complete CSV Data Bundle (ZIP)</p>
<p class="gl-card-subtitle">Export all populated GrowthLens datasets in a single portable archive.</p>""",
                    unsafe_allow_html=True,
                )
                zip_bytes = build_csv_bundle_zip(
                    business=active_business,
                    monthly_metrics=monthly_metrics,
                    traffic_sources=traffic_sources,
                    seo_audits=seo_audits,
                    competitors=competitors,
                    social_posts=social_posts,
                    leads=leads,
                    budget_items=budget_items,
                    strategies=strategies,
                )
                st.download_button(
                    label="Download All Data as ZIP (CSVs)",
                    data=zip_bytes,
                    file_name=f"GrowthLens_{safe_biz}_Data_Bundle.zip",
                    mime="application/zip",
                    width="stretch",
                )

                st.markdown("<hr style='margin:0.85rem 0;'>", unsafe_allow_html=True)
                st.markdown("**Individual CSV Exports**")

                def _mini_csv_btn(label: str, rows: list[dict], fname: str) -> None:
                    if rows:
                        st.download_button(
                            label=f"{label} ({len(rows)})",
                            data=pd.DataFrame(rows).to_csv(index=False).encode("utf-8"),
                            file_name=fname,
                            mime="text/csv",
                            width="stretch",
                            key=f"ind_csv_{fname}",
                        )
                    else:
                        st.caption(f"{label}: no records yet")

                _mini_csv_btn("Monthly Metrics", monthly_metrics, f"{safe_biz}_monthly_metrics.csv")
                _mini_csv_btn("Traffic Sources", traffic_sources, f"{safe_biz}_traffic_sources.csv")
                _mini_csv_btn("Competitors", [{k: v for k, v in c.items() if k not in ("keywords_json", "keywords")} for c in competitors], f"{safe_biz}_competitors.csv")
                _mini_csv_btn("Social Posts", social_posts, f"{safe_biz}_social_posts.csv")
                _mini_csv_btn("CRM Leads", leads, f"{safe_biz}_leads.csv")
                _mini_csv_btn("Budget Items", [enrich_budget_row(b) for b in budget_items], f"{safe_biz}_budget_items.csv")

    with tab_preview:
        soc = compute_social_summary(social_posts)
        ls = compute_lead_summary(leads)
        bs = compute_budget_summary(budget_items, target_budget=float(active_business.get("monthly_budget", 0) or 0))
        latest_strat = strategies[0] if strategies else generate_growth_strategy(
            active_business, monthly_metrics, seo_audits, competitors, social_posts, leads, budget_items
        )

        st.markdown("#### Snapshot Included in Your Executive Report")
        summary_df = pd.DataFrame(
            [
                {"Section": "Business Profile", "Key Metric": f"{active_business['name']} · {active_business['industry']} ({active_business['location']})"},
                {"Section": "Monthly Metrics", "Key Metric": f"{ms['months_count']} mo · {ms['total_visitors']:,} visitors · {ms['total_leads']:,} leads · {ms['avg_conversion_rate']:.2f}% conv." if ms["has_data"] else "No records yet"},
                {"Section": "SEO Intelligence", "Key Metric": f"{seo_audits[0]['seo_score']}/100 ({seo_audits[0]['url']})" if seo_audits else "No audits yet"},
                {"Section": "Competitors", "Key Metric": f"{len(competitors)} competitor(s) tracked" if competitors else "None added yet"},
                {"Section": "Social Media", "Key Metric": f"{soc['post_count']} post(s) · {soc['total_reach']:,} reach · {soc['avg_engagement_rate']:.2f}% ER" if soc["has_data"] else "No posts yet"},
                {"Section": "Lead CRM", "Key Metric": f"{ls['total_leads']} leads · {ls['converted_count']} converted ({ls['conversion_rate']:.1f}%) · {format_inr(ls['pipeline_value'])} active" if ls["has_data"] else "No leads yet"},
                {"Section": "Budget & ROI", "Key Metric": f"{format_inr(bs['total_spend'])} spent · {format_inr(bs['total_revenue'])} revenue · {bs['overall_roas']:.2f}x ROAS" if bs["has_data"] else "No budget items yet"},
                {"Section": "Growth Strategy", "Key Metric": f"Score: {latest_strat['growth_score']}/100 · {len(latest_strat.get('recommendations', []))} action(s)"},
            ]
        )
        st.dataframe(summary_df, hide_index=True, width="stretch")
