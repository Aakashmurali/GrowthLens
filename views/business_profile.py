"""Phase 2: Business Profile Management view (Full SQLite CRUD)."""

from __future__ import annotations

import html
import streamlit as st

from components.header import render_page_header
from database.db import (
    create_business,
    delete_business,
    get_all_businesses,
    set_active_business,
    update_business,
)
from utils.validators import (
    GOAL_OPTIONS,
    INDUSTRY_OPTIONS,
    compute_profile_completeness,
    format_inr,
    validate_business_payload,
)


def _render_business_form(
    form_key: str,
    existing: dict | None = None,
    submit_label: str = "Save Business Profile",
    show_activate_toggle: bool = False,
) -> tuple[bool, dict, bool]:
    """Render a reusable create/edit business form and return (submitted, payload, activate)."""
    data = existing or {}

    existing_industry = str(data.get("industry", "")).strip()
    if existing_industry and existing_industry not in INDUSTRY_OPTIONS:
        industry_choices = [existing_industry] + INDUSTRY_OPTIONS
    else:
        industry_choices = INDUSTRY_OPTIONS
    industry_idx = (
        industry_choices.index(existing_industry)
        if existing_industry in industry_choices
        else 0
    )

    existing_goal = str(data.get("primary_goal", "")).strip()
    goal_choices = [""] + GOAL_OPTIONS
    if existing_goal and existing_goal not in goal_choices:
        goal_choices.insert(1, existing_goal)
    goal_idx = goal_choices.index(existing_goal) if existing_goal in goal_choices else 0

    with st.form(form_key, clear_on_submit=False):
        st.markdown("#### 1. Core Business Details")
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input(
                "Business Name *",
                value=str(data.get("name", "")),
                placeholder="e.g., Fashion Hub",
            )
            location = st.text_input(
                "Location (City / Region) *",
                value=str(data.get("location", "")),
                placeholder="e.g., Dindigul, Tamil Nadu",
            )
            website_url = st.text_input(
                "Website URL",
                value=str(data.get("website_url", "")),
                placeholder="e.g., https://fashionhub.in",
            )
        with col2:
            industry = st.selectbox(
                "Industry *",
                options=industry_choices,
                index=industry_idx,
            )
            custom_industry = st.text_input(
                "Custom Industry (only if 'Other' selected)",
                value="",
                placeholder="e.g., Handmade Crafts",
            )
            target_audience = st.text_input(
                "Target Audience",
                value=str(data.get("target_audience", "")),
                placeholder="e.g., 18–35 age shoppers in South India",
            )

        st.markdown("#### 2. Marketing Budget & Goals")
        bcol1, bcol2 = st.columns(2)
        with bcol1:
            monthly_budget = st.number_input(
                "Monthly Marketing Budget (₹ INR)",
                min_value=0.0,
                max_value=100000000.0,
                value=float(data.get("monthly_budget", 0.0) or 0.0),
                step=1000.0,
                format="%.0f",
                help="Used to plan channel allocation and calculate ROI in upcoming modules.",
            )
        with bcol2:
            primary_goal = st.selectbox(
                "Primary Marketing Goal",
                options=goal_choices,
                index=goal_idx,
                format_func=lambda x: "— Select a goal (optional) —" if x == "" else x,
            )

        description = st.text_area(
            "Business Description & Notes",
            value=str(data.get("description", "")),
            placeholder="Briefly describe products/services, unique strengths, or current marketing challenges...",
            height=90,
        )

        st.markdown("#### 3. Social Media & Contact Details (Optional)")
        scol1, scol2 = st.columns(2)
        with scol1:
            instagram_handle = st.text_input(
                "Instagram Handle",
                value=str(data.get("instagram_handle", "")),
                placeholder="e.g., fashionhub.dindigul (without @)",
            )
            linkedin_url = st.text_input(
                "LinkedIn Page",
                value=str(data.get("linkedin_url", "")),
                placeholder="e.g., https://linkedin.com/company/fashionhub",
            )
            contact_email = st.text_input(
                "Business Contact Email",
                value=str(data.get("contact_email", "")),
                placeholder="e.g., hello@fashionhub.in",
            )
        with scol2:
            facebook_page = st.text_input(
                "Facebook Page",
                value=str(data.get("facebook_page", "")),
                placeholder="e.g., fb.com/fashionhubdindigul",
            )
            youtube_channel = st.text_input(
                "YouTube Channel",
                value=str(data.get("youtube_channel", "")),
                placeholder="e.g., youtube.com/@fashionhub",
            )
            contact_phone = st.text_input(
                "Contact Phone",
                value=str(data.get("contact_phone", "")),
                placeholder="e.g., +91 98765 43210",
            )

        activate_after = True
        if show_activate_toggle:
            activate_after = st.checkbox(
                "Set this business as active immediately after saving",
                value=True,
            )

        submitted = st.form_submit_button(submit_label, type="primary")

    resolved_industry = (
        custom_industry.strip()
        if industry == "Other" and custom_industry.strip()
        else industry
    )

    payload = {
        "name": name,
        "industry": resolved_industry,
        "location": location,
        "website_url": website_url,
        "target_audience": target_audience,
        "monthly_budget": monthly_budget,
        "primary_goal": primary_goal,
        "description": description,
        "instagram_handle": instagram_handle,
        "facebook_page": facebook_page,
        "linkedin_url": linkedin_url,
        "youtube_channel": youtube_channel,
        "contact_email": contact_email,
        "contact_phone": contact_phone,
    }
    return submitted, payload, activate_after


