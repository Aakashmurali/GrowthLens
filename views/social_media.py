"""Phase 6: Module 4 — Social Media Insights & Content Analytics View."""

from __future__ import annotations

import html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner, render_kpi_card
from database.db import (
    add_social_post,
    bulk_add_social_posts,
    delete_social_post,
    get_social_posts,
)
from utils.social_analytics import (
    CONTENT_TYPES,
    SOCIAL_PLATFORMS,
    compute_content_type_breakdown,
    compute_platform_breakdown,
    compute_social_engagement_rate,
    compute_social_engagements,
    compute_social_summary,
    generate_social_csv_template,
    parse_social_csv,
    social_posts_to_csv_bytes,
    validate_social_post,
)


# ---------------------------------------------------------------------------
# Plotly Charts
# ---------------------------------------------------------------------------

def _build_engagement_trend_chart(posts: list[dict]) -> go.Figure:
    """Dual-axis chart tracking post reach (bars) and engagement rate % (line) over time."""
    chron = sorted(posts, key=lambda p: (str(p.get("post_date", "")), int(p.get("id", 0) or 0)))
    labels = [f"{p['post_date']} · {p['platform'][:2].upper()}" for p in chron]
    reaches = [int(p.get("reach", 0) or 0) for p in chron]
    rates = [float(p.get("engagement_rate", 0.0) or 0.0) for p in chron]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=labels,
            y=reaches,
            name="Reach",
            marker=dict(color="#6366F1", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Reach: %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=labels,
            y=rates,
            name="Engagement Rate (%)",
            mode="lines+markers",
            line=dict(color="#10B981", width=3),
            marker=dict(size=8, color="#10B981", line=dict(color="#FFFFFF", width=2)),
            hovertemplate="<b>%{x}</b><br>Eng. Rate: %{y:.2f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_layout(
        height=295,
        margin=dict(t=18, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        hovermode="x unified",
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    fig.update_yaxes(title_text="Reach", showgrid=True, gridcolor="#EEF2F7", secondary_y=False)
    fig.update_yaxes(title_text="Eng. Rate (%)", showgrid=False, secondary_y=True, rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    return fig


def _build_platform_chart(plat_rows: list[dict]) -> go.Figure:
    """Grouped bar chart comparing Reach & Engagements across platforms."""
    df = pd.DataFrame(plat_rows)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["Platform"],
            y=df["Total Reach"],
            name="Total Reach",
            marker=dict(color="#4F46E5", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Reach: %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df["Platform"],
            y=df["Total Engagements"],
            name="Total Engagements",
            marker=dict(color="#0EA5E9", cornerradius=6),
            hovertemplate="<b>%{x}</b><br>Engagements: %{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="group",
        height=270,
        margin=dict(t=18, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Count"),
        xaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _build_content_type_chart(type_rows: list[dict]) -> go.Figure:
    """Horizontal bar chart comparing avg engagement rate by content format."""
    df = pd.DataFrame(type_rows).sort_values("Avg. Engagement Rate (%)", ascending=True)
    fig = go.Figure(
        data=[
            go.Bar(
                x=df["Avg. Engagement Rate (%)"],
                y=df["Content Type"],
                orientation="h",
                marker=dict(color="#10B981", cornerradius=6),
                text=[f"{v:.2f}%" for v in df["Avg. Engagement Rate (%)"]],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Avg. Eng. Rate: %{x:.2f}%<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=max(240, 44 * len(df) + 70),
        margin=dict(t=16, b=16, l=12, r=42),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Avg. Engagement Rate (%)", rangemode="tozero"),
        yaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

def _render_analytics_tab(business: dict, all_posts: list[dict]) -> None:
    if not all_posts:
        st.info(
            "No social media posts logged yet for **"
            f"{business['name']}**. Open **Log Posts & CSV Import** to add your first "
            "Instagram, Facebook, LinkedIn, or YouTube post metrics!"
        )
        return

    filter_col, export_col = st.columns([1.8, 1.2])
    with filter_col:
        selected_platform = st.selectbox(
            "Filter by platform",
            options=["All Platforms"] + SOCIAL_PLATFORMS,
            key="social_platform_filter",
        )
    posts = (
        all_posts
        if selected_platform == "All Platforms"
        else [p for p in all_posts if p["platform"] == selected_platform]
    )

    if not posts:
        st.caption(f"No posts logged for **{selected_platform}** yet.")
        return

    with export_col:
        st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
        st.download_button(
            "Download Social Report (CSV)",
            data=social_posts_to_csv_bytes(posts),
            file_name="growthlens_social_media_report.csv",
            mime="text/csv",
            width="stretch",
        )

    summary = compute_social_summary(posts)
    plat_rows = compute_platform_breakdown(posts)
    type_rows = compute_content_type_breakdown(posts)

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card(
            label="Total Reach",
            value=f"{summary['total_reach']:,}",
            note=f"{summary['post_count']} post(s) · {summary['total_impressions']:,} impr.",
            icon="📣",
            accent_color="#4F46E5",
            icon_bg="#EEF2FF",
        )
    with k2:
        render_kpi_card(
            label="Total Engagements",
            value=f"{summary['total_engagements']:,}",
            note="Likes + Comments + Shares",
            icon="❤️",
            accent_color="#0EA5E9",
            icon_bg="#F0F9FF",
        )
    with k3:
        render_kpi_card(
            label="Avg. Engagement Rate",
            value=f"{summary['avg_engagement_rate']:.2f}%",
            note="(Engagements ÷ Reach) × 100",
            icon="📈",
            accent_color="#10B981",
            icon_bg="#ECFDF5",
        )
    with k4:
        render_kpi_card(
            label="Latest Followers",
            value=f"{summary['latest_followers']:,}" if summary["latest_followers"] > 0 else "—",
            note=f"{selected_platform}",
            icon="👥",
            accent_color="#D97706",
            icon_bg="#FFFBEB",
        )

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # Trend Chart
    with st.container(border=True):
        st.markdown(
            """<p class="gl-card-title">Reach &amp; Engagement Rate Trend</p>
<p class="gl-card-subtitle">Track how post reach and engagement percentage evolve across dates.</p>""",
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            _build_engagement_trend_chart(posts),
            width="stretch",
            config={"displayModeBar": False},
        )

    st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns(2, gap="large")
    with c_left:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Platform Breakdown</p>
<p class="gl-card-subtitle">Compare total reach and engagements across social channels.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                _build_platform_chart(plat_rows),
                width="stretch",
                config={"displayModeBar": False},
            )
    with c_right:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Best Performing Content Types</p>
<p class="gl-card-subtitle">Average engagement rate (%) grouped by post format.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                _build_content_type_chart(type_rows),
                width="stretch",
                config={"displayModeBar": False},
            )

    st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

    # Quick automated insights
    best_p = summary.get("best_platform")
    best_t = summary.get("best_content_type")
    if best_p or best_t:
        items_html = []
        if best_p:
            items_html.append(
                f'<div class="gl-check-row">'
                f'<span><strong>Top Platform:</strong> {html.escape(best_p["Platform"])} '
                f'({best_p["Total Reach"]:,} reach, {best_p["Total Engagements"]:,} engagements)</span>'
                f'<span class="gl-pill gl-pill-emerald">{best_p["Engagement Rate (%)"]:.2f}% ER</span>'
                f"</div>"
            )
        if best_t:
            items_html.append(
                f'<div class="gl-check-row">'
                f'<span><strong>Top Content Format:</strong> {html.escape(best_t["Content Type"])} '
                f'(avg reach {best_t["Avg. Reach"]:,} across {best_t["Posts"]} post(s))</span>'
                f'<span class="gl-pill gl-pill-indigo">{best_t["Avg. Engagement Rate (%)"]:.2f}% ER</span>'
                f"</div>"
            )
        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">Actionable Social Insights</p>
<p class="gl-card-subtitle">Double down on your highest-engaging platforms and formats.</p>
{''.join(items_html)}
</div>""",
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # Platform table & Top posts
    st.markdown("#### Top Performing Posts")
    top_df = pd.DataFrame(
        [
            {
                "Date": p["post_date"],
                "Platform": p["platform"],
                "Format": p["content_type"],
                "Title": p.get("post_title") or "—",
                "Reach": int(p["reach"]),
                "Likes": int(p["likes"]),
                "Comments": int(p["comments"]),
                "Shares": int(p["shares"]),
                "Eng. Rate": f"{float(p['engagement_rate']):.2f}%",
            }
            for p in summary["top_posts"]
        ]
    )
    st.dataframe(top_df, hide_index=True, width="stretch")


def _render_entry_tab(business: dict) -> None:
    biz_id = int(business["id"])
    col_form, col_csv = st.columns([1.25, 1.0], gap="large")

    with col_form:
        st.markdown("#### Log a Social Media Post")
        st.caption("Engagement Rate is calculated automatically: `(Likes + Comments + Shares) ÷ Reach × 100`.")
        with st.form("add_social_post_form", clear_on_submit=True):
            r1c1, r1c2 = st.columns(2)
            with r1c1:
                platform = st.selectbox("Platform *", SOCIAL_PLATFORMS)
                post_date = st.date_input("Post Date *", value=date.today()).strftime("%Y-%m-%d")
                content_type = st.selectbox("Content Format", CONTENT_TYPES)
            with r1c2:
                post_title = st.text_input("Post Title / Caption Snippet", placeholder="e.g., Festive Silk Saree Reel")
                followers = st.number_input("Account Followers (snapshot)", min_value=0, value=0, step=100)
                reach = st.number_input("Reach *", min_value=0, value=0, step=100)

            r2c1, r2c2, r2c3, r2c4 = st.columns(4)
            with r2c1:
                impressions = st.number_input("Impressions", min_value=0, value=0, step=100)
            with r2c2:
                likes = st.number_input("Likes", min_value=0, value=0, step=10)
            with r2c3:
                comments = st.number_input("Comments", min_value=0, value=0, step=5)
            with r2c4:
                shares = st.number_input("Shares", min_value=0, value=0, step=5)

            notes = st.text_input("Notes (optional)", placeholder="e.g., Posted at 7 PM with trending audio")
            submitted = st.form_submit_button("Save Post Metrics", type="primary")

        if submitted:
            payload = {
                "platform": platform,
                "post_date": post_date,
                "post_title": post_title,
                "content_type": content_type,
                "followers": followers,
                "reach": reach,
                "impressions": impressions,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "notes": notes,
            }
            errors = validate_social_post(payload)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                add_social_post(biz_id, payload)
                eng = compute_social_engagements(likes, comments, shares)
                er = compute_social_engagement_rate(eng, reach)
                st.session_state["social_flash"] = (
                    "success",
                    f"Saved {platform} {content_type} ({er:.2f}% engagement rate) to SQLite!",
                )
                st.rerun()

    with col_csv:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Bulk Import via CSV</p>
<p class="gl-card-subtitle">Required columns: <code>platform</code>, <code>post_date</code>, <code>reach</code>, <code>likes</code>, <code>comments</code>, <code>shares</code>.</p>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                "Download Sample CSV Template",
                data=generate_social_csv_template(),
                file_name="growthlens_social_posts_template.csv",
                mime="text/csv",
                width="stretch",
            )
            st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
            uploaded = st.file_uploader(
                "Upload social posts CSV",
                type=["csv"],
                key="social_posts_csv_uploader",
            )
            if uploaded is not None:
                valid_rows, errors = parse_social_csv(uploaded.getvalue())
                for err in errors:
                    st.warning(err)
                if valid_rows:
                    st.caption(f"Preview: **{len(valid_rows)}** valid post(s) ready to import.")
                    st.dataframe(
                        pd.DataFrame(valid_rows)[
                            ["platform", "post_date", "content_type", "reach", "likes", "comments", "shares", "engagement_rate"]
                        ],
                        hide_index=True,
                        width="stretch",
                    )
                    if st.button(f"Import {len(valid_rows)} Post(s) to SQLite", type="primary", width="stretch"):
                        cnt = bulk_add_social_posts(biz_id, valid_rows)
                        st.session_state["social_flash"] = (
                            "success",
                            f"Imported {cnt} social media post(s) into SQLite!",
                        )
                        st.rerun()


def _render_history_tab(all_posts: list[dict]) -> None:
    st.markdown(f"#### Saved Post History ({len(all_posts)})")
    if not all_posts:
        st.caption("No social posts saved yet.")
        return

    df = pd.DataFrame(
        [
            {
                "Date": p["post_date"],
                "Platform": p["platform"],
                "Format": p["content_type"],
                "Title": p.get("post_title") or "—",
                "Followers": int(p["followers"]),
                "Reach": int(p["reach"]),
                "Impressions": int(p["impressions"]),
                "Likes": int(p["likes"]),
                "Comments": int(p["comments"]),
                "Shares": int(p["shares"]),
                "Eng. Rate": f"{float(p['engagement_rate']):.2f}%",
                "Notes": p.get("notes") or "",
            }
            for p in all_posts
        ]
    )
    st.dataframe(df, hide_index=True, width="stretch")

    d1, d2, _ = st.columns([2.8, 1.2, 3.0])
    with d1:
        options = {
            int(p["id"]): f"#{p['id']} · {p['post_date']} · {p['platform']} — {p.get('post_title') or p['content_type']} ({p['engagement_rate']:.2f}%)"
            for p in all_posts
        }
        del_id = st.selectbox(
            "Select post to delete",
            options=list(options.keys()),
            format_func=lambda pid: options[pid],
            label_visibility="collapsed",
            key="del_social_select",
        )
    with d2:
        if st.button("Delete Post", key="del_social_btn", width="stretch"):
            delete_social_post(del_id)
            st.session_state["social_flash"] = ("info", "Deleted selected social media post.")
            st.rerun()


def render_social_media_page(active_business: dict | None) -> None:
    """Entry point for Module 4: Social Media Insights."""
    render_page_header(
        title="Social Media Insights",
        subtitle="Track followers, reach, impressions, and engagement rate across Instagram, Facebook, LinkedIn, and YouTube.",
        badges=[("Phase 6 • Live", "emerald"), ("Manual + CSV Import", "indigo")],
    )

    flash = st.session_state.pop("social_flash", None)
    if flash:
        kind, msg = flash
        if kind == "success":
            st.success(msg)
        else:
            st.info(msg)

    if active_business is None:
        st.info(
            "Create a **Business Profile** first so your social media posts and analytics "
            "persist permanently in SQLite."
        )
        if st.button("+ Create Business Profile", type="primary"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
        return

    render_active_business_banner(active_business)
    all_posts = get_social_posts(int(active_business["id"]))

    tab_analytics, tab_entry, tab_history = st.tabs(
        [
            "Analytics Dashboard",
            "Log Posts & CSV Import",
            f"Post History ({len(all_posts)})",
        ]
    )

    with tab_analytics:
        _render_analytics_tab(active_business, all_posts)
    with tab_entry:
        _render_entry_tab(active_business)
    with tab_history:
        _render_history_tab(all_posts)
