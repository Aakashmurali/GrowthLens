"""Phase 10: Branded Executive PDF (ReportLab) and CSV/ZIP Bundle Report Generator."""

from __future__ import annotations

import io
import zipfile
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from utils.budget_utils import compute_budget_summary, enrich_budget_row
from utils.competitor_intel import build_comparison_rows, compute_keyword_gaps, extract_audit_keywords
from utils.lead_utils import compute_lead_summary, compute_source_breakdown
from utils.metrics import compute_dashboard_summary, format_month_label
from utils.social_analytics import compute_platform_breakdown, compute_social_summary
from utils.strategy_engine import generate_growth_strategy
from utils.validators import compute_profile_completeness, format_inr

# Palette matching GrowthLens hybrid UI
C_NAVY = colors.HexColor("#0F172A")
C_INDIGO = colors.HexColor("#4F46E5")
C_INDIGO_SOFT = colors.HexColor("#EEF2FF")
C_EMERALD = colors.HexColor("#10B981")
C_SLATE = colors.HexColor("#475569")
C_MUTED = colors.HexColor("#64748B")
C_BORDER = colors.HexColor("#E2E8F0")
C_ROW_ALT = colors.HexColor("#F8FAFC")
C_WHITE = colors.white

ALL_SECTIONS: list[tuple[str, str]] = [
    ("overview", "Business Overview & Profile"),
    ("metrics", "Monthly Performance & Traffic"),
    ("seo", "Website & SEO Intelligence"),
    ("competitors", "Competitor Comparison"),
    ("social", "Social Media Insights"),
    ("leads", "Lead Management CRM"),
    ("budget", "Marketing Budget & ROI"),
    ("strategy", "Growth Recommendations & Roadmap"),
]


def _pdf_inr(amount: float | int | None) -> str:
    """Format currency for ReportLab built-in Helvetica (avoids missing ₹ glyph box)."""
    return format_inr(amount).replace("₹", "Rs. ")


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    """XML-safe Paragraph helper preventing special characters (&, <, >) from breaking PDF."""
    return Paragraph(escape(str(text if text is not None else "")), style)