def _render_saved_profile_card(biz: dict) -> None:
    """Render a saved business profile card with actions."""
    bid = int(biz["id"])
    is_active = bool(biz.get("is_active"))
    score, completed, _ = compute_profile_completeness(biz)

    name = html.escape(str(biz.get("name", "")))
    industry = html.escape(str(biz.get("industry", "")))
    location = html.escape(str(biz.get("location", "")))
    budget = html.escape(format_inr(biz.get("monthly_budget", 0)))
    website = str(biz.get("website_url", "")).strip()
    audience = str(biz.get("target_audience", "")).strip()
    goal = str(biz.get("primary_goal", "")).strip()
    updated_at = html.escape(str(biz.get("updated_at", "")))
    desc = str(biz.get("description", "")).strip()

    status_pill = (
        '<span class="gl-pill gl-pill-emerald">● Active Profile</span>'
        if is_active
        else '<span class="gl-pill gl-pill-slate">Saved</span>'
    )

    social_badges = []
    if biz.get("instagram_handle"):
        social_badges.append(f'<span class="gl-pill gl-pill-indigo">IG: @{html.escape(biz["instagram_handle"])}</span>')
    if biz.get("facebook_page"):
        social_badges.append('<span class="gl-pill gl-pill-sky">Facebook</span>')
    if biz.get("linkedin_url"):
        social_badges.append('<span class="gl-pill gl-pill-sky">LinkedIn</span>')
    if biz.get("youtube_channel"):
        social_badges.append('<span class="gl-pill gl-pill-amber">YouTube</span>')

    desc_html = (
        f'<p style="font-size:0.84rem;color:#475569;margin:0.55rem 0 0 0;line-height:1.45;">{html.escape(desc)}</p>'
        if desc
        else ""
    )
    website_html = (
        f'<span>🌐 <a href="{html.escape(website)}" target="_blank" rel="noopener noreferrer">{html.escape(website)}</a></span>'
        if website
        else '<span>🌐 No website</span>'
    )
    audience_html = f"<span>👥 {html.escape(audience)}</span>" if audience else ""
    goal_html = f"<span>🎯 {html.escape(goal)}</span>" if goal else ""

    st.markdown(
        f"""<div class="gl-card" style="margin-bottom:0.65rem;border-left:4px solid {'#10B981' if is_active else '#CBD5E1'};">
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:0.75rem;">
<div>
<div style="display:flex;align-items:center;gap:0.55rem;flex-wrap:wrap;">
<span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.15rem;font-weight:800;color:#0F172A;">{name}</span>
{status_pill}
</div>
<div class="gl-biz-meta" style="margin-top:0.35rem;">
<span>🏷️ {industry}</span>
<span>📍 {location}</span>
<span>💰 {budget}/mo</span>
{website_html}
{audience_html}
{goal_html}
</div>
</div>
<div style="text-align:right;min-width:130px;">
<span class="gl-pill gl-pill-indigo">{score}% complete</span>
<div style="font-size:0.72rem;color:#94A3B8;margin-top:0.35rem;">Updated {updated_at} UTC</div>
</div>
</div>
{desc_html}
<div class="gl-profile-chip-row">{''.join(social_badges)}</div>
</div>""",
        unsafe_allow_html=True,
    )

    acol1, acol2, acol3, _ = st.columns([1.3, 1.0, 1.1, 3.6])
    with acol1:
        if not is_active:
            if st.button("Set Active", key=f"activate_{bid}", type="primary"):
                set_active_business(bid)
                st.session_state["flash_message"] = (
                    "success",
                    f"Switched active business to {biz['name']}.",
                )
                st.rerun()
        else:
            if st.button("Open Dashboard", key=f"open_dash_{bid}"):
                st.session_state["current_page"] = "dashboard"
                st.rerun()
    with acol2:
        if st.button("Edit", key=f"edit_{bid}"):
            st.session_state["editing_business_id"] = bid
            st.session_state["confirm_delete_id"] = None
            st.rerun()
    with acol3:
        if st.button("Delete", key=f"del_ask_{bid}"):
            st.session_state["confirm_delete_id"] = bid
            st.rerun()

    if st.session_state.get("confirm_delete_id") == bid:
        st.warning(f"Delete **{biz['name']}** permanently from SQLite?")
        ccol1, ccol2, _ = st.columns([1.4, 1.1, 4.5])
        with ccol1:
            if st.button("Yes, Delete", key=f"del_yes_{bid}", type="primary"):
                delete_business(bid)
                st.session_state["confirm_delete_id"] = None
                if st.session_state.get("editing_business_id") == bid:
                    st.session_state["editing_business_id"] = None
                st.session_state["flash_message"] = (
                    "info",
                    f"Deleted business profile '{biz['name']}' from SQLite.",
                )
                st.rerun()
        with ccol2:
            if st.button("Cancel", key=f"del_no_{bid}"):
                st.session_state["confirm_delete_id"] = None
                st.rerun()

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)


