"""Phase 9: Cross-module Marketing Strategy Generator engine.

Synthesizes live SQLite signals from Business Profile, Monthly Metrics,
SEO Audits, Competitors, Social Media Insights, Lead CRM, and Budget Optimizer
into prioritized growth recommendations and a 30/90-day execution roadmap.
"""

from __future__ import annotations

import io
from typing import Any

import pandas as pd

from utils.budget_utils import compute_budget_summary, generate_starter_plan
from utils.competitor_intel import compute_keyword_gaps, extract_audit_keywords
from utils.lead_utils import compute_lead_summary
from utils.metrics import compute_dashboard_summary
from utils.social_analytics import compute_social_summary
from utils.validators import compute_profile_completeness, format_inr

CHALLENGE_OPTIONS: list[str] = [
    "Website visitors are not converting into leads",
    "Low Instagram / social media engagement",
    "Lower online visibility than local competitors",
    "Unclear how to allocate monthly marketing budget",
    "Slow lead follow-up or lost customer inquiries",
    "Need stronger customer trust & reviews",
]

INDUSTRY_PLAYBOOKS: dict[str, list[dict[str, str]]] = {
    "Clothing & Apparel": [
        {
            "pillar": "Social Media",
            "problem": "Apparel discovery relies heavily on short-form visual styling content.",
            "action": "Publish 3 Instagram Reels per week (outfit styling, new arrivals, festive lookbooks) with local hashtags and DM call-to-actions.",
            "impact": "Higher organic reach & direct Instagram DM inquiries",
            "metric": "Reels reach & DM leads/week",
        },
        {
            "pillar": "SEO",
            "problem": "Generic product pages miss local high-intent searches.",
            "action": "Optimize category pages with city + garment keywords (e.g., silk sarees, cotton shirts, festive wear) plus clear pricing & WhatsApp order buttons.",
            "impact": "Stronger Google local rankings & checkout conversion",
            "metric": "Organic visitors & product clicks",
        },
    ],
    "Food & Restaurant": [
        {
            "pillar": "Social Media",
            "problem": "Local diners choose restaurants based on visual dish appeal and reviews.",
            "action": "Share behind-the-kitchen Reels, daily specials stories, and encourage Google Map photo reviews after dine-in orders.",
            "impact": "Boosted footfall & weekend table reservations",
            "metric": "Local reach & Google review count",
        },
        {
            "pillar": "SEO",
            "problem": "Missing local search triggers reduces walk-in discovery.",
            "action": "Highlight signature dishes, delivery timings, and exact neighborhood keywords on your homepage and menu page.",
            "impact": "Higher 'near me' discovery",
            "metric": "Calls & direction requests",
        },
    ],
    "Education & Coaching": [
        {
            "pillar": "Content & Trust",
            "problem": "Students and parents need proof of outcomes before enrolling.",
            "action": "Publish student success testimonials, free demo-class landing pages, and weekly exam-prep YouTube Shorts/Reels.",
            "impact": "Higher demo sign-ups & parent trust",
            "metric": "Demo inquiries & enrollment conversion %",
        },
    ],
    "E-Commerce & Retail": [
        {
            "pillar": "Leads & CRM",
            "problem": "Abandoned shoppers rarely return without timely reminders.",
            "action": "Capture WhatsApp/email leads with a first-order offer and follow up within 24 hours featuring customer reviews and urgency.",
            "impact": "Higher repeat & first-purchase conversion rate",
            "metric": "Lead-to-order conversion %",
        },
    ],
    "Digital Marketing Agency": [
        {
            "pillar": "Content & Trust",
            "problem": "Prospective clients evaluate agencies on measurable case studies.",
            "action": "Publish 1 LinkedIn case study per week showing before/after ROAS, SEO score jumps, or lead growth metrics.",
            "impact": "Higher quality inbound B2B retainers",
            "metric": "Qualified discovery calls/month",
        },
    ],
}

DEFAULT_PLAYBOOK: list[dict[str, str]] = [
    {
        "pillar": "Content & Trust",
        "problem": "New visitors hesitate to buy without social proof.",
        "action": "Feature customer testimonials, clear service pricing/benefits, and a direct WhatsApp or phone CTA above the fold.",
        "impact": "Immediate lift in visitor-to-lead conversion rate",
        "metric": "Website conversion rate (%)",
    },
    {
        "pillar": "Social Media",
        "problem": "Inconsistent posting reduces organic visibility.",
        "action": "Commit to 3 value-driven posts/Reels per week covering customer FAQs, product demos, and behind-the-scenes stories.",
        "impact": "Steadier follower growth and higher engagement",
        "metric": "Weekly reach & engagement rate (%)",
    },
]


