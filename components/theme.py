"""Custom Hybrid Theme CSS for GrowthLens (Dark Sidebar + Clean Light SaaS Workspace)."""

from __future__ import annotations

import streamlit as st

HYBRID_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {
    --gl-sidebar-bg: #0B1220;
    --gl-sidebar-surface: #131C31;
    --gl-sidebar-border: #1E293B;
    --gl-sidebar-text: #E2E8F0;
    --gl-sidebar-muted: #94A3B8;

    --gl-canvas: #F4F6FA;
    --gl-surface: #FFFFFF;
    --gl-border: #E2E8F0;
    --gl-border-soft: #EDF2F7;

    --gl-text: #0F172A;
    --gl-text-secondary: #475569;
    --gl-text-muted: #64748B;

    --gl-primary: #4F46E5;
    --gl-primary-hover: #4338CA;
    --gl-primary-soft: #EEF2FF;
    --gl-emerald: #10B981;
    --gl-emerald-soft: #ECFDF5;
    --gl-amber: #D97706;
    --gl-amber-soft: #FFFBEB;
    --gl-sky: #0284C7;
    --gl-sky-soft: #F0F9FF;
    --gl-rose: #E11D48;
    --gl-rose-soft: #FFF1F2;

    --gl-radius: 14px;
    --gl-shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 4px 16px rgba(15, 23, 42, 0.03);
    --gl-shadow-hover: 0 4px 12px rgba(15, 23, 42, 0.06), 0 10px 24px rgba(15, 23, 42, 0.05);
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

.stApp {
    background-color: var(--gl-canvas);
    color: var(--gl-text);
}

/* Tighten main container padding while clearing Streamlit's fixed top toolbar */
.block-container {
    padding-top: 3.85rem;
    padding-bottom: 3rem;
    padding-left: 2.25rem;
    padding-right: 2.25rem;
    max-width: 1380px;
}

/* Keep Streamlit's top toolbar clean and non-occluding */
header[data-testid="stHeader"] {
    background: transparent !important;
    backdrop-filter: none !important;
    height: 3rem;
}
#MainMenu, footer {
    visibility: hidden;
}

/* ================= DARK SIDEBAR ================= */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B1220 0%, #0F172A 100%);
    border-right: 1px solid var(--gl-sidebar-border);
    width: 280px !important;
}

section[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.15rem;
    padding-left: 0.9rem;
    padding-right: 0.9rem;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span {
    color: var(--gl-sidebar-text);
}

section[data-testid="stSidebar"] hr {
    border-color: var(--gl-sidebar-border);
    margin: 0.85rem 0;
}

/* Collapse/expand button inside sidebar */
section[data-testid="stSidebar"] button[kind="header"],
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button {
    color: var(--gl-sidebar-muted) !important;
}

/* Sidebar Brand Card */
.gl-brand {
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 0.35rem 0.4rem 0.8rem 0.4rem;
    margin-bottom: 0.25rem;
}

.gl-brand-icon {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    background: linear-gradient(135deg, #4F46E5 0%, #0EA5E9 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #FFFFFF;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 800;
    font-size: 1.05rem;
    box-shadow: 0 4px 14px rgba(79, 70, 229, 0.38);
    flex-shrink: 0;
}

.gl-brand-name {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.18rem;
    font-weight: 800;
    color: #FFFFFF !important;
    letter-spacing: -0.02em;
    line-height: 1.15;
}

.gl-brand-tagline {
    font-size: 0.7rem;
    color: #94A3B8 !important;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    font-weight: 600;
    margin-top: 2px;
}

.gl-sidebar-section-label {
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: #64748B !important;
    padding: 0.35rem 0.5rem 0.3rem 0.5rem;
}

/* Sidebar Active Business Selectbox */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
    background-color: #162033 !important;
    border: 1px solid #26334D !important;
    border-radius: 10px !important;
    color: #F8FAFC !important;
    font-size: 0.87rem !important;
}
section[data-testid="stSidebar"] div[data-baseweb="select"] svg {
    fill: #94A3B8 !important;
}
section[data-testid="stSidebar"] div[data-baseweb="select"] span {
    color: #F8FAFC !important;
}

/* Sidebar empty business pill */
.gl-sidebar-empty {
    background: #131C31;
    border: 1px dashed #2A3956;
    border-radius: 10px;
    padding: 0.65rem 0.75rem;
    font-size: 0.78rem;
    color: #94A3B8;
    line-height: 1.4;
}

/* Sidebar nav buttons */
section[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    text-align: left !important;
    justify-content: flex-start !important;
    background: transparent;
    color: #CBD5E1 !important;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 0.52rem 0.72rem;
    font-size: 0.86rem;
    font-weight: 500;
    transition: all 0.16s ease;
    box-shadow: none !important;
    margin-bottom: 1px;
}

section[data-testid="stSidebar"] .stButton > button > div {
    justify-content: flex-start !important;
    width: 100%;
    text-align: left !important;
}

section[data-testid="stSidebar"] .stButton > button:hover {
    background: #162033 !important;
    color: #FFFFFF !important;
    border-color: #24324B !important;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    font-weight: 600;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35) !important;
}

section[data-testid="stSidebar"] .stButton > button p {
    color: inherit !important;
    font-size: 0.86rem !important;
    text-align: left !important;
    width: 100%;
}

/* Sidebar footer card */
.gl-sidebar-footer {
    margin-top: 0.75rem;
    background: #131C31;
    border: 1px solid #1E293B;
    border-radius: 11px;
    padding: 0.75rem 0.85rem;
    font-size: 0.75rem;
    color: #94A3B8;
    line-height: 1.45;
}
.gl-sidebar-footer strong {
    color: #E2E8F0;
    font-weight: 600;
}
.gl-dot-live {
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #10B981;
    margin-right: 6px;
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.75);
}

