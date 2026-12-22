"""Phase 7: Module 5 — Lead Management CRM & Pipeline Analytics View."""

from __future__ import annotations

import html
from datetime import date, datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner, render_kpi_card
from database.db import (
    add_lead,
    bulk_add_leads,
    delete_lead,
    get_leads,
    update_lead,
    update_lead_status,
)
from utils.lead_utils import (
    LEAD_SOURCES,
    LEAD_STATUSES,
    STATUS_COLORS,
    STATUS_PILL_CLASS,
    compute_lead_summary,
    compute_source_breakdown,
    compute_stage_breakdown,
    generate_leads_csv_template,
    get_follow_up_alerts,
    leads_to_csv_bytes,
    parse_leads_csv,
    validate_lead_payload,
)
from utils.validators import format_inr


# ---------------------------------------------------------------------------
# Plotly Charts
# ---------------------------------------------------------------------------

def _build_stage_chart(stage_rows: list[dict]) -> go.Figure:
    """Bar chart showing lead distribution across CRM pipeline stages."""
    stages = [r["Status"] for r in stage_rows]
    counts = [int(r["Count"]) for r in stage_rows]
    colors = [STATUS_COLORS.get(s, "#64748B") for s in stages]

    fig = go.Figure(
        data=[
            go.Bar(
                x=stages,
                y=counts,
                marker=dict(color=colors, cornerradius=6),
                text=[str(c) for c in counts],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Leads: %{y}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=275,
        margin=dict(t=24, b=16, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Leads", rangemode="tozero"),
        xaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


def _build_source_chart(source_rows: list[dict]) -> go.Figure:
    """Horizontal bar chart showing leads by acquisition source."""
    df = pd.DataFrame(source_rows).sort_values("Total Leads", ascending=True)
    fig = go.Figure(
        data=[
            go.Bar(
                x=df["Total Leads"],
                y=df["Source"],
                orientation="h",
                marker=dict(color="#4F46E5", cornerradius=6),
                text=[f"{int(v)} ({r:.0f}% conv)" for v, r in zip(df["Total Leads"], df["Conversion Rate (%)"])],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Leads: %{x}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        height=max(240, 44 * len(df) + 70),
        margin=dict(t=18, b=16, l=12, r=85),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=True, gridcolor="#EEF2F7", title="Leads", rangemode="tozero"),
        yaxis=dict(showgrid=False),
        font=dict(family="Inter, sans-serif", color="#475569", size=12),
    )
    return fig


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

def _render_analytics_tab(business: dict, leads: list[dict]) -> None:
    if not leads:
        st.info(
            "No leads recorded yet for **"
            f"{business['name']}**. Open **Add Lead / CSV Import** to add your first "
            "customer inquiry and start tracking follow-ups & conversions!"
        )
        return

    summary = compute_lead_summary(leads)
    overdue, due_today = get_follow_up_alerts(leads)
    stage_rows = compute_stage_breakdown(leads)
    source_rows = compute_source_breakdown(leads)

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card(
            label="Total Leads",
            value=f"{summary['total_leads']:,}",
            note=f"{summary['active_count']} active · {summary['lost_count']} lost",
            icon="👥",
            accent_color="#4F46E5",
            icon_bg="#EEF2FF",
        )
    with k2:
        render_kpi_card(
            label="Converted Customers",
            value=f"{summary['converted_count']:,}",
            note=f"{summary['conversion_rate']:.1f}% conversion rate",
            icon="✅",
            accent_color="#10B981",
            icon_bg="#ECFDF5",
        )
    with k3:
        render_kpi_card(
            label="Active Pipeline Value",
            value=format_inr(summary["pipeline_value"]),
            note=f"Won: {format_inr(summary['converted_value'])}",
            icon="💰",
            accent_color="#0EA5E9",
            icon_bg="#F0F9FF",
        )
    with k4:
        render_kpi_card(
            label="Overdue Follow-ups",
            value=str(summary["overdue_count"]),
            note=f"{summary['due_today_count']} due today",
            icon="⏰",
            accent_color="#E11D48" if summary["overdue_count"] > 0 else "#10B981",
            icon_bg="#FFF1F2" if summary["overdue_count"] > 0 else "#ECFDF5",
        )

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # Follow-up reminders
    if overdue or due_today:
        alert_lines = []
        for item in overdue:
            alert_lines.append(
                f'<div class="gl-check-row">'
                f'<span><strong>{html.escape(item["name"])}</strong> ({html.escape(item["source"])}) '
                f'— {html.escape(item.get("phone") or item.get("email") or "No contact")}</span>'
                f'<span class="gl-pill gl-pill-amber">Overdue: {html.escape(item["follow_up_date"])}</span>'
                f"</div>"
            )
        for item in due_today:
            alert_lines.append(
                f'<div class="gl-check-row">'
                f'<span><strong>{html.escape(item["name"])}</strong> ({html.escape(item["source"])}) '
                f'— {html.escape(item.get("phone") or item.get("email") or "No contact")}</span>'
                f'<span class="gl-pill gl-pill-sky">Due Today</span>'
                f"</div>"
            )
        st.markdown(
            f"""<div class="gl-card" style="border-left:4px solid #F59E0B;margin-bottom:0.85rem;">
<p class="gl-card-title">Follow-up Action Reminders</p>
<p class="gl-card-subtitle">Prompt follow-ups lift conversion rates significantly.</p>
{''.join(alert_lines)}
</div>""",
            unsafe_allow_html=True,
        )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Pipeline Stage Breakdown</p>
<p class="gl-card-subtitle">Track how potential customers progress from New to Converted.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                _build_stage_chart(stage_rows),
                width="stretch",
                config={"displayModeBar": False},
            )
    with c2:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Leads by Acquisition Source</p>
<p class="gl-card-subtitle">Volume and conversion rate (%) across your marketing channels.</p>""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                _build_source_chart(source_rows),
                width="stretch",
                config={"displayModeBar": False},
            )

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)
    st.markdown("#### Source Performance Summary")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Source": r["Source"],
                    "Total Leads": r["Total Leads"],
                    "Converted": r["Converted"],
                    "Conv. Rate": f"{r['Conversion Rate (%)']:.1f}%",
                    "Total Value": format_inr(r["Value"]),
                }
                for r in source_rows
            ]
        ),
        hide_index=True,
        width="stretch",
    )

    st.download_button(
        "Download All Leads (CSV)",
        data=leads_to_csv_bytes(leads),
        file_name="growthlens_leads.csv",
        mime="text/csv",
    )


