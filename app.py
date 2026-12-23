"""GrowthLens — Business Growth & Digital Marketing Intelligence Platform.

Phase 1 (Project Setup + Hybrid SaaS UI) & Phase 2 (Business Profile + SQLite).
"""

from __future__ import annotations

import streamlit as st

from components.theme import inject_theme
from database.db import (
    get_active_business,
    get_all_businesses,
    init_db,
    set_active_business,
)
from utils.modules import MODULE_BY_KEY, MODULES
from views.budget_optimizer import render_budget_optimizer_page
from views.business_profile import render_business_profile_page
from views.competitor_intelligence import render_competitor_intelligence_page
from views.dashboard import render_dashboard_page
from views.lead_management import render_lead_management_page
from views.reports_insights import render_reports_insights_page
from views.seo_intelligence import render_seo_intelligence_page
from views.social_media import render_social_media_page
from views.strategy_generator import render_strategy_generator_page
from views.upcoming_module import render_upcoming_module_page

st.set_page_config(
    page_title="GrowthLens — Digital Marketing Intelligence",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ensure SQLite schema exists (starts empty by design)
init_db()
inject_theme()

# Initialize router state
if "current_page" not in st.session_state or st.session_state["current_page"] not in MODULE_BY_KEY:
    st.session_state["current_page"] = "dashboard"


def _render_sidebar(businesses: list[dict], active_business: dict | None) -> None:
    """Render the dark GrowthLens sidebar with brand, switcher, and grouped nav."""
    with st.sidebar:
        st.markdown(
            """<div class="gl-brand">
<div class="gl-brand-icon">GL</div>
<div>
<div class="gl-brand-name">GrowthLens</div>
<div class="gl-brand-tagline">Analyse · Strategize · Grow</div>
</div>
</div>""",
            unsafe_allow_html=True,
        )

        st.markdown('<div class="gl-sidebar-section-label">Active Business</div>', unsafe_allow_html=True)

        if businesses:
            biz_ids = [int(b["id"]) for b in businesses]
            biz_labels = {
                int(b["id"]): f"{b['name']} — {b['location']}" for b in businesses
            }
            current_active_id = (
                int(active_business["id"]) if active_business else biz_ids[0]
            )
            selected_id = st.selectbox(
                "Switch active business",
                options=biz_ids,
                index=biz_ids.index(current_active_id),
                format_func=lambda bid: biz_labels[bid],
                label_visibility="collapsed",
                key="sidebar_business_switcher",
            )
            if selected_id != current_active_id:
                set_active_business(selected_id)
                st.rerun()
        else:
            st.markdown(
                """<div class="gl-sidebar-empty">
No business saved yet.<br>Open <strong style="color:#E2E8F0;">Business Profile</strong> to add your first one.
</div>""",
                unsafe_allow_html=True,
            )

        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown('<div class="gl-sidebar-section-label">Workspace</div>', unsafe_allow_html=True)

        current_page = st.session_state["current_page"]
        workspace_keys = ("dashboard", "business_profile")
        for key in workspace_keys:
            mod = MODULE_BY_KEY[key]
            is_selected = current_page == key
            if st.button(
                f"{mod.icon}  {mod.nav_label}",
                key=f"nav_{key}",
                type="primary" if is_selected else "secondary",
                width="stretch",
            ):
                if current_page != key:
                    st.session_state["current_page"] = key
                    st.session_state["editing_business_id"] = None
                    st.session_state["confirm_delete_id"] = None
                    st.rerun()

        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown('<div class="gl-sidebar-section-label">Intelligence Modules</div>', unsafe_allow_html=True)

        for mod in MODULES:
            if mod.key in workspace_keys:
                continue
            is_selected = current_page == mod.key
            if st.button(
                f"{mod.icon}  {mod.nav_label}",
                key=f"nav_{mod.key}",
                type="primary" if is_selected else "secondary",
                width="stretch",
            ):
                if current_page != mod.key:
                    st.session_state["current_page"] = mod.key
                    st.session_state["editing_business_id"] = None
                    st.session_state["confirm_delete_id"] = None
                    st.rerun()

        saved_count = len(businesses)
        st.markdown(
            f"""<div class="gl-sidebar-footer">
<div><span class="gl-dot-live"></span><strong>SQLite Local DB</strong></div>
<div style="margin-top:3px;">Profiles saved: <strong>{saved_count}</strong></div>
<div style="margin-top:2px;color:#10B981;font-size:0.71rem;font-weight:600;">All 10 Phases Complete • v1.0</div>
</div>""",
            unsafe_allow_html=True,
        )


def main() -> None:
    businesses = get_all_businesses()
    active_business = get_active_business()

    _render_sidebar(businesses, active_business)

    page_key = st.session_state["current_page"]
    if page_key == "dashboard":
        render_dashboard_page(active_business)
    elif page_key == "business_profile":
        render_business_profile_page()
    elif page_key == "seo_intelligence":
        render_seo_intelligence_page(active_business)
    elif page_key == "competitor_intelligence":
        render_competitor_intelligence_page(active_business)
    elif page_key == "social_media":
        render_social_media_page(active_business)
    elif page_key == "lead_management":
        render_lead_management_page(active_business)
    elif page_key == "budget_optimizer":
        render_budget_optimizer_page(active_business)
    elif page_key == "strategy_generator":
        render_strategy_generator_page(active_business)
    elif page_key == "reports_insights":
        render_reports_insights_page(active_business)
    else:
        module = MODULE_BY_KEY[page_key]
        render_upcoming_module_page(module, active_business)


if __name__ == "__main__":
    main()
