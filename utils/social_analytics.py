"""Phase 6: Social Media Insights analytics, validation, and CSV helpers."""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any

import pandas as pd

SOCIAL_PLATFORMS: list[str] = ["Instagram", "Facebook", "LinkedIn", "YouTube"]

CONTENT_TYPES: list[str] = [
    "Reel",
    "Carousel",
    "Static Post",
    "Story",
    "Video",
    "Short",
    "Text Post",
    "Other",
]

REQUIRED_SOCIAL_CSV_COLUMNS = ("platform", "post_date", "reach", "likes", "comments", "shares")


def compute_social_engagements(likes: int, comments: int, shares: int) -> int:
    """Total engagements = likes + comments + shares."""
    return max(0, int(likes or 0)) + max(0, int(comments or 0)) + max(0, int(shares or 0))


def compute_social_engagement_rate(engagements: int, reach: int) -> float:
    """Engagement rate (%) = (Engagements / Reach) * 100."""
    if not reach or int(reach) <= 0:
        return 0.0
    return round((float(engagements) / float(reach)) * 100.0, 2)


def validate_date_str(date_str: str) -> bool:
    """Return True if date matches strict YYYY-MM-DD format."""
    cleaned = str(date_str).strip()
    try:
        datetime.strptime(cleaned, "%Y-%m-%d")
        return len(cleaned) == 10
    except ValueError:
        return False


def validate_social_post(data: dict[str, Any]) -> list[str]:
    """Validate a single manual social media post entry."""
    errors: list[str] = []
    if not str(data.get("platform", "")).strip():
        errors.append("Please select a social media platform.")
    if not validate_date_str(str(data.get("post_date", ""))):
        errors.append("Post date must use YYYY-MM-DD format (example: 2026-12-20).")
    for field, label in (
        ("followers", "Followers"),
        ("reach", "Reach"),
        ("impressions", "Impressions"),
        ("likes", "Likes"),
        ("comments", "Comments"),
        ("shares", "Shares"),
    ):
        val = data.get(field, 0)
        try:
            if float(val) < 0:
                errors.append(f"{label} cannot be negative.")
        except (TypeError, ValueError):
            errors.append(f"{label} must be a valid number.")
    return errors


