"""Roadmap preview view for upcoming GrowthLens modules (Modules 2–8)."""

from __future__ import annotations

import html
import streamlit as st

from components.header import render_page_header
from components.ui_cards import render_active_business_banner
from utils.modules import ModuleInfo


def render_upcoming_module_page(module: ModuleInfo, active_business: dict | None) -> None:
    """Render a polished preview page explaining what an upcoming module will do."""
    render_page_header(
        title=f"{module.icon} {module.title}",
        subtitle=module.short_desc,
        badges=[(module.phase_label, "indigo"), ("Planned", "amber")],
    )

    if active_business is not None:
        render_active_business_banner(active_business)
    else:
        st.info(
            "Tip: Create your first Business Profile now so it is ready automatically "
            f"when **{module.title}** goes live in {module.phase_label}."
        )

    left, right = st.columns([1.35, 1.0], gap="large")
    with left:
        items_html = "".join(
            f'<div class="gl-check-row">'
            f'<span style="color:#1E293B;">✓ {html.escape(item)}</span>'
            f'<span class="gl-pill gl-pill-slate">Planned</span>'
            f"</div>"
            for item in module.highlights
        )
        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">What You Will Be Able To Do</p>
<p class="gl-card-subtitle">Capabilities scheduled for {html.escape(module.phase_label)} of GrowthLens.</p>
{items_html}
</div>""",
            unsafe_allow_html=True,
        )

    with right:
        inputs_html = "".join(
            f'<li style="margin-bottom:0.4rem;color:#334155;font-size:0.88rem;">{html.escape(inp)}</li>'
            for inp in module.required_inputs
        )
        st.markdown(
            f"""<div class="gl-card">
<p class="gl-card-title">Data Inputs Needed</p>
<p class="gl-card-subtitle">These inputs power accurate analysis for this module.</p>
<ul style="padding-left:1.2rem;margin:0 0 0.85rem 0;">{inputs_html}</ul>
<span class="gl-pill gl-pill-sky">Connected to SQLite profile architecture</span>
</div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
    b1, b2, _ = st.columns([2.2, 2.3, 3.0])
    with b1:
        if st.button("Manage Business Profile", type="primary", width="stretch"):
            st.session_state["current_page"] = "business_profile"
            st.rerun()
    with b2:
        if st.button("← Back to Overview Dashboard", width="stretch"):
            st.session_state["current_page"] = "dashboard"
            st.rerun()
