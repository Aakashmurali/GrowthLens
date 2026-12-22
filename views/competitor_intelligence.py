"""Phase 5: Module 3 — Competitor Intelligence & Benchmarking View."""

from __future__ import annotations

import html
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner, render_kpi_card
from database.db import (
    add_competitor,
    delete_competitor,
    get_competitors,
    get_seo_audits,
    save_competitor_seo_snapshot,
    update_competitor_social_metrics,
)
from utils.competitor_intel import (
    SOCIAL_PLATFORMS,
    build_comparison_rows,
    build_competitor_insights,
    compute_engagement_rate,
    compute_keyword_gaps,
    extract_audit_keywords,
    generate_social_comparison_template_csv,
    parse_competitor_social_csv,
    rows_to_csv_bytes,
)
from utils.seo_analyzer import run_seo_audit
from utils.validators import is_valid_url


# ---------------------------------------------------------------------------
# Plotly Chart Builders
# ---------------------------------------------------------------------------

def _build_seo_benchmark_chart(rows: list[dict]) -> go.Figure | None:
    scored = [r for r in rows if r.get("SEO Score") is not None]
    if not scored:
        return None
    names = [r["Name"] for r in scored]
    scores = [int(r["SEO Score"]) for r in scored]
    colors = ["#4F46E5" if r["Type"] == "Your Business" else "#0EA5E9" for r in scored]

    fig = go.Figure(
        data=[
            go.Bar(
                x=names,
                y=scores,
                marker=dict(color=colors, cornerradius=6),
                text=[f"{s}/100" for s in scores],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>SEO Score: %{y}/100<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=290,
        margin=dict(t=24, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(range=[0, 112], showgrid=True, gridcolor="#EEF2F7", title="SEO Score"),
        xaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _build_word_count_chart(rows: list[dict]) -> go.Figure | None:
    subset = [r for r in rows if r.get("Word Count") is not None]
    if not subset:
        return None
    names = [r["Name"] for r in subset]
    words = [int(r["Word Count"]) for r in subset]
    colors = ["#4F46E5" if r["Type"] == "Your Business" else "#10B981" for r in subset]

    fig = go.Figure(
        data=[
            go.Bar(
                x=names,
                y=words,
                marker=dict(color=colors, cornerradius=6),
                text=[f"{w:,}" for w in words],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Words: %{y:,.0f}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=265,
        margin=dict(t=24, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Visible Words", rangemode="tozero"),
        xaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _build_social_benchmark_chart(competitors: list[dict]) -> go.Figure | None:
    social = [
        c for c in competitors
        if int(c.get("followers") or 0) > 0 or float(c.get("engagement_rate") or 0) > 0
    ]
    if not social:
        return None
    names = [c["name"] for c in social]
    followers = [int(c.get("followers") or 0) for c in social]
    eng_rates = [float(c.get("engagement_rate") or 0.0) for c in social]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=names,
            y=followers,
            name="Followers",
            marker=dict(color="#6366F1", cornerradius=6),
            yaxis="y1",
            hovertemplate="<b>%{x}</b><br>Followers: %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=names,
            y=eng_rates,
            name="Engagement Rate (%)",
            mode="lines+markers",
            line=dict(color="#10B981", width=3),
            marker=dict(size=9, color="#10B981", line=dict(color="#FFFFFF", width=2)),
            yaxis="y2",
            hovertemplate="<b>%{x}</b><br>Engagement: %{y:.2f}%<extra></extra>",
        )
    )
    fig.update_layout(
        height=275,
        margin=dict(t=24, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(title="Followers", showgrid=True, gridcolor="#EEF2F7"),
        yaxis2=dict(title="Eng. Rate (%)", overlaying="y", side="right", showgrid=False, rangemode="tozero"),
        xaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

def _render_overview_tab(
    business: dict,
    latest_biz_audit: dict | None,
    competitors: list[dict],
) -> None:
    if not competitors:
        st.info(
            "No competitors added yet for **"
            f"{business['name']}**. Open **Manage & Audit** to add your first competitor "
            "and benchmark SEO scores, content depth, keywords, and social metrics!"
        )
        return

    comparison_rows = build_comparison_rows(business, latest_biz_audit, competitors)
    biz_keywords = extract_audit_keywords(latest_biz_audit)
    kw_gaps = compute_keyword_gaps(biz_keywords, competitors)
    audited_comps = [c for c in competitors if c.get("seo_score") is not None]
    social_comps = [c for c in competitors if float(c.get("engagement_rate") or 0) > 0]

    avg_comp_seo = (
        round(sum(int(c["seo_score"]) for c in audited_comps) / len(audited_comps), 1)
        if audited_comps
        else None
    )
    top_eng_comp = (
        max(social_comps, key=lambda c: float(c.get("engagement_rate") or 0))
        if social_comps
        else None
    )

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card(
            label="Competitors Tracked",
            value=str(len(competitors)),
            note=f"{len(audited_comps)} SEO audited",
            icon="⚔️",
            accent_color="#4F46E5",
            icon_bg="#EEF2FF",
        )
    with k2:
        biz_score_txt = f"{int(latest_biz_audit['seo_score'])}/100" if latest_biz_audit else "—"
        comp_note = (
            f"Comp. avg: {avg_comp_seo}/100"
            if avg_comp_seo is not None
            else "Audit competitors to compare"
        )
        render_kpi_card(
            label="Your SEO Score",
            value=biz_score_txt,
            note=comp_note,
            icon="🔍",
            accent_color="#0EA5E9",
            icon_bg="#F0F9FF",
        )
    with k3:
        render_kpi_card(
            label="Keyword Gaps Found",
            value=str(len(kw_gaps["gap_keywords"])),
            note=f"{len(kw_gaps['shared_keywords'])} shared keyword(s)",
            icon="🗝️",
            accent_color="#D97706",
            icon_bg="#FFFBEB",
        )
    with k4:
        render_kpi_card(
            label="Top Engagement Rate",
            value=f"{float(top_eng_comp['engagement_rate']):.2f}%" if top_eng_comp else "—",
            note=top_eng_comp["name"] if top_eng_comp else "Add social metrics to compare",
            icon="📱",
            accent_color="#10B981",
            icon_bg="#ECFDF5",
        )

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    # Charts Row
    seo_fig = _build_seo_benchmark_chart(comparison_rows)
    words_fig = _build_word_count_chart(comparison_rows)
    if seo_fig or words_fig:
        c1, c2 = st.columns(2, gap="large")
        with c1:
            with st.container(border=True):
                st.markdown(
                    """<p class="gl-card-title">SEO Health Score Comparison</p>
<p class="gl-card-subtitle">Your site (indigo) vs audited competitors (blue).</p>""",
                    unsafe_allow_html=True,
                )
                if seo_fig:
                    st.plotly_chart(seo_fig, width="stretch", config={"displayModeBar": False})
                else:
                    st.caption("Run an SEO audit on your competitors to display this chart.")
        with c2:
            with st.container(border=True):
                st.markdown(
                    """<p class="gl-card-title">Content Depth (Visible Words)</p>
<p class="gl-card-subtitle">Compare landing-page copy depth against competitors.</p>""",
                    unsafe_allow_html=True,
                )
                if words_fig:
                    st.plotly_chart(words_fig, width="stretch", config={"displayModeBar": False})
                else:
                    st.caption("Run SEO audits to populate content depth metrics.")
        st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

    social_fig = _build_social_benchmark_chart(competitors)
    if social_fig:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Social Media Followers &amp; Engagement Rate</p>
<p class="gl-card-subtitle">Benchmarked from manually entered or CSV-uploaded competitor social metrics.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(social_fig, width="stretch", config={"displayModeBar": False})
        st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

    # Actionable Insights
    insights = build_competitor_insights(latest_biz_audit, competitors)
    if insights:
        items_html = "".join(
            f'<div class="gl-check-row" style="align-items:flex-start;flex-direction:column;gap:0.2rem;padding:0.55rem 0;">'
            f'<span class="gl-pill gl-pill-{html.escape(ins["tone"])}">{html.escape(ins["title"])}</span>'
            f'<span style="color:#334155;font-size:0.86rem;">{html.escape(ins["detail"])}</span>'
            f"</div>"
            for ins in insights
        )
        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">Key Competitive Takeaways</p>
<p class="gl-card-subtitle">Auto-generated insights from your latest SEO and social benchmarks.</p>
{items_html}
</div>""",
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # Full comparison table + CSV export
    st.markdown("#### Side-by-Side Comparison Matrix")
    display_df = pd.DataFrame(comparison_rows)
    st.dataframe(display_df, hide_index=True, width="stretch")

    st.download_button(
        label="Download Competitor Comparison Report (CSV)",
        data=rows_to_csv_bytes(comparison_rows),
        file_name="growthlens_competitor_comparison.csv",
        mime="text/csv",
    )


def _render_manage_tab(business: dict, competitors: list[dict]) -> None:
    biz_id = int(business["id"])

    with st.form("add_competitor_form", clear_on_submit=True):
        st.markdown("#### Add a Competitor")
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Competitor Name *", placeholder="e.g., Trendz Clothing")
            instagram_handle = st.text_input("Instagram Handle", placeholder="e.g., trendz.dindigul (without @)")
        with c2:
            website_url = st.text_input("Website URL", placeholder="https://competitor.in")
            notes = st.text_input("Notes (optional)", placeholder="e.g., Strong Reels engagement, local mall store")
        submitted = st.form_submit_button("+ Add Competitor", type="primary")

    if submitted:
        if len(name.strip()) < 2:
            st.error("Competitor name must be at least 2 characters.")
        elif website_url.strip() and not is_valid_url(website_url):
            st.error("Website URL looks invalid (example: https://competitor.in).")
        else:
            add_competitor(
                biz_id,
                {
                    "name": name,
                    "website_url": website_url,
                    "instagram_handle": instagram_handle,
                    "notes": notes,
                },
            )
            st.session_state["comp_flash"] = ("success", f"Added competitor '{name.strip()}'.")
            st.rerun()

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    header_col, batch_col = st.columns([2.8, 1.4])
    with header_col:
        st.markdown(f"#### Saved Competitors ({len(competitors)})")
    with batch_col:
        auditable = [c for c in competitors if c.get("website_url")]
        if auditable and st.button("Audit All Websites", width="stretch", key="audit_all_comps"):
            progress = st.progress(0, text="Auditing competitor websites...")
            ok_count = 0
            for idx, comp in enumerate(auditable):
                res = run_seo_audit(comp["website_url"], check_broken_links=False)
                if res.get("ok"):
                    kws = extract_audit_keywords(res)
                    save_competitor_seo_snapshot(int(comp["id"]), res, kws)
                    ok_count += 1
                else:
                    st.warning(f"{comp['name']}: {res.get('error', 'Audit failed')}")
                progress.progress((idx + 1) / len(auditable), text=f"Audited {idx + 1}/{len(auditable)}")
            st.session_state["comp_flash"] = (
                "success",
                f"Completed SEO audit for {ok_count}/{len(auditable)} competitor website(s).",
            )
            st.rerun()

    if not competitors:
        st.caption("No competitors saved yet. Add one using the form above.")
        return

    for comp in competitors:
        cid = int(comp["id"])
        audited = comp.get("seo_score") is not None
        score_badge = (
            f'<span class="gl-pill gl-pill-emerald">SEO: {int(comp["seo_score"])}/100</span>'
            if audited
            else '<span class="gl-pill gl-pill-slate">Not audited</span>'
        )
        social_badge = (
            f'<span class="gl-pill gl-pill-indigo">Eng: {float(comp["engagement_rate"]):.2f}%</span>'
            if float(comp.get("engagement_rate") or 0) > 0
            else ""
        )
        website_html = (
            f'<span>🌐 <a href="{html.escape(comp["website_url"])}" target="_blank" rel="noopener noreferrer">'
            f'{html.escape(comp["website_url"])}</a></span>'
            if comp.get("website_url")
            else "<span>🌐 No URL</span>"
        )
        ig_html = (
            f'<span>📸 @{html.escape(comp["instagram_handle"])}</span>'
            if comp.get("instagram_handle")
            else ""
        )
        notes_html = (
            f'<p style="font-size:0.82rem;color:#64748B;margin:0.4rem 0 0 0;">{html.escape(comp["notes"])}</p>'
            if comp.get("notes")
            else ""
        )

        st.markdown(
            f"""<div class="gl-card" style="margin-bottom:0.55rem;border-left:4px solid #0EA5E9;">
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:0.75rem;">
<div>
<span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.08rem;font-weight:800;color:#0F172A;">{html.escape(comp["name"])}</span>
<div class="gl-biz-meta" style="margin-top:0.25rem;">
{website_html}
{ig_html}
{f'<span>📝 {int(comp["word_count"]):,} words</span>' if audited else ''}
{f'<span>⚡ {int(comp["load_time_ms"]):,} ms</span>' if audited and comp.get("load_time_ms") else ''}
</div>
{notes_html}
</div>
<div class="gl-header-badges">{score_badge}{social_badge}</div>
</div>
</div>""",
            unsafe_allow_html=True,
        )

        a1, a2, _ = st.columns([1.45, 1.0, 4.0])
        with a1:
            if comp.get("website_url"):
                if st.button("Run SEO Audit", key=f"audit_comp_{cid}", type="primary"):
                    with st.spinner(f"Auditing {comp['name']}..."):
                        res = run_seo_audit(comp["website_url"], check_broken_links=False)
                    if res.get("ok"):
                        kws = extract_audit_keywords(res)
                        save_competitor_seo_snapshot(cid, res, kws)
                        st.session_state["comp_flash"] = (
                            "success",
                            f"Audited {comp['name']}: SEO Score {res['seo_score']}/100 ({len(kws)} keywords extracted).",
                        )
                        st.rerun()
                    else:
                        st.error(res.get("error", "Audit failed."))
        with a2:
            if st.button("Delete", key=f"del_comp_{cid}"):
                delete_competitor(cid)
                st.session_state["comp_flash"] = ("info", f"Deleted competitor '{comp['name']}'.")
                st.rerun()

        with st.expander(f"Edit social media metrics for {comp['name']}", expanded=False):
            with st.form(f"social_comp_form_{cid}"):
                s1, s2, s3 = st.columns(3)
                plat = comp.get("social_platform", "Instagram")
                plat_idx = SOCIAL_PLATFORMS.index(plat) if plat in SOCIAL_PLATFORMS else 0
                with s1:
                    social_platform = st.selectbox("Platform", SOCIAL_PLATFORMS, index=plat_idx)
                    followers = st.number_input("Followers", min_value=0, value=int(comp.get("followers") or 0), step=100)
                with s2:
                    avg_reach = st.number_input("Avg. Post Reach", min_value=0, value=int(comp.get("avg_reach") or 0), step=100)
                    avg_eng = st.number_input("Avg. Engagements (Likes+Comments+Shares)", min_value=0, value=int(comp.get("avg_engagements") or 0), step=10)
                with s3:
                    posts_pw = st.number_input(
                        "Posts per Week",
                        min_value=0.0,
                        value=float(comp.get("posting_frequency_weekly") or 0.0),
                        step=0.5,
                    )
                    preview_er = compute_engagement_rate(avg_eng, avg_reach)
                    st.caption(f"Calculated Engagement Rate: **{preview_er:.2f}%**")
                if st.form_submit_button("Save Social Metrics"):
                    update_competitor_social_metrics(
                        cid,
                        {
                            "social_platform": social_platform,
                            "followers": followers,
                            "avg_reach": avg_reach,
                            "avg_engagements": avg_eng,
                            "posting_frequency_weekly": posts_pw,
                        },
                    )
                    st.session_state["comp_flash"] = (
                        "success",
                        f"Updated social metrics for {comp['name']} ({preview_er:.2f}% engagement).",
                    )
                    st.rerun()

        st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)


def _render_keywords_csv_tab(
    business: dict,
    latest_biz_audit: dict | None,
    competitors: list[dict],
) -> None:
    biz_id = int(business["id"])
    biz_keywords = extract_audit_keywords(latest_biz_audit)
    analysis = compute_keyword_gaps(biz_keywords, competitors)

    st.markdown("#### Keyword Opportunity & Gap Analysis")
    st.caption(
        "Compares keywords extracted from your latest SEO audit against audited competitors' titles, "
        "meta descriptions, and H1/H2 headings."
    )

    if not latest_biz_audit:
        st.info("Tip: Run an SEO audit on your own business website in **SEO Intelligence** for exact gap detection.")

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(f"**High-Opportunity Keyword Gaps ({len(analysis['gap_keywords'])})**")
        if analysis["gap_keywords"]:
            gap_df = pd.DataFrame(analysis["gap_keywords"]).rename(
                columns={
                    "keyword": "Keyword",
                    "competitor_count": "Competitors Using",
                    "competitors": "Seen On",
                }
            )
            st.dataframe(gap_df, hide_index=True, width="stretch")
            st.download_button(
                "Download Keyword Gaps (CSV)",
                data=rows_to_csv_bytes(analysis["gap_keywords"]),
                file_name="growthlens_keyword_gaps.csv",
                mime="text/csv",
            )
        else:
            st.caption("No keyword gaps yet. Run SEO audits on at least one competitor website first.")

    with right:
        st.markdown(f"**Shared Keywords ({len(analysis['shared_keywords'])})**")
        if analysis["shared_keywords"]:
            shared_df = pd.DataFrame(analysis["shared_keywords"]).rename(
                columns={
                    "keyword": "Keyword",
                    "competitor_count": "Competitors Using",
                    "competitors": "Seen On",
                }
            )
            st.dataframe(shared_df, hide_index=True, width="stretch")
        else:
            st.caption("No shared keywords detected yet.")

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("#### Import Competitor Social Comparison CSV")
    st.caption(
        "Upload social metrics for multiple competitors at once. Matching names update existing records; "
        "new names are created automatically."
    )

    st.download_button(
        "Download Social Comparison CSV Template",
        data=generate_social_comparison_template_csv(),
        file_name="growthlens_competitor_social_template.csv",
        mime="text/csv",
    )

    uploaded = st.file_uploader(
        "Upload competitor social CSV",
        type=["csv"],
        key="comp_social_csv_uploader",
    )
    if uploaded is not None:
        valid_rows, errors = parse_competitor_social_csv(uploaded.getvalue())
        for err in errors:
            st.warning(err)
        if valid_rows:
            st.dataframe(pd.DataFrame(valid_rows), hide_index=True, width="stretch")
            if st.button(f"Import {len(valid_rows)} Competitor Social Row(s)", type="primary"):
                existing_by_name = {c["name"].strip().lower(): c for c in competitors}
                updated, created = 0, 0
                for row in valid_rows:
                    key = row["name"].strip().lower()
                    if key in existing_by_name:
                        update_competitor_social_metrics(int(existing_by_name[key]["id"]), row)
                        updated += 1
                    else:
                        add_competitor(biz_id, row)
                        created += 1
                st.session_state["comp_flash"] = (
                    "success",
                    f"Social CSV imported: {created} added, {updated} updated.",
                )
                st.rerun()


def render_competitor_intelligence_page(active_business: dict | None) -> None:
    """Entry point for Module 3: Competitor Intelligence."""
    render_page_header(
        title="Competitor Intelligence",
        subtitle="Benchmark your SEO score, content structure, keyword gaps, and social engagement against rivals.",
        badges=[("Phase 5 • Live", "emerald"), ("SEO + Social Benchmark", "indigo")],
    )

    flash = st.session_state.pop("comp_flash", None)
    if flash:
        kind, msg = flash
        if kind == "success":
            st.success(msg)
        else:
            st.info(msg)

    if active_business is None:
        st.info(
            "Create a **Business Profile** first so your competitors, SEO benchmarks, "
            "and keyword gaps save permanently to SQLite."
        )
        if st.button("+ Create Business Profile", type="primary"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
        return

    render_active_business_banner(active_business)

    biz_id = int(active_business["id"])
    competitors = get_competitors(biz_id)
    biz_audits = get_seo_audits(biz_id)
    latest_biz_audit = biz_audits[0] if biz_audits else None

    tab_overview, tab_manage, tab_keywords = st.tabs(
        [
            "Benchmark Overview",
            f"Manage & Audit ({len(competitors)})",
            "Keyword Gaps & Social CSV",
        ]
    )

    with tab_overview:
        _render_overview_tab(active_business, latest_biz_audit, competitors)
    with tab_manage:
        _render_manage_tab(active_business, competitors)
    with tab_keywords:
        _render_keywords_csv_tab(active_business, latest_biz_audit, competitors)
