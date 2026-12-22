"""Phase 5: Competitor Intelligence helpers (keywords, benchmarking, social CSV & insights)."""

from __future__ import annotations

import io
import re
from collections import Counter
from typing import Any

import pandas as pd

SOCIAL_PLATFORMS: list[str] = ["Instagram", "Facebook", "LinkedIn", "YouTube"]

STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "your", "our", "are",
        "was", "were", "will", "have", "has", "had", "not", "but", "you", "all",
        "can", "more", "out", "about", "into", "over", "after", "only", "new",
        "get", "now", "best", "top", "free", "here", "home", "page", "site",
        "shop", "buy", "online", "view", "read", "click", "learn", "contact",
        "http", "https", "www", "com", "org", "net", "in", "also", "been",
        "they", "their", "there", "what", "when", "where", "which", "who",
        "how", "why", "its", "just", "like", "very", "such", "than", "then",
        "them", "these", "those", "every", "each", "some", "any", "one", "two",
    }
)


def compute_engagement_rate(engagements: float | int, reach: float | int) -> float:
    """Compute engagement rate percentage: (Engagements / Reach) * 100."""
    if not reach or float(reach) <= 0:
        return 0.0
    return round((float(engagements) / float(reach)) * 100.0, 2)


def extract_top_keywords(text: str, max_keywords: int = 20) -> list[str]:
    """Extract normalized top keywords from text excluding common stopwords."""
    if not text:
        return []
    tokens = re.findall(r"[a-zA-Z]{3,}", text.lower())
    filtered = [t for t in tokens if t not in STOPWORDS]
    counts = Counter(filtered)
    return [word for word, _ in counts.most_common(max_keywords)]


def extract_audit_keywords(audit: dict[str, Any] | None, max_keywords: int = 20) -> list[str]:
    """Extract target SEO keywords from an audit's title, description, H1, and H2 tags."""
    if not audit:
        return []
    details = audit.get("details", {}) or {}
    parts = [
        str(audit.get("title", "")),
        str(audit.get("meta_description", "")),
        " ".join(str(h) for h in details.get("h1_list", []) or []),
        " ".join(str(h) for h in details.get("h2_list", []) or []),
    ]
    combined = " ".join(parts)
    return extract_top_keywords(combined, max_keywords=max_keywords)


