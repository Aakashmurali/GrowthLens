"""Central catalog of GrowthLens modules and roadmap metadata."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleInfo:
    key: str
    nav_label: str
    icon: str
    title: str
    short_desc: str
    phase_label: str
    status: str  # "Live", "Foundation", "Upcoming"
    badge_variant: str
    highlights: tuple[str, ...]
    required_inputs: tuple[str, ...]


MODULES: tuple[ModuleInfo, ...] = (
    ModuleInfo(
        key="dashboard",
        nav_label="Overview Dashboard",
        icon="📊",
        title="Business Overview Dashboard",
        short_desc="Dynamic marketing KPIs, MoM trends, CSV import, traffic sources & budget split.",
        phase_label="Phase 1–3",
        status="Live",
        badge_variant="emerald",
        highlights=(
            "Live SQLite monthly metrics with MoM delta badges & CPL/ROAS strip",
            "Interactive Plotly charts for Visitors, Leads, Spend vs Revenue & Conv. Rate",
            "Bulk CSV import with preview, validation & downloadable sample template",
            "Per-month Traffic Sources breakdown with channel filter",
        ),
        required_inputs=("Business profile", "Monthly metrics or CSV upload"),
    ),
    ModuleInfo(
        key="business_profile",
        nav_label="Business Profile",
        icon="🏢",
        title="Business Profile & Workspace",
        short_desc="Create, switch, edit, and permanently store business profiles in local SQLite.",
        phase_label="Phase 2",
        status="Live",
        badge_variant="emerald",
        highlights=(
            "Full Create, Read, Update, Delete (CRUD) persistence in SQLite",
            "Multi-business switching preserved across app restarts",
            "Validation for website URLs, email, phone, and ₹ budget",
            "Social channel handles ready for upcoming analytics modules",
        ),
        required_inputs=("Business name", "Industry", "Location"),
    ),
    ModuleInfo(
        key="seo_intelligence",
        nav_label="SEO Intelligence",
        icon="🔍",
        title="Website & SEO Intelligence",
        short_desc="Live SEO score, meta tags, H1/H2 hierarchy, image alt text, speed & broken links.",
        phase_label="Phase 4",
        status="Live",
        badge_variant="emerald",
        highlights=(
            "SSRF-safe HTML fetch & analysis via Requests + BeautifulSoup",
            "Meta title, description, canonical, viewport, Open Graph & H1/H2 checks",
            "Image alt text detection & optional broken-link sampling",
            "SQLite audit history with score trend chart & CSV export",
        ),
        required_inputs=("Any public HTTP(S) website URL",),
    ),
    ModuleInfo(
        key="competitor_intelligence",
        nav_label="Competitors",
        icon="⚔️",
        title="Competitor Intelligence",
        short_desc="Side-by-side SEO benchmark, content depth, keyword gaps & social engagement comparison.",
        phase_label="Phase 5",
        status="Live",
        badge_variant="emerald",
        highlights=(
            "Live SEO audits reusing SSRF-safe analyzer + batch Audit All action",
            "Side-by-side benchmark matrix comparing Your Business vs competitors",
            "Keyword gap & shared keyword discovery from titles, meta & H1/H2 tags",
            "Social metrics editor, CSV import/template & downloadable comparison report",
        ),
        required_inputs=("Competitor URLs", "Optional social CSV data"),
    ),
    ModuleInfo(
        key="social_media",
        nav_label="Social Media",
        icon="📱",
        title="Social Media Insights",
        short_desc="Track followers, reach, impressions, engagement rate & top content across 4 platforms.",
        phase_label="Phase 6",
        status="Live",
        badge_variant="emerald",
        highlights=(
            "Instagram, Facebook, LinkedIn & YouTube post tracking in SQLite",
            "Automatic Engagement Rate: (Likes + Comments + Shares) ÷ Reach × 100",
            "Manual entry + validated CSV bulk import with downloadable template",
            "Plotly trend, platform comparison & best content-format charts",
        ),
        required_inputs=("Manual post metrics or CSV upload",),
    ),
    ModuleInfo(
        key="lead_management",
        nav_label="Lead Management",
        icon="👥",
        title="Lead Management CRM",
        short_desc="Track customer inquiries, follow-up alerts, conversion rate & source ROI.",
        phase_label="Phase 7",
        status="Live",
        badge_variant="emerald",
        highlights=(
            "Full SQLite CRUD with New, Contacted, Interested, Converted & Lost stages",
            "Overdue & due-today follow-up reminders with quick stage updates",
            "Pipeline stage & source conversion charts powered by Plotly",
            "Bulk CSV import with validation, template & full CRM export",
        ),
        required_inputs=("Customer inquiries or CSV lead import",),
    ),
    ModuleInfo(
        key="budget_optimizer",
        nav_label="Budget Optimizer",
        icon="💰",
        title="Marketing Budget Optimizer",
        short_desc="Plan channel spend and measure CPC, CPA, CTR, and ROAS performance.",
        phase_label="Phase 8",
        status="Upcoming",
        badge_variant="slate",
        highlights=(
            "Interactive budget allocator across Google Ads, Meta Ads, SEO & Content",
            "Automatic calculation of CPC, CPA, CTR, and ROAS (Revenue / Ad Spend)",
            "Scenario simulation showing reallocation impact on leads and revenue",
            "Saved monthly budget plans synced with your Business Profile",
        ),
        required_inputs=("Monthly budget", "Campaign spend & revenue metrics"),
    ),
    ModuleInfo(
        key="strategy_generator",
        nav_label="Strategy Generator",
        icon="🧠",
        title="Marketing Strategy Generator",
        short_desc="Turn SEO, social, lead, and budget findings into actionable growth plans.",
        phase_label="Phase 9",
        status="Upcoming",
        badge_variant="slate",
        highlights=(
            "Rule-based + optional AI API recommendations tailored to your industry",
            "Prioritizes high-impact fixes (Reels cadence, SEO pages, follow-ups)",
            "Generates structured 30-day and 90-day execution checklists",
            "Connects directly to gaps discovered across Modules 2–6",
        ),
        required_inputs=("Business profile", "Completed analyses from Modules 2–6"),
    ),
    ModuleInfo(
        key="reports_insights",
        nav_label="Reports & Exports",
        icon="📄",
        title="Reports & Insights Center",
        short_desc="Compile executive business growth reports and export to PDF or CSV.",
        phase_label="Phase 10",
        status="Upcoming",
        badge_variant="slate",
        highlights=(
            "Unified report covering SEO, competitors, social, leads, and budget",
            "Professional branded PDF generation powered by ReportLab",
            "One-click CSV export for raw marketing tables",
            "Ready to share with business owners, clients, or interview reviewers",
        ),
        required_inputs=("Saved analysis data from any active module",),
    ),
)

MODULE_BY_KEY: dict[str, ModuleInfo] = {m.key: m for m in MODULES}

CORE_EIGHT_MODULES: tuple[ModuleInfo, ...] = tuple(
    m for m in MODULES if m.key != "business_profile"
)

ROADMAP_PHASES: tuple[tuple[str, str, str], ...] = (
    ("Phase 1", "Project setup & Hybrid UI Shell", "Complete"),
    ("Phase 2", "Business Profile & SQLite Persistence", "Complete"),
    ("Phase 3", "Dynamic Overview Dashboard & Metrics", "Complete"),
    ("Phase 4", "Website & SEO Intelligence", "Complete"),
    ("Phase 5", "Competitor Intelligence", "Complete"),
    ("Phase 6", "Social Media Insights", "Complete"),
    ("Phase 7", "Lead Management CRM", "Complete"),
    ("Phase 8", "Marketing Budget Optimizer", "Next"),
    ("Phase 9", "Strategy Generator", "Upcoming"),
    ("Phase 10", "Reports, Testing & GitHub Polish", "Upcoming"),
)