def render_business_profile_page() -> None:
    """Render the Business Profile CRUD management view."""
    businesses = get_all_businesses()
    count_badge = f"{len(businesses)} saved" if businesses else "0 saved (Empty DB)"
    render_page_header(
        title="Business Profile & Workspace",
        subtitle="Create, manage, and switch your businesses. All profiles persist permanently in local SQLite.",
        badges=[("Phase 2 • Live", "emerald"), (count_badge, "indigo")],
    )

    flash = st.session_state.pop("flash_message", None)
    if flash:
        kind, msg = flash
        if kind == "success":
            st.success(msg)
        elif kind == "info":
            st.info(msg)
        else:
            st.warning(msg)

    editing_id = st.session_state.get("editing_business_id")
    if editing_id is not None:
        target = next((b for b in businesses if int(b["id"]) == int(editing_id)), None)
        if target is None:
            st.session_state["editing_business_id"] = None
        else:
            st.info(f"Editing profile: **{target['name']}**")
            if st.button("← Back to Saved Profiles", key="cancel_edit_top"):
                st.session_state["editing_business_id"] = None
                st.rerun()
            submitted, payload, _ = _render_business_form(
                form_key=f"edit_business_{editing_id}",
                existing=target,
                submit_label="Save Changes",
                show_activate_toggle=False,
            )
            if submitted:
                errors = validate_business_payload(payload)
                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    update_business(int(editing_id), payload)
                    st.session_state["editing_business_id"] = None
                    st.session_state["flash_message"] = (
                        "success",
                        f"Updated '{payload['name']}' successfully in SQLite.",
                    )
                    st.rerun()
            return

    if not businesses:
        st.info(
            "No businesses saved yet. Enter your first business details below — "
            "they will be stored permanently in `data/growthlens.db`."
        )
        submitted, payload, activate_after = _render_business_form(
            form_key="create_first_business",
            existing=None,
            submit_label="Create First Business Profile",
            show_activate_toggle=False,
        )
        if submitted:
            errors = validate_business_payload(payload)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                create_business(payload, set_active=True)
                st.session_state["flash_message"] = (
                    "success",
                    f"Created '{payload['name']}' and saved it permanently to SQLite!",
                )
                st.rerun()
        return

    tab_saved, tab_add = st.tabs([f"Saved Profiles ({len(businesses)})", "+ Add New Business"])

    with tab_saved:
        for biz in businesses:
            _render_saved_profile_card(biz)

    with tab_add:
        st.caption("Add another business profile (e.g., for a second store or marketing agency client).")
        submitted, payload, activate_after = _render_business_form(
            form_key="create_new_business",
            existing=None,
            submit_label="Save New Business Profile",
            show_activate_toggle=True,
        )
        if submitted:
            errors = validate_business_payload(payload)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                create_business(payload, set_active=activate_after)
                st.session_state["flash_message"] = (
                    "success",
                    f"Added '{payload['name']}' to SQLite.",
                )
                st.rerun()