def _compute_growth_score(
    profile_score: int,
    latest_seo: dict | None,
    social_summary: dict,
    lead_summary: dict,
    budget_summary: dict,
    competitors_count: int,
) -> tuple[int, dict[str, int]]:
    """Compute weighted Growth Readiness & Performance Score (0–100)."""
    # 1. Business Profile completeness (20 pts)
    p_pts = round((profile_score / 100.0) * 20)

    # 2. SEO Health (25 pts)
    if latest_seo:
        s_pts = round((int(latest_seo.get("seo_score", 0) or 0) / 100.0) * 25)
    else:
        s_pts = 0

    # 3. Social Media Engagement (20 pts)
    if social_summary.get("has_data"):
        er = float(social_summary.get("avg_engagement_rate", 0.0) or 0.0)
        # Benchmark: >= 6% engagement earns full points
        soc_pts = min(20, round((er / 6.0) * 20))
    else:
        soc_pts = 0

    # 4. Lead Management & Conversion (20 pts)
    if lead_summary.get("has_data"):
        conv = float(lead_summary.get("conversion_rate", 0.0) or 0.0)
        overdue = int(lead_summary.get("overdue_count", 0) or 0)
        base_lead = min(20, round(6 + (conv / 25.0) * 14))
        penalty = min(8, overdue * 2)
        l_pts = max(2, base_lead - penalty)
    else:
        l_pts = 0

    # 5. Budget & Competitor Tracking (15 pts: 10 budget + 5 competitors)
    b_pts = 0
    if budget_summary.get("has_data"):
        roas = float(budget_summary.get("overall_roas", 0.0) or 0.0)
        if roas >= 3.0:
            b_pts = 10
        elif roas >= 1.5:
            b_pts = 7
        else:
            b_pts = 4
    c_pts = 5 if competitors_count > 0 else 0

    total = max(0, min(100, p_pts + s_pts + soc_pts + l_pts + b_pts + c_pts))
    breakdown = {
        "Profile Foundation": p_pts,
        "Website & SEO": s_pts,
        "Social Engagement": soc_pts,
        "Lead Pipeline": l_pts,
        "Budget & Competitors": b_pts + c_pts,
    }
    return total, breakdown