def _styled_table(
    rows: list[list[Any]],
    col_widths: list[float] | None = None,
    header_bg: colors.Color = C_NAVY,
    font_size: float = 8.2,
) -> Table:
    """Create a polished executive table with header styling and zebra striping."""
    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    style_cmds: list[tuple] = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), C_WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), font_size),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), font_size - 0.3),
        ("TEXTCOLOR", (0, 1), (-1, -1), C_NAVY),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.4, C_BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_WHITE, C_ROW_ALT]),
    ]
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def _draw_footer(canvas, doc) -> None:
    """Draw consistent subtle footer and page number on every PDF page."""
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(C_BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(16 * mm, 13 * mm, width - 16 * mm, 13 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(C_MUTED)
    canvas.drawString(16 * mm, 8.5 * mm, "GrowthLens  |  Business Growth & Digital Marketing Intelligence Platform")
    canvas.drawRightString(width - 16 * mm, 8.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(
    business: dict[str, Any],
    monthly_metrics: list[dict[str, Any]],
    traffic_sources: list[dict[str, Any]],
    seo_audits: list[dict[str, Any]],
    competitors: list[dict[str, Any]],
    social_posts: list[dict[str, Any]],
    leads: list[dict[str, Any]],
    budget_items: list[dict[str, Any]],
    strategies: list[dict[str, Any]],
    include_sections: list[str] | None = None,
) -> bytes:
    """Generate a branded executive GrowthLens PDF report as raw bytes."""
    selected = set(include_sections if include_sections is not None else [k for k, _ in ALL_SECTIONS])
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=15 * mm,
        bottomMargin=18 * mm,
        title=f"GrowthLens Report - {business.get('name', 'Business')}",
        author="GrowthLens",
    )

    base = getSampleStyleSheet()
    s_kicker = ParagraphStyle("GLKicker", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.5, textColor=colors.HexColor("#C7D2FE"), leading=10)
    s_title = ParagraphStyle("GLTitle", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=18, textColor=C_WHITE, leading=22, spaceAfter=3)
    s_hero_sub = ParagraphStyle("GLHeroSub", parent=base["Normal"], fontName="Helvetica", fontSize=9.2, textColor=colors.HexColor("#CBD5E1"), leading=13)
    s_h2 = ParagraphStyle("GLH2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=C_NAVY, spaceBefore=12, spaceAfter=5)
    s_body = ParagraphStyle("GLBody", parent=base["Normal"], fontName="Helvetica", fontSize=8.8, textColor=C_SLATE, leading=12.5, spaceAfter=4)
    s_cell = ParagraphStyle("GLCell", parent=base["Normal"], fontName="Helvetica", fontSize=7.8, textColor=C_NAVY, leading=10)
    s_small = ParagraphStyle("GLSmall", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=8, textColor=C_MUTED, spaceAfter=6)

    content_width = A4[0] - 32 * mm
    generated_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    biz_name = str(business.get("name", "Business"))

    story: list[Any] = []

    # Branded Header Banner
    banner_rows = [[
        [
            _p("GROWTHLENS  |  EXECUTIVE GROWTH REPORT", s_kicker),
            _p(biz_name, s_title),
            _p(
                f"{business.get('industry', '')}  |  {business.get('location', '')}  |  Generated {generated_ts}",
                s_hero_sub,
            ),
        ]
    ]]
    banner = Table(banner_rows, colWidths=[content_width])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("LINEBELOW", (0, 0), (-1, -1), 3, C_INDIGO),
    ]))
    story.append(banner)
    story.append(Spacer(1, 10))

    # Resolve strategy snapshot for header score & section 8
    latest_strategy = strategies[0] if strategies else generate_growth_strategy(
        business, monthly_metrics, seo_audits, competitors, social_posts, leads, budget_items
    )

    # 1. Business Overview
    if "overview" in selected:
        score, completed, missing = compute_profile_completeness(business)
        story.append(_p("1. Business Overview & Profile Summary", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        overview_rows = [
            ["Field", "Details", "Field", "Details"],
            ["Business Name", _p(biz_name, s_cell), "Industry", _p(business.get("industry", "—"), s_cell)],
            ["Location", _p(business.get("location", "—"), s_cell), "Monthly Budget", _pdf_inr(business.get("monthly_budget", 0))],
            ["Website", _p(business.get("website_url") or "Not added", s_cell), "Target Audience", _p(business.get("target_audience") or "Not added", s_cell)],
            ["Primary Goal", _p(business.get("primary_goal") or "Not set", s_cell), "Profile Readiness", f"{score}% ({len(completed)}/10 fields)"],
            ["Growth Score", f"{latest_strategy.get('growth_score', 0)}/100", "Instagram", _p(f"@{business['instagram_handle']}" if business.get("instagram_handle") else "Not added", s_cell)],
        ]
        story.append(_styled_table(overview_rows, col_widths=[content_width * 0.19, content_width * 0.31, content_width * 0.19, content_width * 0.31]))
        if missing:
            story.append(Spacer(1, 4))
            story.append(_p(f"Missing optional profile fields: {', '.join(missing)}", s_small))

    # 2. Monthly Performance & Traffic
    if "metrics" in selected:
        story.append(_p("2. Monthly Performance & Traffic Summary", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        ms = compute_dashboard_summary(monthly_metrics)
        if not ms["has_data"]:
            story.append(_p("No monthly marketing metrics logged yet.", s_small))
        else:
            kpi_rows = [
                ["Months Logged", "Total Visitors", "Total Leads", "Avg. Conv. Rate", "Total Revenue", "Overall ROAS"],
                [
                    str(ms["months_count"]),
                    f"{ms['total_visitors']:,}",
                    f"{ms['total_leads']:,}",
                    f"{ms['avg_conversion_rate']:.2f}%",
                    _pdf_inr(ms["total_revenue"]),
                    f"{ms['overall_roas']:.2f}x" if ms["total_spend"] > 0 else "—",
                ],
            ]
            story.append(_styled_table(kpi_rows, col_widths=[content_width / 6] * 6, header_bg=C_INDIGO))
            story.append(Spacer(1, 6))
            m_rows = [["Month", "Visitors", "Leads", "Conversions", "Spend", "Revenue"]]
            for r in monthly_metrics[-6:]:
                m_rows.append([
                    format_month_label(r["month"]),
                    f"{int(r['visitors']):,}",
                    f"{int(r['leads']):,}",
                    f"{int(r['conversions']):,}",
                    _pdf_inr(r["marketing_spend"]),
                    _pdf_inr(r["revenue"]),
                ])
            story.append(_styled_table(m_rows, col_widths=[content_width * 0.18, content_width * 0.16, content_width * 0.14, content_width * 0.16, content_width * 0.18, content_width * 0.18]))
            if traffic_sources:
                story.append(Spacer(1, 4))
                tf_df = pd.DataFrame(traffic_sources).groupby("source_name", as_index=False)["visitors"].sum().sort_values("visitors", ascending=False).head(5)
                tf_str = ", ".join(f"{r['source_name']} ({int(r['visitors']):,})" for _, r in tf_df.iterrows())
                story.append(_p(f"Top traffic sources: {tf_str}", s_small))

    # 3. Website & SEO Intelligence
    if "seo" in selected:
        story.append(_p("3. Website & SEO Intelligence", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        if not seo_audits:
            story.append(_p("No SEO audits have been run yet.", s_small))
        else:
            latest = seo_audits[0]
            seo_rows = [
                ["Audited URL", "SEO Score", "Load Time", "H1 / H2", "Missing Alt", "Broken Links"],
                [
                    _p(latest["url"], s_cell),
                    f"{int(latest['seo_score'])}/100",
                    f"{int(latest['load_time_ms']):,} ms",
                    f"{int(latest['h1_count'])} / {int(latest['h2_count'])}",
                    f"{int(latest['images_missing_alt'])}/{int(latest['images_total'])}",
                    str(int(latest["broken_links_count"])),
                ],
            ]
            story.append(_styled_table(seo_rows, col_widths=[content_width * 0.34, content_width * 0.13, content_width * 0.14, content_width * 0.12, content_width * 0.14, content_width * 0.13], header_bg=C_INDIGO))
            fixes = [i for i in latest.get("issues", []) if i.get("severity") in ("Critical", "Warning")][:6]
            if fixes:
                story.append(Spacer(1, 5))
                fix_rows = [["Severity", "Category", "Problem", "Suggested Fix"]]
                for f in fixes:
                    fix_rows.append([
                        f.get("severity", ""),
                        _p(f.get("category", ""), s_cell),
                        _p(f.get("problem", ""), s_cell),
                        _p(f.get("suggestion", ""), s_cell),
                    ])
                story.append(_styled_table(fix_rows, col_widths=[content_width * 0.12, content_width * 0.16, content_width * 0.34, content_width * 0.38]))

    # 4. Competitor Comparison
    if "competitors" in selected:
        story.append(_p("4. Competitor Intelligence", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        if not competitors:
            story.append(_p("No competitors added yet.", s_small))
        else:
            latest_seo = seo_audits[0] if seo_audits else None
            comp_matrix = build_comparison_rows(business, latest_seo, competitors)
            c_rows = [["Name", "SEO Score", "Words", "Load (ms)", "Followers", "Eng. Rate"]]
            for r in comp_matrix:
                c_rows.append([
                    _p(r["Name"], s_cell),
                    f"{r['SEO Score']}/100" if r["SEO Score"] is not None else "—",
                    f"{r['Word Count']:,}" if r["Word Count"] is not None else "—",
                    f"{r['Load Time (ms)']:,}" if r["Load Time (ms)"] is not None else "—",
                    f"{r['Followers']:,}" if r["Followers"] is not None else "—",
                    f"{r['Engagement Rate (%)']:.2f}%" if r["Engagement Rate (%)"] is not None else "—",
                ])
            story.append(_styled_table(c_rows, col_widths=[content_width * 0.30, content_width * 0.14, content_width * 0.14, content_width * 0.14, content_width * 0.14, content_width * 0.14]))
            gaps = compute_keyword_gaps(extract_audit_keywords(latest_seo), competitors)["gap_keywords"][:8]
            if gaps:
                story.append(Spacer(1, 4))
                story.append(_p("Top keyword opportunities: " + ", ".join(g["keyword"] for g in gaps), s_small))

    # 5. Social Media Insights
    if "social" in selected:
        story.append(_p("5. Social Media Insights", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        soc = compute_social_summary(social_posts)
        if not soc["has_data"]:
            story.append(_p("No social media posts logged yet.", s_small))
        else:
            plat_rows = compute_platform_breakdown(social_posts)
            s_rows = [["Platform", "Posts", "Latest Followers", "Total Reach", "Engagements", "Eng. Rate"]]
            for r in plat_rows:
                s_rows.append([
                    r["Platform"],
                    str(r["Posts"]),
                    f"{r['Latest Followers']:,}",
                    f"{r['Total Reach']:,}",
                    f"{r['Total Engagements']:,}",
                    f"{r['Engagement Rate (%)']:.2f}%",
                ])
            story.append(_styled_table(s_rows, col_widths=[content_width * 0.22, content_width * 0.11, content_width * 0.18, content_width * 0.17, content_width * 0.17, content_width * 0.15]))
            best_t = soc.get("best_content_type")
            if best_t:
                story.append(Spacer(1, 4))
                story.append(_p(f"Best performing content format: {best_t['Content Type']} ({best_t['Avg. Engagement Rate (%)']:.2f}% avg engagement rate).", s_small))

    # 6. Lead Management CRM
    if "leads" in selected:
        story.append(_p("6. Lead Management CRM", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        ls = compute_lead_summary(leads)
        if not ls["has_data"]:
            story.append(_p("No customer leads logged yet.", s_small))
        else:
            lk = [
                ["Total Leads", "Converted", "Conv. Rate", "Active Pipeline", "Won Value", "Overdue"],
                [
                    str(ls["total_leads"]),
                    str(ls["converted_count"]),
                    f"{ls['conversion_rate']:.1f}%",
                    _pdf_inr(ls["pipeline_value"]),
                    _pdf_inr(ls["converted_value"]),
                    str(ls["overdue_count"]),
                ],
            ]
            story.append(_styled_table(lk, col_widths=[content_width / 6] * 6, header_bg=C_INDIGO))
            src_rows = compute_source_breakdown(leads)[:6]
            if src_rows:
                story.append(Spacer(1, 5))
                sr_tbl = [["Lead Source", "Leads", "Converted", "Conv. Rate", "Total Value"]]
                for r in src_rows:
                    sr_tbl.append([
                        _p(r["Source"], s_cell),
                        str(r["Total Leads"]),
                        str(r["Converted"]),
                        f"{r['Conversion Rate (%)']:.1f}%",
                        _pdf_inr(r["Value"]),
                    ])
                story.append(_styled_table(sr_tbl, col_widths=[content_width * 0.34, content_width * 0.14, content_width * 0.14, content_width * 0.16, content_width * 0.22]))

    # 7. Marketing Budget & ROI
    if "budget" in selected:
        story.append(_p("7. Marketing Budget & ROI", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        bs = compute_budget_summary(budget_items, target_budget=float(business.get("monthly_budget", 0) or 0))
        if not bs["has_data"]:
            story.append(_p("No campaign budgets logged yet.", s_small))
        else:
            bk = [
                ["Planned", "Actual Spend", "Revenue", "Avg. CPC", "Avg. CPA", "Overall ROAS"],
                [
                    _pdf_inr(bs["total_planned"]),
                    _pdf_inr(bs["total_spend"]),
                    _pdf_inr(bs["total_revenue"]),
                    _pdf_inr(bs["overall_cpc"]) if bs["total_clicks"] > 0 else "—",
                    _pdf_inr(bs["overall_cpa"]) if bs["total_conversions"] > 0 else "—",
                    f"{bs['overall_roas']:.2f}x" if bs["total_spend"] > 0 else "—",
                ],
            ]
            story.append(_styled_table(bk, col_widths=[content_width / 6] * 6, header_bg=C_INDIGO))
            story.append(Spacer(1, 5))
            pr_tbl = [["Platform", "Planned", "Spent", "Clicks", "CTR", "Conv.", "ROAS"]]
            for r in bs["platform_rows"]:
                pr_tbl.append([
                    _p(r["platform"], s_cell),
                    _pdf_inr(r["planned_budget"]),
                    _pdf_inr(r["actual_spend"]),
                    f"{int(r['clicks']):,}",
                    f"{r['ctr']:.2f}%",
                    str(int(r["conversions"])),
                    f"{r['roas']:.2f}x" if r["actual_spend"] > 0 else "—",
                ])
            story.append(_styled_table(pr_tbl, col_widths=[content_width * 0.24, content_width * 0.15, content_width * 0.15, content_width * 0.11, content_width * 0.11, content_width * 0.10, content_width * 0.14]))

    # 8. Growth Recommendations & 30/90-Day Roadmap
    if "strategy" in selected:
        story.append(_p("8. Growth Strategy & Action Roadmap", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.6, color=C_BORDER, spaceAfter=6))
        clean_summary = str(latest_strategy.get("summary", "")).replace("**", "")
        story.append(_p(clean_summary, s_body))
        recs = latest_strategy.get("recommendations", [])[:8]
        if recs:
            rec_rows = [["Priority", "Pillar", "Recommended Action", "Metric"]]
            for r in recs:
                rec_rows.append([
                    r.get("priority", ""),
                    _p(r.get("pillar", ""), s_cell),
                    _p(r.get("action", ""), s_cell),
                    _p(r.get("metric", ""), s_cell),
                ])
            story.append(_styled_table(rec_rows, col_widths=[content_width * 0.11, content_width * 0.17, content_width * 0.50, content_width * 0.22]))
        roadmap = latest_strategy.get("roadmap", {}) or {}
        if roadmap.get("days_30"):
            story.append(Spacer(1, 6))
            story.append(_p("30-Day Quick-Win Checklist", ParagraphStyle("GLSub", parent=s_body, fontName="Helvetica-Bold", textColor=C_NAVY)))
            for step in roadmap["days_30"]:
                story.append(_p(f"- {step}", s_body))
        if roadmap.get("days_90"):
            story.append(Spacer(1, 4))
            story.append(_p("90-Day Growth Roadmap", ParagraphStyle("GLSub2", parent=s_body, fontName="Helvetica-Bold", textColor=C_NAVY)))
            for step in roadmap["days_90"]:
                story.append(_p(f"- {step}", s_body))

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return buf.getvalue()


def _df_to_csv_bytes(rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    pd.DataFrame(rows).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def build_csv_bundle_zip(
    business: dict[str, Any],
    monthly_metrics: list[dict[str, Any]],
    traffic_sources: list[dict[str, Any]],
    seo_audits: list[dict[str, Any]],
    competitors: list[dict[str, Any]],
    social_posts: list[dict[str, Any]],
    leads: list[dict[str, Any]],
    budget_items: list[dict[str, Any]],
    strategies: list[dict[str, Any]],
) -> bytes:
    """Package all business datasets into a single downloadable ZIP archive of CSVs."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("business_profile.csv", _df_to_csv_bytes([business]))
        included_files = ["business_profile.csv"]

        if monthly_metrics:
            zf.writestr("monthly_metrics.csv", _df_to_csv_bytes(monthly_metrics))
            included_files.append("monthly_metrics.csv")
        if traffic_sources:
            zf.writestr("traffic_sources.csv", _df_to_csv_bytes(traffic_sources))
            included_files.append("traffic_sources.csv")
        if seo_audits:
            slim_seo = [{k: v for k, v in a.items() if k not in ("issues_json", "details_json", "issues", "details")} for a in seo_audits]
            zf.writestr("seo_audits.csv", _df_to_csv_bytes(slim_seo))
            included_files.append("seo_audits.csv")
        if competitors:
            slim_comp = [{k: v for k, v in c.items() if k not in ("keywords_json", "keywords")} for c in competitors]
            zf.writestr("competitors.csv", _df_to_csv_bytes(slim_comp))
            included_files.append("competitors.csv")
        if social_posts:
            zf.writestr("social_posts.csv", _df_to_csv_bytes(social_posts))
            included_files.append("social_posts.csv")
        if leads:
            zf.writestr("leads.csv", _df_to_csv_bytes(leads))
            included_files.append("leads.csv")
        if budget_items:
            zf.writestr("budget_items.csv", _df_to_csv_bytes([enrich_budget_row(b) for b in budget_items]))
            included_files.append("budget_items.csv")
        if strategies and strategies[0].get("recommendations"):
            zf.writestr("latest_strategy_actions.csv", _df_to_csv_bytes(strategies[0]["recommendations"]))
            included_files.append("latest_strategy_actions.csv")

        readme = (
            f"GrowthLens Data Export Bundle\n"
            f"Business: {business.get('name', '')}\n"
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n\n"
            f"Files included:\n" + "\n".join(f"- {f}" for f in included_files) + "\n"
        )
        zf.writestr("README.txt", readme)

    return buf.getvalue()