def compute_keyword_gaps(
    business_keywords: list[str],
    competitors: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare your business keywords against competitors to find shared & gap keywords."""
    biz_set = {k.lower().strip() for k in business_keywords if str(k).strip()}
    kw_to_competitors: dict[str, list[str]] = {}

    for comp in competitors:
        comp_name = str(comp.get("name", "Competitor"))
        seen_for_comp: set[str] = set()
        for kw in comp.get("keywords", []) or []:
            k = str(kw).lower().strip()
            if not k or k in seen_for_comp:
                continue
            seen_for_comp.add(k)
            kw_to_competitors.setdefault(k, []).append(comp_name)

    shared: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []

    for kw, names in kw_to_competitors.items():
        entry = {
            "keyword": kw,
            "competitor_count": len(names),
            "competitors": ", ".join(names),
        }
        if kw in biz_set:
            shared.append(entry)
        else:
            gaps.append(entry)

    gaps.sort(key=lambda x: (-x["competitor_count"], x["keyword"]))
    shared.sort(key=lambda x: (-x["competitor_count"], x["keyword"]))

    return {
        "business_keywords": sorted(biz_set),
        "shared_keywords": shared,
        "gap_keywords": gaps,
    }


def build_comparison_rows(
    business: dict[str, Any],
    latest_biz_audit: dict[str, Any] | None,
    competitors: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Build unified side-by-side benchmark rows for Your Business + Competitors."""
    biz_details = (latest_biz_audit or {}).get("details", {}) or {}
    rows: list[dict[str, Any]] = [
        {
            "Name": f"{business.get('name', 'Your Business')} (You)",
            "Type": "Your Business",
            "Website": latest_biz_audit["url"] if latest_biz_audit else business.get("website_url", ""),
            "SEO Score": int(latest_biz_audit["seo_score"]) if latest_biz_audit else None,
            "Load Time (ms)": int(latest_biz_audit["load_time_ms"]) if latest_biz_audit else None,
            "Word Count": int(latest_biz_audit["word_count"]) if latest_biz_audit else None,
            "H1": int(latest_biz_audit["h1_count"]) if latest_biz_audit else None,
            "H2": int(latest_biz_audit["h2_count"]) if latest_biz_audit else None,
            "Missing Alt": int(latest_biz_audit["images_missing_alt"]) if latest_biz_audit else None,
            "HTTPS": "Yes" if (latest_biz_audit and biz_details.get("is_https")) else ("No" if latest_biz_audit else "—"),
            "Meta Desc": "Yes" if (latest_biz_audit and str(latest_biz_audit.get("meta_description", "")).strip()) else ("No" if latest_biz_audit else "—"),
            "Mobile Ready": "Yes" if (latest_biz_audit and latest_biz_audit.get("has_viewport")) else ("No" if latest_biz_audit else "—"),
            "Platform": "—",
            "Followers": None,
            "Engagement Rate (%)": None,
            "Posts/Week": None,
        }
    ]

    for comp in competitors:
        audited = comp.get("seo_score") is not None
        rows.append(
            {
                "Name": comp["name"],
                "Type": "Competitor",
                "Website": comp.get("website_url", ""),
                "SEO Score": int(comp["seo_score"]) if audited else None,
                "Load Time (ms)": int(comp["load_time_ms"]) if comp.get("load_time_ms") is not None else None,
                "Word Count": int(comp["word_count"]) if comp.get("word_count") is not None else None,
                "H1": int(comp["h1_count"]) if comp.get("h1_count") is not None else None,
                "H2": int(comp["h2_count"]) if comp.get("h2_count") is not None else None,
                "Missing Alt": int(comp["images_missing_alt"]) if comp.get("images_missing_alt") is not None else None,
                "HTTPS": "Yes" if (audited and comp.get("is_https")) else ("No" if audited else "—"),
                "Meta Desc": "Yes" if (audited and comp.get("has_meta_description")) else ("No" if audited else "—"),
                "Mobile Ready": "Yes" if (audited and comp.get("has_viewport")) else ("No" if audited else "—"),
                "Platform": comp.get("social_platform", "Instagram") if comp.get("followers", 0) or comp.get("engagement_rate", 0) else "—",
                "Followers": int(comp["followers"]) if int(comp.get("followers", 0) or 0) > 0 else None,
                "Engagement Rate (%)": float(comp["engagement_rate"]) if float(comp.get("engagement_rate", 0) or 0) > 0 else None,
                "Posts/Week": float(comp["posting_frequency_weekly"]) if float(comp.get("posting_frequency_weekly", 0) or 0) > 0 else None,
            }
        )
    return rows


def build_competitor_insights(
    business_audit: dict[str, Any] | None,
    competitors: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Generate concise data-driven takeaways comparing your site & social presence."""
    insights: list[dict[str, str]] = []
    audited_comps = [c for c in competitors if c.get("seo_score") is not None]

    if audited_comps:
        avg_seo = round(sum(int(c["seo_score"]) for c in audited_comps) / len(audited_comps), 1)
        top_seo = max(audited_comps, key=lambda c: int(c["seo_score"]))
        if business_audit:
            biz_score = int(business_audit["seo_score"])
            if biz_score >= int(top_seo["seo_score"]):
                insights.append(
                    {
                        "tone": "emerald",
                        "title": "SEO Leader",
                        "detail": f"Your SEO score ({biz_score}/100) leads or ties every audited competitor (avg {avg_seo}/100).",
                    }
                )
            else:
                diff = int(top_seo["seo_score"]) - biz_score
                insights.append(
                    {
                        "tone": "amber",
                        "title": "SEO Score Gap",
                        "detail": f"{top_seo['name']} leads at {top_seo['seo_score']}/100 — {diff} points ahead of your site ({biz_score}/100).",
                    }
                )
        else:
            insights.append(
                {
                    "tone": "sky",
                    "title": "Audit Your Own Website",
                    "detail": f"Competitor average SEO score is {avg_seo}/100 (leader: {top_seo['name']} at {top_seo['seo_score']}/100). Run an audit in SEO Intelligence to compare yourself!",
                }
            )

        # Content depth insight
        if business_audit:
            avg_words = round(sum(int(c.get("word_count") or 0) for c in audited_comps) / len(audited_comps))
            biz_words = int(business_audit.get("word_count") or 0)
            if avg_words > biz_words + 150:
                insights.append(
                    {
                        "tone": "amber",
                        "title": "Content Depth Opportunity",
                        "detail": f"Competitors average {avg_words:,} words vs your {biz_words:,} words. Expanding product details & FAQs can lift rankings.",
                    }
                )

        # Speed comparison
        timed = [c for c in audited_comps if (c.get("load_time_ms") or 0) > 0]
        if timed:
            fastest = min(timed, key=lambda c: int(c["load_time_ms"]))
            insights.append(
                {
                    "tone": "indigo",
                    "title": "Fastest Competitor",
                    "detail": f"{fastest['name']} loads in {int(fastest['load_time_ms']):,} ms — benchmark page speed against this target.",
                }
            )

    social_comps = [c for c in competitors if float(c.get("engagement_rate") or 0) > 0 or int(c.get("followers") or 0) > 0]
    if social_comps:
        best_eng = max(social_comps, key=lambda c: float(c.get("engagement_rate") or 0))
        if float(best_eng.get("engagement_rate") or 0) > 0:
            insights.append(
                {
                    "tone": "sky",
                    "title": "Social Engagement Benchmark",
                    "detail": f"{best_eng['name']} achieves {float(best_eng['engagement_rate']):.2f}% engagement on {best_eng.get('social_platform', 'Instagram')} ({int(best_eng.get('followers') or 0):,} followers).",
                }
            )

    return insights


def parse_competitor_social_csv(file_bytes: bytes | str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse & validate uploaded competitor social metrics CSV."""
    errors: list[str] = []
    try:
        df = pd.read_csv(io.BytesIO(file_bytes) if isinstance(file_bytes, bytes) else io.StringIO(file_bytes))
    except Exception as exc:
        return [], [f"Could not read CSV file: {exc}"]

    if df.empty:
        return [], ["CSV file is empty."]

    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    required = ("name", "followers", "avg_reach", "avg_engagements")
    missing = [c for c in required if c not in df.columns]
    if missing:
        return [], [
            f"Missing required column(s): {', '.join(missing)}. "
            "Expected: name, platform, followers, avg_reach, avg_engagements, posting_frequency_weekly."
        ]

    valid: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        line_no = idx + 2
        raw_name = row.get("name")
        name = "" if pd.isna(raw_name) else str(raw_name).strip()
        if not name:
            errors.append(f"Row {line_no}: Competitor name is required.")
            continue

        def _nonneg(col: str, as_int: bool = True) -> int | float | None:
            if col not in df.columns or pd.isna(row.get(col)):
                return 0 if as_int else 0.0
            raw = str(row.get(col)).replace(",", "").strip()
            if raw == "":
                return 0 if as_int else 0.0
            try:
                val = float(raw)
                if val < 0:
                    return None
                return int(round(val)) if as_int else round(val, 1)
            except ValueError:
                return None

        followers = _nonneg("followers", True)
        avg_reach = _nonneg("avg_reach", True)
        avg_eng = _nonneg("avg_engagements", True)
        posts_pw = _nonneg("posting_frequency_weekly", False)

        if any(v is None for v in (followers, avg_reach, avg_eng, posts_pw)):
            errors.append(f"Row {line_no} ({name}): Numeric metrics must be non-negative.")
            continue

        platform = str(row.get("platform", "Instagram")).strip() if "platform" in df.columns and not pd.isna(row.get("platform")) else "Instagram"
        website = str(row.get("website_url", "")).strip() if "website_url" in df.columns and not pd.isna(row.get("website_url")) else ""

        valid.append(
            {
                "name": name,
                "website_url": website,
                "social_platform": platform or "Instagram",
                "followers": followers,
                "avg_reach": avg_reach,
                "avg_engagements": avg_eng,
                "engagement_rate": compute_engagement_rate(avg_eng, avg_reach),
                "posting_frequency_weekly": posts_pw,
            }
        )
    return valid, errors


def generate_social_comparison_template_csv() -> str:
    """Downloadable sample CSV template for competitor social benchmarks."""
    return (
        "name,website_url,platform,followers,avg_reach,avg_engagements,posting_frequency_weekly\n"
        "Competitor A,https://competitora.example,Instagram,14500,8200,520,5\n"
        "Competitor B,https://competitorb.example,Instagram,9800,6400,390,3\n"
    )


def rows_to_csv_bytes(rows: list[dict[str, Any]]) -> bytes:
    """Serialize any list of dicts into downloadable UTF-8 CSV bytes."""
    buf = io.StringIO()
    pd.DataFrame(rows).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")