/* ================= LIGHT CONTENT AREA ================= */
.gl-page-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    margin-bottom: 1.35rem;
    padding-bottom: 1rem;
    border-bottom: 1px solid var(--gl-border);
}

.gl-page-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.7rem;
    font-weight: 800;
    color: var(--gl-text);
    letter-spacing: -0.025em;
    margin: 0;
    line-height: 1.2;
}

.gl-page-subtitle {
    font-size: 0.92rem;
    color: var(--gl-text-muted);
    margin: 0.3rem 0 0 0;
    line-height: 1.45;
}

.gl-header-badges {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}

.gl-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.68rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    line-height: 1.2;
    white-space: nowrap;
}
.gl-pill-indigo { background: var(--gl-primary-soft); color: var(--gl-primary); border: 1px solid #E0E7FF; }
.gl-pill-emerald { background: var(--gl-emerald-soft); color: #059669; border: 1px solid #A7F3D0; }
.gl-pill-amber { background: var(--gl-amber-soft); color: #B45309; border: 1px solid #FDE68A; }
.gl-pill-slate { background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; }
.gl-pill-sky { background: var(--gl-sky-soft); color: var(--gl-sky); border: 1px solid #BAE6FD; }

/* Card Surface */
.gl-card {
    background: var(--gl-surface);
    border: 1px solid var(--gl-border);
    border-radius: var(--gl-radius);
    padding: 1.2rem 1.3rem;
    box-shadow: var(--gl-shadow);
    height: 100%;
    transition: box-shadow 0.18s ease, border-color 0.18s ease;
}
.gl-card:hover {
    border-color: #CBD5E1;
    box-shadow: var(--gl-shadow-hover);
}

.gl-card-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.02rem;
    font-weight: 700;
    color: var(--gl-text);
    margin: 0 0 0.2rem 0;
}
.gl-card-subtitle {
    font-size: 0.82rem;
    color: var(--gl-text-muted);
    margin: 0 0 0.9rem 0;
}

/* KPI Cards */
.gl-kpi {
    background: var(--gl-surface);
    border: 1px solid var(--gl-border);
    border-radius: var(--gl-radius);
    padding: 1.15rem 1.25rem;
    box-shadow: var(--gl-shadow);
    position: relative;
    overflow: hidden;
    height: 100%;
    min-height: 216px;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
}
.gl-kpi-accent {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
}
.gl-kpi-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.6rem;
}
.gl-kpi-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--gl-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.gl-kpi-icon {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
}
.gl-kpi-value {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.65rem;
    font-weight: 800;
    color: var(--gl-text);
    letter-spacing: -0.02em;
    line-height: 1.15;
    margin-bottom: 0.35rem;
}
.gl-kpi-note {
    font-size: 0.78rem;
    color: var(--gl-text-muted);
}

/* Onboarding Hero Card */
.gl-hero {
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #312E81 100%);
    border-radius: 18px;
    padding: 2rem 2.2rem;
    color: #FFFFFF;
    box-shadow: 0 12px 32px rgba(15, 23, 42, 0.14);
    margin-bottom: 1.25rem;
    position: relative;
    overflow: hidden;
}
.gl-hero-kicker {
    display: inline-block;
    background: rgba(99, 102, 241, 0.28);
    border: 1px solid rgba(165, 180, 252, 0.35);
    color: #C7D2FE;
    padding: 0.25rem 0.7rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    margin-bottom: 0.85rem;
    letter-spacing: 0.02em;
}
.gl-hero h2 {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.75rem;
    font-weight: 800;
    color: #FFFFFF;
    margin: 0 0 0.55rem 0;
    letter-spacing: -0.02em;
    line-height: 1.25;
}
.gl-hero p {
    font-size: 0.96rem;
    color: #CBD5E1;
    max-width: 680px;
    margin: 0;
    line-height: 1.55;
}

/* Active Business Banner */
.gl-biz-banner {
    background: var(--gl-surface);
    border: 1px solid var(--gl-border);
    border-left: 4px solid var(--gl-primary);
    border-radius: var(--gl-radius);
    padding: 1.05rem 1.3rem;
    margin-bottom: 1.15rem;
    box-shadow: var(--gl-shadow);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
}
.gl-biz-name {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.2rem;
    font-weight: 800;
    color: var(--gl-text);
    margin: 0;
}
.gl-biz-meta {
    font-size: 0.84rem;
    color: var(--gl-text-secondary);
    margin-top: 0.22rem;
    display: flex;
    flex-wrap: wrap;
    gap: 0.85rem;
}
.gl-biz-meta a {
    color: var(--gl-primary);
    text-decoration: none;
    font-weight: 500;
}
.gl-biz-meta a:hover {
    text-decoration: underline;
}

/* Module grid card */
.gl-module-card {
    background: var(--gl-surface);
    border: 1px solid var(--gl-border);
    border-radius: 13px;
    padding: 1rem 1.1rem;
    height: 100%;
    min-height: 208px;
    margin-bottom: 0.45rem;
    box-shadow: var(--gl-shadow);
    transition: all 0.16s ease;
    display: flex;
    flex-direction: column;
    gap: 0.45rem;
}
.gl-module-card:hover {
    border-color: #C7D2FE;
    transform: translateY(-1px);
    box-shadow: var(--gl-shadow-hover);
}
.gl-module-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
}
.gl-module-icon {
    font-size: 1.2rem;
}
.gl-module-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.94rem;
    font-weight: 700;
    color: var(--gl-text);
    margin: 0.1rem 0 0 0;
}
.gl-module-desc {
    font-size: 0.8rem;
    color: var(--gl-text-muted);
    line-height: 1.45;
    margin: 0;
}