def generate_growth_strategy(
    business: dict[str, Any],
    monthly_metrics: list[dict[str, Any]],
    seo_audits: list[dict[str, Any]],
    competitors: list[dict[str, Any]],
    social_posts: list[dict[str, Any]],
    leads: list[dict[str, Any]],
    budget_items: list[dict[str, Any]],
    selected_challenges: list[str] | None = None,
    title: str | None = None,
    custom_note: str = "",
) -> dict[str, Any]:
    """Synthesize live cross-module SQLite data into an actionable growth strategy."""
    biz_name = str(business.get("name", "Your Business")).strip()
    industry = str(business.get("industry", "Local Services")).strip()
    location = str(business.get("location", "")).strip()
    monthly_budget = float(business.get("monthly_budget", 0.0) or 0.0)
    challenges = list(selected_challenges or [])

    profile_score, _, profile_missing = compute_profile_completeness(business)
    metrics_summary = compute_dashboard_summary(monthly_metrics)
    latest_seo = seo_audits[0] if seo_audits else None
    social_summary = compute_social_summary(social_posts)
    lead_summary = compute_lead_summary(leads)
    budget_summary = compute_budget_summary(budget_items, target_budget=monthly_budget)

    growth_score, score_breakdown = _compute_growth_score(
        profile_score, latest_seo, social_summary, lead_summary, budget_summary, len(competitors)
    )

    recs: list[dict[str, str]] = []
    seen_actions: set[str] = set()

    def add_rec(priority: str, pillar: str, problem: str, action: str, impact: str, metric: str) -> None:
        key = action.lower()[:55]
        if key in seen_actions:
            return
        seen_actions.add(key)
        recs.append(
            {
                "priority": priority,
                "pillar": pillar,
                "problem": problem,
                "action": action,
                "impact": impact,
                "metric": metric,
            }
        )

    # 1. Profile Readiness
    if profile_missing:
        add_rec(
            "Medium" if profile_score >= 60 else "High",
            "Profile Setup",
            f"Business profile is {profile_score}% complete (missing: {', '.join(profile_missing[:4])}).",
            "Complete missing website, social handles, primary goal, and monthly budget fields in Business Profile.",
            "Unlocks accurate SEO, social, and budget planning across GrowthLens",
            "Profile completeness (%)",
        )

    # 2. SEO Signals
    if latest_seo:
        seo_score = int(latest_seo.get("seo_score", 0) or 0)
        critical_issues = [i for i in latest_seo.get("issues", []) if i.get("severity") == "Critical"]
        if seo_score < 70 or critical_issues:
            first_fix = (
                critical_issues[0]["suggestion"]
                if critical_issues
                else "Optimize meta title, description, H1/H2 structure, and image alt text."
            )
            add_rec(
                "High",
                "SEO",
                f"Latest website SEO score is {seo_score}/100 with {len(critical_issues)} critical issue(s).",
                first_fix,
                "Improves Google search visibility and organic traffic quality",
                "SEO Health Score (target: 80+)",
            )
        if int(latest_seo.get("images_missing_alt", 0) or 0) > 0:
            add_rec(
                "Medium",
                "SEO",
                f"{latest_seo['images_missing_alt']} website image(s) are missing alt descriptions.",
                "Add descriptive, keyword-friendly alt text to all product and hero images.",
                "Boosts Google Image search traffic & accessibility",
                "Images missing alt (target: 0)",
            )
    else:
        add_rec(
            "High",
            "SEO",
            "No website SEO audit has been completed yet.",
            "Run your first audit inside SEO Intelligence to identify missing meta tags, H1 issues, or broken links.",
            "Reveals immediate technical & on-page ranking fixes",
            "Baseline SEO Score",
        )

    # 3. Competitor Keyword Gaps
    if competitors:
        biz_kws = extract_audit_keywords(latest_seo)
        gap_info = compute_keyword_gaps(biz_kws, competitors)
        top_gaps = [g["keyword"] for g in gap_info["gap_keywords"][:5]]
        if top_gaps:
            add_rec(
                "High",
                "Competitors",
                f"Competitors target {len(gap_info['gap_keywords'])} keyword(s) missing from your site (e.g., {', '.join(top_gaps)}).",
                f"Create or update landing-page headings and descriptions around: {', '.join(top_gaps)}.",
                "Closes organic search gap against local rivals",
                "Shared keywords vs competitors",
            )
    elif "Lower online visibility than local competitors" in challenges:
        add_rec(
            "High",
            "Competitors",
            "Local competitor digital presence has not been benchmarked yet.",
            "Add 2–3 key local competitors in Competitor Intelligence and run SEO audits to spot keyword & content gaps.",
            "Clear benchmark targets for ranking & social growth",
            "SEO score gap vs top rival",
        )

    # 4. Social Media Signals
    if social_summary.get("has_data"):
        er = float(social_summary.get("avg_engagement_rate", 0.0) or 0.0)
        best_fmt = social_summary.get("best_content_type")
        if er < 3.5:
            fmt_hint = f" (focus more on {best_fmt['Content Type']} — your best format at {best_fmt['Avg. Engagement Rate (%)']:.2f}% ER)" if best_fmt else ""
            add_rec(
                "High",
                "Social Media",
                f"Average social engagement rate is {er:.2f}%, below the 3.5–5%+ SME benchmark.",
                f"Shift to hook-first Reels/short videos, post 3–4x/week, and end captions with a question or WhatsApp CTA{fmt_hint}.",
                "Lifts organic reach, saves, shares & inbound DMs",
                "Engagement Rate (target: 4%+)",
            )
        elif best_fmt:
            add_rec(
                "Low",
                "Social Media",
                f"Healthy {er:.2f}% engagement rate; '{best_fmt['Content Type']}' is your top-performing format.",
                f"Scale production of {best_fmt['Content Type']} content and repurpose top performers across Facebook & YouTube Shorts.",
                "Multiplies reach from proven creative formats",
                "Monthly total reach",
            )
    else:
        add_rec(
            "Medium",
            "Social Media",
            "No social media post metrics logged yet.",
            "Upload your last 10–15 Instagram/Facebook posts in Social Media Insights to discover your best format & posting cadence.",
            "Replaces guesswork with data-backed content planning",
            "Avg. Engagement Rate (%)",
        )

    # 5. Dashboard & Conversion Signals
    if metrics_summary.get("has_data"):
        avg_conv = float(metrics_summary.get("avg_conversion_rate", 0.0) or 0.0)
        if avg_conv < 2.5:
            add_rec(
                "High",
                "Leads & CRM",
                f"Website visitor-to-lead conversion rate is {avg_conv:.2f}% (below 3% target).",
                "Simplify your inquiry form, add WhatsApp quick-chat button, showcase customer testimonials, and state clear local offers.",
                "Converts existing traffic into more leads without extra ad spend",
                "Conversion Rate (target: 3%+)",
            )
    elif "Website visitors are not converting into leads" in challenges:
        add_rec(
            "High",
            "Leads & CRM",
            "Visitors are landing on your site without converting into customers.",
            "Add one clear call-to-action above the fold, visible trust badges/reviews, and fast mobile checkout/WhatsApp ordering.",
            "Immediate increase in lead capture",
            "Visitor-to-lead conversion (%)",
        )

    # 6. Lead CRM & Follow-up Hygiene
    if lead_summary.get("has_data"):
        overdue = int(lead_summary.get("overdue_count", 0) or 0)
        if overdue > 0:
            add_rec(
                "High",
                "Leads & CRM",
                f"{overdue} active customer lead(s) have overdue follow-up dates.",
                "Clear overdue follow-ups today via WhatsApp/call with a helpful offer or catalog link, and set reminders within 24h for new leads.",
                "Recovers warm buyers before they choose a competitor",
                "Overdue follow-ups (target: 0)",
            )
        conv_r = float(lead_summary.get("conversion_rate", 0.0) or 0.0)
        if conv_r < 20.0 and lead_summary.get("total_leads", 0) >= 5:
            add_rec(
                "Medium",
                "Leads & CRM",
                f"CRM lead conversion rate is {conv_r:.1f}%.",
                "Focus paid spend on your highest-converting lead source and introduce a 3-touch follow-up script (Day 1, Day 3, Day 7).",
                "Higher closed revenue per lead",
                "Lead-to-customer rate (%)",
            )
    elif "Slow lead follow-up or lost customer inquiries" in challenges:
        add_rec(
            "High",
            "Leads & CRM",
            "Inquiries are not yet systematically tracked with follow-up dates.",
            "Log every phone, Instagram DM, and website inquiry inside Lead Management CRM and contact new leads within 1 hour.",
            "Prevents warm leads from slipping away",
            "Response time & follow-up completion",
        )

    # 7. Budget Optimizer Signals
    if budget_summary.get("has_data"):
        overall_roas = float(budget_summary.get("overall_roas", 0.0) or 0.0)
        best_ch = budget_summary.get("best_roas_channel")
        if overall_roas > 0 and overall_roas < 2.0:
            add_rec(
                "High",
                "Budget & Paid Ads",
                f"Overall marketing ROAS is {overall_roas:.2f}x (below 2.5–3x target).",
                "Pause underperforming ad sets, tighten local audience targeting, and shift 20% of spend toward your best ROAS channel.",
                "Protects marketing cash flow and boosts return",
                "Overall ROAS (target: 3x+)",
            )
        elif best_ch and float(best_ch.get("roas", 0)) >= 3.0:
            add_rec(
                "Medium",
                "Budget & Paid Ads",
                f"{best_ch['platform']} is outperforming at {best_ch['roas']:.2f}x ROAS.",
                f"Test incrementally increasing {best_ch['platform']} budget by 15–20% next month while monitoring CPA.",
                "Scales profitable customer acquisition",
                f"{best_ch['platform']} CPA & ROAS",
            )
    else:
        starter = generate_starter_plan(monthly_budget if monthly_budget > 0 else 15000.0)
        split_text = ", ".join(f"{s['platform']} ({format_inr(s['amount'])})" for s in starter)
        add_rec(
            "Medium",
            "Budget & Paid Ads",
            "No monthly campaign budget allocation or ROI logs saved yet.",
            f"Start with a balanced allocation: {split_text} — track CPC, CPA, CTR, and ROAS monthly.",
            "Eliminates wasted ad spend",
            "Monthly ROAS & CPL",
        )

    # 8. Industry-specific playbook tactics
    playbook = INDUSTRY_PLAYBOOKS.get(industry, DEFAULT_PLAYBOOK)
    for tactic in playbook:
        add_rec(
            "Medium",
            tactic["pillar"],
            tactic["problem"],
            tactic["action"],
            tactic["impact"],
            tactic["metric"],
        )

    if "Need stronger customer trust & reviews" in challenges:
        add_rec(
            "Medium",
            "Content & Trust",
            "Trust signals are needed to boost first-time buyer confidence.",
            "Ask every converted customer for a short Google review and feature top testimonials on your homepage and Instagram Highlights.",
            "Increases both local SEO rankings and conversion rate",
            "Google reviews & conversion %",
        )

    if custom_note.strip():
        add_rec(
            "Low",
            "Custom Priority",
            "Owner-specified growth priority.",
            custom_note.strip(),
            "Aligned directly to your current business milestone",
            "Custom KPI review in 30 days",
        )

    # Sort High -> Medium -> Low
    rank = {"High": 0, "Medium": 1, "Low": 2}
    recs.sort(key=lambda r: rank.get(r["priority"], 3))

    high_recs = [r for r in recs if r["priority"] == "High"]
    med_recs = [r for r in recs if r["priority"] == "Medium"]

    roadmap = {
        "days_30": [
            f"Week 1: {high_recs[0]['action']}" if len(high_recs) >= 1 else "Week 1: Complete Business Profile and run baseline SEO audit.",
            f"Week 2: {high_recs[1]['action']}" if len(high_recs) >= 2 else "Week 2: Log last 3 months of metrics and traffic sources.",
            f"Week 3: {high_recs[2]['action']}" if len(high_recs) >= 3 else "Week 3: Publish 3 high-value Reels/posts and record engagement rates.",
            "Week 4: Review Lead CRM overdue follow-ups, update pipeline stages, and check CPL/ROAS.",
        ],
        "days_90": [
            f"Month 2 (Scale): {med_recs[0]['action']}" if len(med_recs) >= 1 else "Month 2 (Scale): Expand content around competitor keyword gaps.",
            f"Month 2 (Optimize): {med_recs[1]['action']}" if len(med_recs) >= 2 else "Month 2 (Optimize): Reallocate 15–20% budget to highest-ROAS channel.",
            "Month 3 (Compound): Re-run SEO audit for target 80+ score, double down on top social format, and generate full executive report.",
        ],
    }

    connected_modules = {
        "Business Profile": f"{profile_score}% complete",
        "Monthly Metrics": f"{len(monthly_metrics)} month(s)" if monthly_metrics else "Not logged",
        "SEO Intelligence": f"{latest_seo['seo_score']}/100" if latest_seo else "Not audited",
        "Competitors": f"{len(competitors)} tracked" if competitors else "None added",
        "Social Media": f"{len(social_posts)} post(s)" if social_posts else "None logged",
        "Lead CRM": f"{len(leads)} lead(s)" if leads else "None logged",
        "Budget Optimizer": f"{len(budget_items)} item(s)" if budget_items else "None logged",
    }

    loc_part = f" in {location}" if location else ""
    summary = (
        f"GrowthLens analyzed **{biz_name}** ({industry}{loc_part}) across all connected modules "
        f"and produced a Growth Readiness Score of **{growth_score}/100** with "
        f"**{len(high_recs)} high-priority** and **{len(med_recs)} medium-priority** actions."
    )

    return {
        "title": (title or f"{biz_name} — Growth Strategy").strip(),
        "growth_score": growth_score,
        "summary": summary,
        "signals": {
            "score_breakdown": score_breakdown,
            "connected_modules": connected_modules,
            "challenges": challenges,
            "custom_note": custom_note.strip(),
        },
        "recommendations": recs,
        "roadmap": roadmap,
    }