def compute_social_summary(posts: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute aggregate KPIs, best platform, best content type & top posts."""
    if not posts:
        return {
            "has_data": False,
            "post_count": 0,
            "latest_followers": 0,
            "total_reach": 0,
            "total_impressions": 0,
            "total_engagements": 0,
            "avg_engagement_rate": 0.0,
            "best_platform": None,
            "best_content_type": None,
            "top_posts": [],
        }

    total_reach = sum(int(p.get("reach", 0) or 0) for p in posts)
    total_impressions = sum(int(p.get("impressions", 0) or 0) for p in posts)
    total_engagements = sum(
        compute_social_engagements(p.get("likes", 0), p.get("comments", 0), p.get("shares", 0))
        for p in posts
    )
    avg_eng_rate = compute_social_engagement_rate(total_engagements, total_reach)

    # Sum latest follower snapshot per distinct platform
    latest_by_platform: dict[str, int] = {}
    for p in sorted(posts, key=lambda x: (str(x.get("post_date", "")), int(x.get("id", 0) or 0))):
        plat = str(p.get("platform", ""))
        fol = int(p.get("followers", 0) or 0)
        if fol > 0:
            latest_by_platform[plat] = fol
    latest_followers = sum(latest_by_platform.values())

    plat_rows = compute_platform_breakdown(posts)
    best_platform = max(plat_rows, key=lambda r: r["Engagement Rate (%)"]) if plat_rows else None

    type_rows = compute_content_type_breakdown(posts)
    best_content_type = max(type_rows, key=lambda r: r["Avg. Engagement Rate (%)"]) if type_rows else None

    top_posts = sorted(
        posts,
        key=lambda p: (float(p.get("engagement_rate", 0.0) or 0.0), int(p.get("reach", 0) or 0)),
        reverse=True,
    )[:5]

    return {
        "has_data": True,
        "post_count": len(posts),
        "latest_followers": latest_followers,
        "total_reach": total_reach,
        "total_impressions": total_impressions,
        "total_engagements": total_engagements,
        "avg_engagement_rate": avg_eng_rate,
        "best_platform": best_platform,
        "best_content_type": best_content_type,
        "top_posts": top_posts,
    }


def compute_platform_breakdown(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate social metrics grouped by platform."""
    if not posts:
        return []
    by_plat: dict[str, list[dict[str, Any]]] = {}
    for p in posts:
        plat = str(p.get("platform", "Instagram"))
        by_plat.setdefault(plat, []).append(p)

    rows: list[dict[str, Any]] = []
    for plat, items in by_plat.items():
        reach = sum(int(i.get("reach", 0) or 0) for i in items)
        impr = sum(int(i.get("impressions", 0) or 0) for i in items)
        eng = sum(compute_social_engagements(i.get("likes", 0), i.get("comments", 0), i.get("shares", 0)) for i in items)
        latest_fol = max(
            (i for i in items if int(i.get("followers", 0) or 0) > 0),
            key=lambda x: (str(x.get("post_date", "")), int(x.get("id", 0) or 0)),
            default={},
        ).get("followers", 0)
        rows.append(
            {
                "Platform": plat,
                "Posts": len(items),
                "Latest Followers": int(latest_fol or 0),
                "Total Reach": reach,
                "Total Impressions": impr,
                "Total Engagements": eng,
                "Engagement Rate (%)": compute_social_engagement_rate(eng, reach),
            }
        )
    rows.sort(key=lambda r: -r["Total Reach"])
    return rows


def compute_content_type_breakdown(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate average reach & engagement rate grouped by content type."""
    if not posts:
        return []
    by_type: dict[str, list[dict[str, Any]]] = {}
    for p in posts:
        ctype = str(p.get("content_type", "Static Post") or "Static Post")
        by_type.setdefault(ctype, []).append(p)

    rows: list[dict[str, Any]] = []
    for ctype, items in by_type.items():
        reach = sum(int(i.get("reach", 0) or 0) for i in items)
        eng = sum(compute_social_engagements(i.get("likes", 0), i.get("comments", 0), i.get("shares", 0)) for i in items)
        rows.append(
            {
                "Content Type": ctype,
                "Posts": len(items),
                "Avg. Reach": round(reach / len(items)),
                "Avg. Engagement Rate (%)": compute_social_engagement_rate(eng, reach),
            }
        )
    rows.sort(key=lambda r: -r["Avg. Engagement Rate (%)"])
    return rows


def parse_social_csv(file_bytes: bytes | str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse and validate a CSV of social media post metrics."""
    errors: list[str] = []
    try:
        df = pd.read_csv(io.BytesIO(file_bytes) if isinstance(file_bytes, bytes) else io.StringIO(file_bytes))
    except Exception as exc:
        return [], [f"Could not read CSV file: {exc}"]

    if df.empty:
        return [], ["CSV file contains no rows."]

    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = [c for c in REQUIRED_SOCIAL_CSV_COLUMNS if c not in df.columns]
    if missing:
        return [], [
            f"Missing required column(s): {', '.join(missing)}. "
            "Required: platform, post_date, reach, likes, comments, shares. "
            "Optional: post_title, content_type, followers, impressions, notes."
        ]

    valid: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        line_no = idx + 2
        raw_plat = row.get("platform")
        platform = "" if pd.isna(raw_plat) else str(raw_plat).strip()
        if not platform:
            errors.append(f"Row {line_no}: Platform is required.")
            continue

        raw_date = row.get("post_date")
        post_date = "" if pd.isna(raw_date) else str(raw_date).strip()
        if not validate_date_str(post_date):
            errors.append(f"Row {line_no} ({platform}): Invalid post_date '{post_date}' (expected YYYY-MM-DD).")
            continue

        def _nonneg_int(col: str) -> int | None:
            if col not in df.columns or pd.isna(row.get(col)):
                return 0
            raw = str(row.get(col)).replace(",", "").strip()
            if raw == "":
                return 0
            try:
                val = float(raw)
                if val < 0:
                    return None
                return int(round(val))
            except ValueError:
                return None

        followers = _nonneg_int("followers")
        reach = _nonneg_int("reach")
        impressions = _nonneg_int("impressions")
        likes = _nonneg_int("likes")
        comments = _nonneg_int("comments")
        shares = _nonneg_int("shares")

        if any(v is None for v in (followers, reach, impressions, likes, comments, shares)):
            errors.append(f"Row {line_no} ({platform} {post_date}): Numeric metrics must be non-negative.")
            continue

        raw_title = row.get("post_title") if "post_title" in df.columns else None
        raw_type = row.get("content_type") if "content_type" in df.columns else None
        raw_notes = row.get("notes") if "notes" in df.columns else None

        eng = compute_social_engagements(likes, comments, shares)
        valid.append(
            {
                "platform": platform,
                "post_date": post_date,
                "post_title": "" if (raw_title is None or pd.isna(raw_title)) else str(raw_title).strip(),
                "content_type": "Static Post" if (raw_type is None or pd.isna(raw_type) or not str(raw_type).strip()) else str(raw_type).strip(),
                "followers": followers,
                "reach": reach,
                "impressions": impressions,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "engagement_rate": compute_social_engagement_rate(eng, reach),
                "notes": "" if (raw_notes is None or pd.isna(raw_notes)) else str(raw_notes).strip(),
            }
        )
    return valid, errors


def generate_social_csv_template() -> str:
    """Downloadable CSV template matching the GrowthLens social media schema."""
    return (
        "platform,post_date,post_title,content_type,followers,reach,impressions,likes,comments,shares,notes\n"
        "Instagram,2026-12-05,Festive Silk Saree Reel,Reel,4200,10000,14500,640,95,65,Trending audio used\n"
        "Facebook,2026-12-10,Weekend Clearance Offer,Static Post,3100,4800,6200,180,32,24,Boosted locally\n"
        "YouTube,2026-12-15,Styling Tips Short,Short,850,6200,8900,390,41,29,Strong watch time\n"
        "LinkedIn,2026-12-18,Store Anniversary Story,Text Post,620,2100,3000,120,18,12,Founder story\n"
    )


def social_posts_to_csv_bytes(posts: list[dict[str, Any]]) -> bytes:
    """Serialize saved social posts into downloadable UTF-8 CSV bytes."""
    buf = io.StringIO()
    pd.DataFrame(posts).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")