/* Progress bar */
.gl-progress-track {
    width: 100%;
    height: 9px;
    background: #E2E8F0;
    border-radius: 999px;
    overflow: hidden;
    margin: 0.55rem 0 0.7rem 0;
}
.gl-progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #4F46E5 0%, #10B981 100%);
    border-radius: 999px;
    transition: width 0.3s ease;
}

/* Checklist rows */
.gl-check-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.48rem 0;
    border-bottom: 1px solid var(--gl-border-soft);
    font-size: 0.84rem;
}
.gl-check-row:last-child {
    border-bottom: none;
}

/* Clean buttons inside main canvas */
.stApp .block-container .stButton > button[kind="primary"] {
    background: var(--gl-primary);
    color: #FFFFFF;
    border: none;
    border-radius: 9px;
    font-weight: 600;
    padding: 0.48rem 1rem;
    box-shadow: 0 2px 6px rgba(79, 70, 229, 0.22);
}
.stApp .block-container .stButton > button[kind="primary"]:hover {
    background: var(--gl-primary-hover);
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
}
.stApp .block-container .stButton > button[kind="secondary"] {
    background: #FFFFFF;
    color: var(--gl-text);
    border: 1px solid var(--gl-border);
    border-radius: 9px;
    font-weight: 500;
}
.stApp .block-container .stButton > button[kind="secondary"]:hover {
    border-color: #CBD5E1;
    background: #F8FAFC;
}

/* Clean Streamlit bordered container matching .gl-card */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--gl-surface);
    border: 1px solid var(--gl-border) !important;
    border-radius: var(--gl-radius) !important;
    padding: 1.2rem 1.3rem !important;
    box-shadow: var(--gl-shadow);
}

/* Clean Streamlit form container */
div[data-testid="stForm"] {
    background: var(--gl-surface);
    border: 1px solid var(--gl-border);
    border-radius: var(--gl-radius);
    padding: 1.4rem 1.5rem;
    box-shadow: var(--gl-shadow);
}

/* Tab bar styling */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.4rem;
    border-bottom: 1px solid var(--gl-border);
}
.stTabs [data-baseweb="tab"] {
    font-weight: 600;
    font-size: 0.88rem;
    color: var(--gl-text-muted);
    padding: 0.55rem 0.95rem;
}
.stTabs [aria-selected="true"] {
    color: var(--gl-primary) !important;
}

/* Section heading */
.gl-section-heading {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--gl-text);
    margin: 1.4rem 0 0.7rem 0;
    letter-spacing: -0.015em;
}

/* Business profile card item */
.gl-profile-chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-top: 0.5rem;
}
</style>
"""


def inject_theme() -> None:
    """Apply the GrowthLens hybrid CSS theme to the active Streamlit page."""
    st.markdown(HYBRID_CSS, unsafe_allow_html=True)
