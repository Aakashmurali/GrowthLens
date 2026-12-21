"""Page header component for GrowthLens."""

from __future__ import annotations

import html
import streamlit as st


def render_page_header(
    title: str,
    subtitle: str,
    badges: list[tuple[str, str]] | None = None,
) -> None:
    """Render a unified page header with optional colored pill badges.

    Each badge tuple is ``(label, variant)`` where variant is one of:
    ``indigo``, ``emerald``, ``amber``, ``sky``, ``slate``.
    """
    badge_html = ""
    if badges:
        parts = []
        for label, variant in badges:
            cls = f"gl-pill-{variant}" if variant in ("indigo", "emerald", "amber", "sky", "slate") else "gl-pill-slate"
            parts.append(f'<span class="gl-pill {cls}">{html.escape(label)}</span>')
        badge_html = f'<div class="gl-header-badges">{"".join(parts)}</div>'

    st.markdown(
        f"""<div class="gl-page-header">
<div>
<h1 class="gl-page-title">{html.escape(title)}</h1>
<p class="gl-page-subtitle">{html.escape(subtitle)}</p>
</div>
{badge_html}
</div>""",
        unsafe_allow_html=True,
    )
