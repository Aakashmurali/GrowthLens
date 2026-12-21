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
        short_desc="Audit meta tags, H1/H2 hierarchy, image alt text, and broken links for any URL.",
        phase_label="Phase 4",
        status="Upcoming",
        badge_variant="slate",
        highlights=(
            "Automatic fetch & HTML analysis via Requests + BeautifulSoup",
            "Checks meta title, meta description, H1/H2 headings, and canonical tag",
            "Detects missing image alt attributes and broken internal/external links",
            "Generates prioritized problem-and-suggestion SEO audit reports",
        ),
        required_inputs=("Business website URL from Business Profile",),
    ),
    ModuleInfo(
        key="competitor_intelligence",
        nav_label="Competitors",
        icon="⚔️",
        title="Competitor Intelligence",
        short_desc="Benchmark your SEO indicators, content structure, and social reach against rivals.",
        phase_label="Phase 5",
        status="Upcoming",
        badge_variant="slate",
        highlights=(
            "Side-by-side comparison across up to 5 local or online competitors",
            "Website SEO score, keyword gap, and content structure benchmarks",
            "Social media metric comparisons from uploaded CSV datasets",
            "Exportable competitor comparison summaries",
        ),
        required_inputs=("Competitor URLs", "Optional social CSV data"),
    ),
    ModuleInfo(
        key="social_media",
        nav_label="Social Media",
        icon="📱",
        title="Social Media Insights",
        short_desc="Track followers, reach, impressions, and engagement rates across platforms.",
        phase_label="Phase 6",
        status="Upcoming",
        badge_variant="slate",
        highlights=(
            "Supports Instagram, Facebook, LinkedIn, and YouTube tracking",
            "Manual entry and CSV import with automatic schema mapping",
            "Engagement rate formula: (Engagements / Reach) × 100",
            "Top-performing post and posting-frequency insights via Plotly",
        ),
        required_inputs=("Social handles", "CSV export or manual post metrics"),
    ),
    ModuleInfo(
        key="lead_management",
        nav_label="Lead Management",
        icon="👥",
        title="Lead Management CRM",
        short_desc="Organize potential customers from inquiry through follow-up and conversion.",
        phase_label="Phase 7",
        status="Upcoming",
        badge_variant="slate",
        highlights=(
            "SQLite-backed lead records with source, phone, email, and follow-up date",
            "Pipeline stages: New, Contacted, Interested, Converted, and Lost",
            "Conversion rate and lead-source ROI breakdown",
            "Overdue follow-up reminders and quick status updates",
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
    ("Phase 4", "Website & SEO Intelligence", "Next"),
    ("Phase 5", "Competitor Intelligence", "Upcoming"),
    ("Phase 6", "Social Media Insights", "Upcoming"),
    ("Phase 7", "Lead Management CRM", "Upcoming"),
    ("Phase 8", "Marketing Budget Optimizer", "Upcoming"),
    ("Phase 9", "Strategy Generator", "Upcoming"),
    ("Phase 10", "Reports, Testing & GitHub Polish", "Upcoming"),
)