def _render_add_tab(business: dict) -> None:
    biz_id = int(business["id"])
    col_form, col_csv = st.columns([1.25, 1.0], gap="large")

    with col_form:
        st.markdown("#### Add a Customer Lead")
        with st.form("add_lead_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Customer Name *", placeholder="e.g., Priya Nair")
                phone = st.text_input("Phone Number", placeholder="e.g., +91 98765 43210")
                source = st.selectbox("Lead Source", LEAD_SOURCES)
                estimated_value = st.number_input("Estimated Value (₹)", min_value=0.0, value=0.0, step=500.0, format="%.0f")
            with c2:
                email = st.text_input("Email Address", placeholder="e.g., priya@example.com")
                status = st.selectbox("Lead Status", LEAD_STATUSES)
                has_followup = st.checkbox("Set a follow-up date", value=True)
                follow_up_date_obj = st.date_input("Follow-up Date", value=date.today())

            notes = st.text_area("Notes / Customer Requirement", placeholder="e.g., Interested in bridal silk sarees, requested WhatsApp catalog", height=75)
            submitted = st.form_submit_button("+ Save Lead", type="primary")

        if submitted:
            follow_up_str = follow_up_date_obj.strftime("%Y-%m-%d") if has_followup else ""
            payload = {
                "name": name,
                "phone": phone,
                "email": email,
                "source": source,
                "status": status,
                "estimated_value": estimated_value,
                "follow_up_date": follow_up_str,
                "notes": notes,
            }
            errors = validate_lead_payload(payload)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                add_lead(biz_id, payload)
                st.session_state["lead_flash"] = ("success", f"Added lead '{name.strip()}' ({status}) to SQLite.")
                st.rerun()

    with col_csv:
        with st.container(border=True):
            st.markdown(
                """<p class="gl-card-title">Bulk Import Leads (CSV)</p>
<p class="gl-card-subtitle">Required: <code>name</code>. Optional: <code>phone</code>, <code>email</code>, <code>source</code>, <code>status</code>, <code>estimated_value</code>, <code>follow_up_date</code>, <code>notes</code>.</p>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                "Download Leads CSV Template",
                data=generate_leads_csv_template(),
                file_name="growthlens_leads_template.csv",
                mime="text/csv",
                width="stretch",
            )
            st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
            uploaded = st.file_uploader("Upload leads CSV", type=["csv"], key="leads_csv_uploader")
            if uploaded is not None:
                valid_rows, errors = parse_leads_csv(uploaded.getvalue())
                for err in errors:
                    st.warning(err)
                if valid_rows:
                    st.caption(f"Preview: **{len(valid_rows)}** valid lead(s) ready to import.")
                    st.dataframe(pd.DataFrame(valid_rows), hide_index=True, width="stretch")
                    if st.button(f"Import {len(valid_rows)} Lead(s) to SQLite", type="primary", width="stretch"):
                        cnt = bulk_add_leads(biz_id, valid_rows)
                        st.session_state["lead_flash"] = ("success", f"Imported {cnt} lead(s) into SQLite!")
                        st.rerun()


def _render_manage_tab(business: dict, all_leads: list[dict]) -> None:
    if not all_leads:
        st.caption("No leads saved yet. Add your first lead in the **Add Lead / CSV Import** tab.")
        return

    editing_id = st.session_state.get("editing_lead_id")
    if editing_id is not None:
        target = next((l for l in all_leads if int(l["id"]) == int(editing_id)), None)
        if target:
            st.info(f"Editing lead: **{target['name']}**")
            if st.button("← Back to Leads List"):
                st.session_state["editing_lead_id"] = None
                st.rerun()
            with st.form(f"edit_lead_form_{editing_id}"):
                c1, c2 = st.columns(2)
                src_list = LEAD_SOURCES if target["source"] in LEAD_SOURCES else [target["source"]] + LEAD_SOURCES
                with c1:
                    name = st.text_input("Customer Name *", value=str(target.get("name", "")))
                    phone = st.text_input("Phone Number", value=str(target.get("phone", "")))
                    source = st.selectbox("Lead Source", src_list, index=src_list.index(target["source"]))
                    estimated_value = st.number_input("Estimated Value (₹)", min_value=0.0, value=float(target.get("estimated_value") or 0), step=500.0, format="%.0f")
                with c2:
                    email = st.text_input("Email Address", value=str(target.get("email", "")))
                    status = st.selectbox("Lead Status", LEAD_STATUSES, index=LEAD_STATUSES.index(target["status"]) if target["status"] in LEAD_STATUSES else 0)
                    fdate_str = str(target.get("follow_up_date", "") or "").strip()
                    has_f = st.checkbox("Set a follow-up date", value=bool(fdate_str))
                    default_dt = datetime.strptime(fdate_str, "%Y-%m-%d").date() if fdate_str else date.today()
                    fdate_obj = st.date_input("Follow-up Date", value=default_dt)
                notes = st.text_area("Notes", value=str(target.get("notes", "")), height=80)
                if st.form_submit_button("Save Changes", type="primary"):
                    payload = {
                        "name": name,
                        "phone": phone,
                        "email": email,
                        "source": source,
                        "status": status,
                        "estimated_value": estimated_value,
                        "follow_up_date": fdate_obj.strftime("%Y-%m-%d") if has_f else "",
                        "notes": notes,
                    }
                    errs = validate_lead_payload(payload)
                    if errs:
                        for err in errs:
                            st.error(err)
                    else:
                        update_lead(int(editing_id), payload)
                        st.session_state["editing_lead_id"] = None
                        st.session_state["lead_flash"] = ("success", f"Updated lead '{name.strip()}'.")
                        st.rerun()
            return
        st.session_state["editing_lead_id"] = None

    # Filter toolbar
    f1, f2, f3 = st.columns([1.2, 1.3, 1.6])
    with f1:
        status_filter = st.selectbox("Filter Status", ["All Statuses"] + LEAD_STATUSES, key="lead_status_filter")
    with f2:
        unique_sources = sorted({str(l.get("source", "Other")) for l in all_leads})
        source_filter = st.selectbox("Filter Source", ["All Sources"] + unique_sources, key="lead_source_filter")
    with f3:
        query = st.text_input("Search name, phone, or email", placeholder="Type to filter...", key="lead_search_input").strip().lower()

    filtered = [
        l for l in all_leads
        if (status_filter == "All Statuses" or l["status"] == status_filter)
        and (source_filter == "All Sources" or l["source"] == source_filter)
        and (
            not query
            or query in str(l.get("name", "")).lower()
            or query in str(l.get("phone", "")).lower()
            or query in str(l.get("email", "")).lower()
        )
    ]

    st.caption(f"Showing **{len(filtered)}** of {len(all_leads)} lead(s).")
    if not filtered:
        return

    today_str = date.today().strftime("%Y-%m-%d")
    for lead in filtered:
        lid = int(lead["id"])
        status = str(lead.get("status", "New"))
        pill_cls = STATUS_PILL_CLASS.get(status, "gl-pill-slate")
        fdate = str(lead.get("follow_up_date", "") or "").strip()

        f_pill = ""
        if fdate and status not in ("Converted", "Lost"):
            if fdate < today_str:
                f_pill = f'<span class="gl-pill gl-pill-amber">⏰ Overdue: {html.escape(fdate)}</span>'
            elif fdate == today_str:
                f_pill = f'<span class="gl-pill gl-pill-sky">📅 Due Today</span>'
            else:
                f_pill = f'<span class="gl-pill gl-pill-slate">📅 {html.escape(fdate)}</span>'

        val_html = (
            f'<span>💰 {html.escape(format_inr(lead["estimated_value"]))}</span>'
            if float(lead.get("estimated_value") or 0) > 0
            else ""
        )
        phone_html = f'<span>📞 {html.escape(lead["phone"])}</span>' if lead.get("phone") else ""
        email_html = f'<span>✉️ {html.escape(lead["email"])}</span>' if lead.get("email") else ""
        notes_html = (
            f'<p style="font-size:0.82rem;color:#64748B;margin:0.35rem 0 0 0;">{html.escape(lead["notes"])}</p>'
            if lead.get("notes")
            else ""
        )

        st.markdown(
            f"""<div class="gl-card" style="margin-bottom:0.45rem;border-left:4px solid {STATUS_COLORS.get(status, '#64748B')};">
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:0.65rem;">
<div>
<span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.05rem;font-weight:800;color:#0F172A;">{html.escape(lead["name"])}</span>
<div class="gl-biz-meta" style="margin-top:0.25rem;">
<span>🏷️ {html.escape(lead["source"])}</span>
{phone_html}
{email_html}
{val_html}
</div>
{notes_html}
</div>
<div class="gl-header-badges">
{f_pill}
<span class="gl-pill {pill_cls}">{html.escape(status)}</span>
</div>
</div>
</div>""",
            unsafe_allow_html=True,
        )

        a1, a2, a3, a4, _ = st.columns([1.45, 0.95, 0.85, 0.95, 2.5])
        with a1:
            new_st = st.selectbox(
                "Status",
                options=LEAD_STATUSES,
                index=LEAD_STATUSES.index(status) if status in LEAD_STATUSES else 0,
                label_visibility="collapsed",
                key=f"lead_st_sel_{lid}",
            )
        with a2:
            if st.button("Update Stage", key=f"lead_st_btn_{lid}"):
                update_lead_status(lid, new_st)
                st.session_state["lead_flash"] = ("success", f"{lead['name']} moved to '{new_st}'.")
                st.rerun()
        with a3:
            if st.button("Edit", key=f"lead_edit_{lid}"):
                st.session_state["editing_lead_id"] = lid
                st.rerun()
        with a4:
            if st.button("Delete", key=f"lead_del_{lid}"):
                delete_lead(lid)
                st.session_state["lead_flash"] = ("info", f"Deleted lead '{lead['name']}'.")
                st.rerun()

        st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)


def render_lead_management_page(active_business: dict | None) -> None:
    """Entry point for Module 5: Lead Management CRM."""
    render_page_header(
        title="Lead Management CRM",
        subtitle="Track potential customers across New, Contacted, Interested, Converted, and Lost stages.",
        badges=[("Phase 7 • Live", "emerald"), ("Pipeline + Follow-ups", "indigo")],
    )

    flash = st.session_state.pop("lead_flash", None)
    if flash:
        kind, msg = flash
        if kind == "success":
            st.success(msg)
        else:
            st.info(msg)

    if active_business is None:
        st.info(
            "Create a **Business Profile** first so your customer leads, follow-up dates, "
            "and conversion stats save permanently in SQLite."
        )
        if st.button("+ Create Business Profile", type="primary"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
        return

    render_active_business_banner(active_business)
    all_leads = get_leads(int(active_business["id"]))

    tab_pipeline, tab_add, tab_manage = st.tabs(
        [
            "Pipeline & Analytics",
            "Add Lead / CSV Import",
            f"Manage Leads ({len(all_leads)})",
        ]
    )

    with tab_pipeline:
        _render_analytics_tab(active_business, all_leads)
    with tab_add:
        _render_add_tab(active_business)
    with tab_manage:
        _render_manage_tab(active_business, all_leads)