def strategy_to_markdown(strategy: dict[str, Any]) -> str:
    """Export a strategy report as clean downloadable Markdown."""
    lines = [
        f"# {strategy.get('title', 'GrowthLens Strategy')}",
        "",
        f"**Growth Readiness Score:** {strategy.get('growth_score', 0)}/100  ",
        f"**Summary:** {str(strategy.get('summary', '')).replace('**', '')}",
        "",
        "## Prioritized Recommendations",
        "",
    ]
    for idx, r in enumerate(strategy.get("recommendations", []), start=1):
        lines.extend(
            [
                f"### {idx}. [{r['priority']}] {r['pillar']}",
                f"- **Problem:** {r['problem']}",
                f"- **Action:** {r['action']}",
                f"- **Expected Impact:** {r['impact']}",
                f"- **Metric to Track:** {r['metric']}",
                "",
            ]
        )
    roadmap = strategy.get("roadmap", {}) or {}
    lines.append("## 30-Day Quick-Win Plan")
    lines.append("")
    for step in roadmap.get("days_30", []):
        lines.append(f"- [ ] {step}")
    lines.extend(["", "## 90-Day Growth Plan", ""])
    for step in roadmap.get("days_90", []):
        lines.append(f"- [ ] {step}")
    return "\n".join(lines) + "\n"


def strategy_to_csv_bytes(strategy: dict[str, Any]) -> bytes:
    """Export strategy recommendations to downloadable UTF-8 CSV bytes."""
    buf = io.StringIO()
    pd.DataFrame(strategy.get("recommendations", [])).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")
