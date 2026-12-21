"""Phase 4: Module 2 — Website & On-Page SEO Intelligence View."""

from __future__ import annotations

import html
import io
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner, render_kpi_card
from database.db import delete_seo_audit, get_seo_audits, save_seo_audit
from utils.seo_analyzer import run_seo_audit


def _score_color(score: int) -> str:
    if score >= 80:
        return "#10B981"
    if score >= 50:
        return "#F59E0B"
    return "#E11D48"


def _score_label(score: int) -> str:
    if score >= 80:
        return "Strong"
    if score >= 50:
        return "Needs Work"
    return "Critical Issues"


def _build_score_gauge(score: int) -> go.Figure:
    """Create a crisp Plotly gauge displaying SEO Health Score (0–100)."""
    color = _score_color(score)
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "/100", "font": {"size": 28, "color": "#0F172A", "family": "Plus Jakarta Sans, sans-serif"}},
            title={"text": f"<b>{_score_label(score)}</b>", "font": {"size": 14, "color": color}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#CBD5E1"},
                "bar": {"color": color, "thickness": 0.72},
                "bgcolor": "#F1F5F9",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 50], "color": "#FFE4E6"},
                    {"range": [50, 80], "color": "#FEF3C7"},
                    {"range": [80, 100], "color": "#D1FAE5"},
                ],
            },
        )
    )
    fig.update_layout(
        height=230,
        margin=dict(t=32, b=8, l=22, r=22),
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _build_history_chart(audits: list[dict]) -> go.Figure:
    """Line chart tracking SEO score over saved audit timestamps (chronological)."""
    chron = list(reversed(audits))
    x_labels = [f"#{i + 1} ({a['created_at'][:10]})" for i, a in enumerate(chron)]
    y_scores = [int(a["seo_score"]) for a in chron]

    fig = go.Figure(
        data=[
            go.Scatter(
                x=x_labels,
                y=y_scores,
                mode="lines+markers",
                fill="tozeroy",
                fillcolor="rgba(16, 185, 129, 0.12)",
                line=dict(color="#10B981", width=3),
                marker=dict(size=8, color="#10B981", line=dict(color="#FFFFFF", width=2)),
                hovertemplate="<b>%{x}</b><br>Score: %{y}/100<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=250,
        margin=dict(t=14, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(range=[0, 105], showgrid=True, gridcolor="#EEF2F7", title="SEO Score"),
        xaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _audit_to_csv_bytes(audit: dict) -> bytes:
    """Serialize audit findings to downloadable CSV bytes."""
    rows = []
    for issue in audit.get("issues", []):
        rows.append(
            {
                "URL": audit.get("url", ""),
                "SEO Score": audit.get("seo_score", 0),
                "Severity": issue.get("severity", ""),
                "Category": issue.get("category", ""),
                "Problem": issue.get("problem", ""),
                "Suggestion": issue.get("suggestion", ""),
            }
        )
    buf = io.StringIO()
    pd.DataFrame(rows).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def _render_audit_report(audit: dict) -> None:
    """Render a full interactive SEO audit report."""
    score = int(audit.get("seo_score", 0) or 0)
    details = audit.get("details", {}) or {}
    issues = audit.get("issues", []) or []

    critical_count = sum(1 for i in issues if i.get("severity") == "Critical")
    warning_count = sum(1 for i in issues if i.get("severity") == "Warning")
    good_count = sum(1 for i in issues if i.get("severity") == "Good")

    st.markdown(
        f"""<div class="gl-biz-banner" style="border-left-color:{_score_color(score)};margin-top:0.8rem;">
<div>
<p class="gl-biz-name" style="font-size:1.05rem;">Audit Report — {html.escape(str(audit.get("url", "")))}</p>
<div class="gl-biz-meta">
<span>HTTP {int(audit.get("status_code", 200))}</span>
<span>📝 {int(audit.get("word_count", 0)):,} words</span>
<span>🔗 {int(audit.get("internal_links", 0))} internal · {int(audit.get("external_links", 0))} external</span>
</div>
</div>
<div class="gl-header-badges">
<span class="gl-pill gl-pill-amber">{critical_count} Critical</span>
<span class="gl-pill gl-pill-slate">{warning_count} Warning</span>
<span class="gl-pill gl-pill-emerald">{good_count} Passed</span>
</div>
</div>""",
        unsafe_allow_html=True,
    )

    g_col, k_col = st.columns([1.05, 1.95], gap="large")
    with g_col:
        with st.container(border=True):
            st.plotly_chart(
                _build_score_gauge(score),
                width="stretch",
                config={"displayModeBar": False},
            )
    with k_col:
        r1c1, r1c2 = st.columns(2, gap="medium")
        with r1c1:
            render_kpi_card(
                label="Page Load Time",
                value=f"{int(audit.get('load_time_ms', 0)):,} ms",
                note="HTTP response time",
                icon="⚡",
                accent_color="#4F46E5",
                icon_bg="#EEF2FF",
            )
        with r1c2:
            render_kpi_card(
                label="Heading Structure",
                value=f"H1: {int(audit.get('h1_count', 0))} · H2: {int(audit.get('h2_count', 0))}",
                note="Ideal: 1 H1 and 2+ H2 tags",
                icon="🏷️",
                accent_color="#0EA5E9",
                icon_bg="#F0F9FF",
            )
        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
        r2c1, r2c2 = st.columns(2, gap="medium")
        with r2c1:
            miss_alt = int(audit.get("images_missing_alt", 0))
            tot_img = int(audit.get("images_total", 0))
            render_kpi_card(
                label="Missing Image Alt",
                value=f"{miss_alt} / {tot_img}",
                note="Images lacking alt descriptions",
                icon="🖼️",
                accent_color="#D97706" if miss_alt > 0 else "#10B981",
                icon_bg="#FFFBEB" if miss_alt > 0 else "#ECFDF5",
            )
        with r2c2:
            broken_cnt = int(audit.get("broken_links_count", 0))
            checked_cnt = int(details.get("links_checked", 0) or 0)
            render_kpi_card(
                label="Broken Links",
                value=f"{broken_cnt}",
                note=f"Checked {checked_cnt} sampled link(s)" if checked_cnt else "Link check skipped",
                icon="🔗",
                accent_color="#E11D48" if broken_cnt > 0 else "#10B981",
                icon_bg="#FFF1F2" if broken_cnt > 0 else "#ECFDF5",
            )

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # Export button
    st.download_button(
        label="Download SEO Audit Report (CSV)",
        data=_audit_to_csv_bytes(audit),
        file_name="growthlens_seo_audit.csv",
        mime="text/csv",
    )

    st.markdown("#### Problems & Improvement Suggestions")
    for sev_group, badge_cls, heading in (
        ("Critical", "gl-pill-amber", "Critical Fixes (High Priority)"),
        ("Warning", "gl-pill-sky", "Recommended Improvements"),
        ("Good", "gl-pill-emerald", "Checks Passed"),
    ):
        group_items = [i for i in issues if i.get("severity") == sev_group]
        if not group_items:
            continue
        with st.expander(f"{heading} ({len(group_items)})", expanded=(sev_group != "Good")):
            rows_html = []
            for item in group_items:
                pill_style = (
                    "background:#FFF1F2;color:#E11D48;border:1px solid #FECDD3;"
                    if sev_group == "Critical"
                    else ""
                )
                rows_html.append(
                    f'<div class="gl-check-row" style="align-items:flex-start;flex-direction:column;gap:0.25rem;padding:0.65rem 0;">'
                    f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">'
                    f'<span class="gl-pill {badge_cls}" style="{pill_style}">{html.escape(sev_group)}</span>'
                    f'<strong style="color:#0F172A;font-size:0.88rem;">{html.escape(str(item.get("category", "")))}</strong>'
                    f'<span style="color:#334155;font-size:0.87rem;">— {html.escape(str(item.get("problem", "")))}</span>'
                    f'</div>'
                    f'<div style="font-size:0.83rem;color:#475569;padding-left:0.2rem;">'
                    f'💡 <strong>Suggestion:</strong> {html.escape(str(item.get("suggestion", "")))}'
                    f'</div>'
                    f'</div>'
                )
            st.markdown("".join(rows_html), unsafe_allow_html=True)

    # Technical & On-Page Detail Expanders
    with st.expander("On-Page Meta Tags & Technical Details", expanded=False):
        og = details.get("og_tags", {}) or {}
        st.markdown(f"**Meta Title ({details.get('title_length', len(audit.get('title', '')))} chars):** {audit.get('title') or '*(missing)*'}")
        st.markdown(f"**Meta Description ({details.get('description_length', len(audit.get('meta_description', '')))} chars):** {audit.get('meta_description') or '*(missing)*'}")
        st.markdown(f"**Canonical Tag:** `{details.get('canonical_url') or 'missing'}`")
        st.markdown(f"**Mobile Viewport Tag:** `{'Present' if audit.get('has_viewport') else 'Missing'}`")
        st.markdown(f"**HTTPS:** `{'Yes' if details.get('is_https') else 'No'}`")
        st.markdown(
            f"**Open Graph:** `og:title`: {'Yes' if og.get('og:title') else 'No'} · "
            f"`og:description`: {'Yes' if og.get('og:description') else 'No'} · "
            f"`og:image`: {'Yes' if og.get('og:image') else 'No'}"
        )

    with st.expander(f"Headings Outline (H1: {int(audit.get('h1_count', 0))}, H2: {int(audit.get('h2_count', 0))})", expanded=False):
        h1_list = details.get("h1_list", []) or []
        h2_list = details.get("h2_list", []) or []
        if h1_list:
            st.markdown("**H1 Headings:**")
            for h in h1_list:
                st.write(f"- {h}")
        else:
            st.caption("No H1 headings found.")
        if h2_list:
            st.markdown("**H2 Headings:**")
            for h in h2_list:
                st.write(f"- {h}")
        else:
            st.caption("No H2 headings found.")

    missing_samples = details.get("missing_alt_samples", []) or []
    if missing_samples:
        with st.expander(f"Sample Images Missing Alt Text ({len(missing_samples)})", expanded=False):
            for src in missing_samples:
                st.code(src, language=None)

    broken_list = details.get("broken_links", []) or []
    if broken_list:
        with st.expander(f"Broken Links Found ({len(broken_list)})", expanded=True):
            st.dataframe(pd.DataFrame(broken_list), hide_index=True, width="stretch")


def render_seo_intelligence_page(active_business: dict | None) -> None:
    """Entry point for Module 2: Website & SEO Intelligence."""
    render_page_header(
        title="Website & SEO Intelligence",
        subtitle="Audit meta tags, heading structure, image alt text, load speed, and broken links for any website.",
        badges=[("Phase 4 • Live", "emerald"), ("Requests + BeautifulSoup", "indigo")],
    )

    if active_business:
        render_active_business_banner(active_business)
        audits = get_seo_audits(int(active_business["id"]))
        default_url = str(active_business.get("website_url", "") or "").strip()
    else:
        audits = []
        default_url = ""
        st.info(
            "You can run a quick SEO audit below right now! Create a **Business Profile** "
            "to save your audit history permanently in SQLite."
        )

    tab_run, tab_history = st.tabs(
        ["Run SEO Audit", f"Audit History ({len(audits)})"]
    )

    with tab_run:
        with st.form("seo_audit_form", clear_on_submit=False):
            ucol, ccol = st.columns([2.6, 1.4])
            with ucol:
                target_url = st.text_input(
                    "Website URL to Audit *",
                    value=default_url,
                    placeholder="https://example.com",
                    help="Public http:// or https:// website URL.",
                )
            with ccol:
                st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
                check_links = st.checkbox(
                    "Check sample broken links (up to 12)",
                    value=True,
                )
            submitted = st.form_submit_button("Run SEO Audit", type="primary")

        if submitted:
            with st.spinner("Fetching page and analyzing on-page SEO signals..."):
                result = run_seo_audit(target_url, check_broken_links=check_links)
            if not result.get("ok"):
                st.error(result.get("error", "SEO audit failed."))
            else:
                st.session_state["last_seo_audit"] = result
                if active_business:
                    save_seo_audit(int(active_business["id"]), result)
                    st.success(
                        f"Audit complete! SEO Score: **{result['seo_score']}/100** "
                        "(saved to SQLite Audit History)."
                    )
                    audits = get_seo_audits(int(active_business["id"]))
                else:
                    st.success(f"Audit complete! SEO Score: **{result['seo_score']}/100**.")

        # Show latest audit result (from current session or most recent saved DB audit)
        active_report = st.session_state.get("last_seo_audit")
        if active_report is None and audits:
            active_report = audits[0]

        if active_report:
            _render_audit_report(active_report)
        else:
            st.caption("Enter any public website URL above and click **Run SEO Audit** to generate an instant report.")

    with tab_history:
        if not active_business:
            st.info("Create a Business Profile to track SEO audit history over time.")
            return
        if not audits:
            st.caption("No SEO audits saved yet for this business. Run your first audit in the **Run SEO Audit** tab.")
            return

        if len(audits) >= 2:
            with st.container(border=True):
                st.markdown(
                    """<p class="gl-card-title">SEO Score Trend</p>
<p class="gl-card-subtitle">Track how your SEO health score improves across saved audits.</p>""",
                    unsafe_allow_html=True,
                )
                st.plotly_chart(
                    _build_history_chart(audits),
                    width="stretch",
                    config={"displayModeBar": False},
                )

        hist_df = pd.DataFrame(
            [
                {
                    "Date (UTC)": a["created_at"],
                    "URL": a["url"],
                    "Score": f"{int(a['seo_score'])}/100",
                    "Load (ms)": int(a["load_time_ms"]),
                    "H1/H2": f"{int(a['h1_count'])}/{int(a['h2_count'])}",
                    "Missing Alt": f"{int(a['images_missing_alt'])}/{int(a['images_total'])}",
                    "Broken Links": int(a["broken_links_count"]),
                    "Critical Issues": sum(1 for i in a.get("issues", []) if i.get("severity") == "Critical"),
                }
                for a in audits
            ]
        )
        st.dataframe(hist_df, hide_index=True, width="stretch")

        c1, c2, c3 = st.columns([2.6, 1.1, 1.1])
        with c1:
            options = {
                int(a["id"]): f"#{a['id']} · {a['created_at']} · {a['url']} ({a['seo_score']}/100)"
                for a in audits
            }
            selected_id = st.selectbox(
                "Select saved audit",
                options=list(options.keys()),
                format_func=lambda aid: options[aid],
                label_visibility="collapsed",
                key="seo_history_select",
            )
        with c2:
            if st.button("View Report", key="seo_view_hist_btn", width="stretch"):
                chosen = next((a for a in audits if int(a["id"]) == selected_id), None)
                if chosen:
                    st.session_state["last_seo_audit"] = chosen
                    st.info(f"Loaded audit #{selected_id} — switch to **Run SEO Audit** tab to view the full report.")
        with c3:
            if st.button("Delete Audit", key="seo_del_hist_btn", width="stretch"):
                delete_seo_audit(selected_id)
                last = st.session_state.get("last_seo_audit")
                if last and last.get("id") == selected_id:
                    st.session_state.pop("last_seo_audit", None)
                st.rerun()
