"""SQLite database layer for GrowthLens (Phase 2: Business Profile Persistence)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from utils.validators import normalize_url

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "growthlens.db"


def get_connection(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with row_factory returning sqlite3.Row."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Initialize database schema if tables do not yet exist. Starts empty by design."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS businesses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                industry TEXT NOT NULL,
                location TEXT NOT NULL,
                website_url TEXT DEFAULT '',
                target_audience TEXT DEFAULT '',
                monthly_budget REAL DEFAULT 0.0,
                primary_goal TEXT DEFAULT '',
                description TEXT DEFAULT '',
                instagram_handle TEXT DEFAULT '',
                facebook_page TEXT DEFAULT '',
                linkedin_url TEXT DEFAULT '',
                youtube_channel TEXT DEFAULT '',
                contact_email TEXT DEFAULT '',
                contact_phone TEXT DEFAULT '',
                is_active INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_businesses_active
            ON businesses(is_active);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS monthly_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                month TEXT NOT NULL,
                visitors INTEGER DEFAULT 0,
                leads INTEGER DEFAULT 0,
                conversions INTEGER DEFAULT 0,
                revenue REAL DEFAULT 0.0,
                marketing_spend REAL DEFAULT 0.0,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(business_id, month),
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_monthly_metrics_biz_month
            ON monthly_metrics(business_id, month);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS traffic_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                month TEXT NOT NULL,
                source_name TEXT NOT NULL,
                visitors INTEGER DEFAULT 0,
                leads INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(business_id, month, source_name),
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_traffic_sources_biz_month
            ON traffic_sources(business_id, month);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS seo_audits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                url TEXT NOT NULL,
                seo_score INTEGER NOT NULL DEFAULT 0,
                status_code INTEGER DEFAULT 0,
                load_time_ms INTEGER DEFAULT 0,
                title TEXT DEFAULT '',
                meta_description TEXT DEFAULT '',
                h1_count INTEGER DEFAULT 0,
                h2_count INTEGER DEFAULT 0,
                images_total INTEGER DEFAULT 0,
                images_missing_alt INTEGER DEFAULT 0,
                internal_links INTEGER DEFAULT 0,
                external_links INTEGER DEFAULT 0,
                broken_links_count INTEGER DEFAULT 0,
                word_count INTEGER DEFAULT 0,
                has_canonical INTEGER DEFAULT 0,
                has_viewport INTEGER DEFAULT 0,
                issues_json TEXT DEFAULT '[]',
                details_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_seo_audits_biz_created
            ON seo_audits(business_id, id DESC);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS competitors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                website_url TEXT DEFAULT '',
                instagram_handle TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                seo_score INTEGER,
                load_time_ms INTEGER,
                word_count INTEGER,
                h1_count INTEGER,
                h2_count INTEGER,
                images_missing_alt INTEGER,
                has_meta_description INTEGER DEFAULT 0,
                has_canonical INTEGER DEFAULT 0,
                has_viewport INTEGER DEFAULT 0,
                is_https INTEGER DEFAULT 0,
                keywords_json TEXT DEFAULT '[]',
                last_audited_at TEXT DEFAULT '',
                social_platform TEXT DEFAULT 'Instagram',
                followers INTEGER DEFAULT 0,
                avg_reach INTEGER DEFAULT 0,
                avg_engagements INTEGER DEFAULT 0,
                engagement_rate REAL DEFAULT 0.0,
                posting_frequency_weekly REAL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_competitors_biz
            ON competitors(business_id, id DESC);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS social_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                platform TEXT NOT NULL,
                post_date TEXT NOT NULL,
                post_title TEXT DEFAULT '',
                content_type TEXT DEFAULT 'Static Post',
                followers INTEGER DEFAULT 0,
                reach INTEGER DEFAULT 0,
                impressions INTEGER DEFAULT 0,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                engagement_rate REAL DEFAULT 0.0,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_social_posts_biz_date
            ON social_posts(business_id, post_date DESC, id DESC);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                source TEXT DEFAULT 'Website Form',
                status TEXT DEFAULT 'New',
                estimated_value REAL DEFAULT 0.0,
                follow_up_date TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_leads_biz_status
            ON leads(business_id, status, follow_up_date);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS budget_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                month TEXT NOT NULL,
                platform TEXT NOT NULL,
                planned_budget REAL DEFAULT 0.0,
                actual_spend REAL DEFAULT 0.0,
                impressions INTEGER DEFAULT 0,
                clicks INTEGER DEFAULT 0,
                conversions INTEGER DEFAULT 0,
                revenue REAL DEFAULT 0.0,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(business_id, month, platform),
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_budget_items_biz_month
            ON budget_items(business_id, month DESC, platform ASC);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS strategies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                growth_score INTEGER NOT NULL DEFAULT 0,
                summary TEXT DEFAULT '',
                signals_json TEXT DEFAULT '{}',
                recommendations_json TEXT DEFAULT '[]',
                roadmap_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_strategies_biz_created
            ON strategies(business_id, id DESC);
            """
        )
        conn.commit()


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def _clean_business_fields(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": str(data.get("name", "")).strip(),
        "industry": str(data.get("industry", "")).strip(),
        "location": str(data.get("location", "")).strip(),
        "website_url": normalize_url(str(data.get("website_url", ""))),
        "target_audience": str(data.get("target_audience", "")).strip(),
        "monthly_budget": max(0.0, float(data.get("monthly_budget", 0) or 0)),
        "primary_goal": str(data.get("primary_goal", "")).strip(),
        "description": str(data.get("description", "")).strip(),
        "instagram_handle": str(data.get("instagram_handle", "")).strip().lstrip("@"),
        "facebook_page": str(data.get("facebook_page", "")).strip(),
        "linkedin_url": str(data.get("linkedin_url", "")).strip(),
        "youtube_channel": str(data.get("youtube_channel", "")).strip(),
        "contact_email": str(data.get("contact_email", "")).strip(),
        "contact_phone": str(data.get("contact_phone", "")).strip(),
    }


def create_business(
    data: dict[str, Any],
    set_active: bool = True,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert a new business profile and optionally mark it active."""
    init_db(db_path)
    cleaned = _clean_business_fields(data)
    now = _utc_now_iso()

    with get_connection(db_path) as conn:
        existing_count = conn.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]
        should_activate = 1 if (set_active or existing_count == 0) else 0
        if should_activate:
            conn.execute("UPDATE businesses SET is_active = 0;")

        cursor = conn.execute(
            """
            INSERT INTO businesses (
                name, industry, location, website_url, target_audience,
                monthly_budget, primary_goal, description,
                instagram_handle, facebook_page, linkedin_url, youtube_channel,
                contact_email, contact_phone, is_active, created_at, updated_at
            )
            VALUES (
                :name, :industry, :location, :website_url, :target_audience,
                :monthly_budget, :primary_goal, :description,
                :instagram_handle, :facebook_page, :linkedin_url, :youtube_channel,
                :contact_email, :contact_phone, :is_active, :created_at, :updated_at
            );
            """,
            {**cleaned, "is_active": should_activate, "created_at": now, "updated_at": now},
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_all_businesses(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Fetch all saved business profiles, active first then newest."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM businesses ORDER BY is_active DESC, id DESC;"
        ).fetchall()
    return [dict(r) for r in rows]


def get_business_by_id(
    business_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    """Fetch a single business profile by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM businesses WHERE id = ?;", (business_id,)
        ).fetchone()
    return _row_to_dict(row)


def get_active_business(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """Return the currently active business, falling back to the most recent profile."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM businesses WHERE is_active = 1 ORDER BY id DESC LIMIT 1;"
        ).fetchone()
        if row is None:
            row = conn.execute(
                "SELECT * FROM businesses ORDER BY id DESC LIMIT 1;"
            ).fetchone()
            if row is not None:
                conn.execute(
                    "UPDATE businesses SET is_active = 1 WHERE id = ?;", (row["id"],)
                )
                conn.commit()
    return _row_to_dict(row)


def set_active_business(
    business_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Switch the active business profile persisted in SQLite."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        exists = conn.execute(
            "SELECT 1 FROM businesses WHERE id = ?;", (business_id,)
        ).fetchone()
        if not exists:
            return False
        conn.execute("UPDATE businesses SET is_active = 0;")
        conn.execute("UPDATE businesses SET is_active = 1 WHERE id = ?;", (business_id,))
        conn.commit()
    return True


def update_business(
    business_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Update an existing business profile."""
    init_db(db_path)
    cleaned = _clean_business_fields(data)
    now = _utc_now_iso()

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE businesses
            SET name = :name,
                industry = :industry,
                location = :location,
                website_url = :website_url,
                target_audience = :target_audience,
                monthly_budget = :monthly_budget,
                primary_goal = :primary_goal,
                description = :description,
                instagram_handle = :instagram_handle,
                facebook_page = :facebook_page,
                linkedin_url = :linkedin_url,
                youtube_channel = :youtube_channel,
                contact_email = :contact_email,
                contact_phone = :contact_phone,
                updated_at = :updated_at
            WHERE id = :id;
            """,
            {**cleaned, "updated_at": now, "id": business_id},
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_business(
    business_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a business profile and promote the newest remaining one if needed."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT is_active FROM businesses WHERE id = ?;", (business_id,)
        ).fetchone()
        if row is None:
            return False
        was_active = bool(row["is_active"])
        conn.execute("DELETE FROM businesses WHERE id = ?;", (business_id,))
        if was_active:
            next_row = conn.execute(
                "SELECT id FROM businesses ORDER BY id DESC LIMIT 1;"
            ).fetchone()
            if next_row is not None:
                conn.execute(
                    "UPDATE businesses SET is_active = 1 WHERE id = ?;", (next_row["id"],)
                )
        conn.commit()
    return True


# ---------------------------------------------------------------------------
# Phase 3: Monthly Marketing Metrics & Traffic Sources CRUD
# ---------------------------------------------------------------------------

def upsert_monthly_metric(
    business_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert or update a monthly marketing metrics row for a business."""
    init_db(db_path)
    now = _utc_now_iso()
    payload = {
        "business_id": int(business_id),
        "month": str(data["month"]).strip(),
        "visitors": max(0, int(data.get("visitors", 0) or 0)),
        "leads": max(0, int(data.get("leads", 0) or 0)),
        "conversions": max(0, int(data.get("conversions", 0) or 0)),
        "revenue": max(0.0, float(data.get("revenue", 0.0) or 0.0)),
        "marketing_spend": max(0.0, float(data.get("marketing_spend", 0.0) or 0.0)),
        "notes": str(data.get("notes", "")).strip(),
        "created_at": now,
        "updated_at": now,
    }
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO monthly_metrics (
                business_id, month, visitors, leads, conversions,
                revenue, marketing_spend, notes, created_at, updated_at
            )
            VALUES (
                :business_id, :month, :visitors, :leads, :conversions,
                :revenue, :marketing_spend, :notes, :created_at, :updated_at
            )
            ON CONFLICT(business_id, month) DO UPDATE SET
                visitors = excluded.visitors,
                leads = excluded.leads,
                conversions = excluded.conversions,
                revenue = excluded.revenue,
                marketing_spend = excluded.marketing_spend,
                notes = excluded.notes,
                updated_at = excluded.updated_at;
            """,
            payload,
        )
        row = conn.execute(
            "SELECT id FROM monthly_metrics WHERE business_id = ? AND month = ?;",
            (payload["business_id"], payload["month"]),
        ).fetchone()
        conn.commit()
        return int(row["id"])


def bulk_upsert_monthly_metrics(
    business_id: int,
    rows: list[dict[str, Any]],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Upsert multiple monthly metrics rows inside one transaction."""
    init_db(db_path)
    now = _utc_now_iso()
    count = 0
    with get_connection(db_path) as conn:
        for data in rows:
            conn.execute(
                """
                INSERT INTO monthly_metrics (
                    business_id, month, visitors, leads, conversions,
                    revenue, marketing_spend, notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(business_id, month) DO UPDATE SET
                    visitors = excluded.visitors,
                    leads = excluded.leads,
                    conversions = excluded.conversions,
                    revenue = excluded.revenue,
                    marketing_spend = excluded.marketing_spend,
                    notes = excluded.notes,
                    updated_at = excluded.updated_at;
                """,
                (
                    int(business_id),
                    str(data["month"]).strip(),
                    max(0, int(data.get("visitors", 0) or 0)),
                    max(0, int(data.get("leads", 0) or 0)),
                    max(0, int(data.get("conversions", 0) or 0)),
                    max(0.0, float(data.get("revenue", 0.0) or 0.0)),
                    max(0.0, float(data.get("marketing_spend", 0.0) or 0.0)),
                    str(data.get("notes", "")).strip(),
                    now,
                    now,
                ),
            )
            count += 1
        conn.commit()
    return count


def get_monthly_metrics(
    business_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch all monthly metrics for a business ordered chronologically."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM monthly_metrics WHERE business_id = ? ORDER BY month ASC;",
            (int(business_id),),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_monthly_metric(
    metric_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a single monthly metric entry by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM monthly_metrics WHERE id = ?;", (int(metric_id),)
        )
        conn.commit()
        return cursor.rowcount > 0


def upsert_traffic_source(
    business_id: int,
    month: str,
    source_name: str,
    visitors: int,
    leads: int = 0,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert or update a traffic source breakdown entry for a business & month."""
    init_db(db_path)
    now = _utc_now_iso()
    cleaned_month = str(month).strip()
    cleaned_source = str(source_name).strip()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO traffic_sources (
                business_id, month, source_name, visitors, leads, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(business_id, month, source_name) DO UPDATE SET
                visitors = excluded.visitors,
                leads = excluded.leads,
                updated_at = excluded.updated_at;
            """,
            (
                int(business_id),
                cleaned_month,
                cleaned_source,
                max(0, int(visitors or 0)),
                max(0, int(leads or 0)),
                now,
                now,
            ),
        )
        row = conn.execute(
            """
            SELECT id FROM traffic_sources
            WHERE business_id = ? AND month = ? AND source_name = ?;
            """,
            (int(business_id), cleaned_month, cleaned_source),
        ).fetchone()
        conn.commit()
        return int(row["id"])


def get_traffic_sources(
    business_id: int,
    month: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch traffic source entries for a business, optionally filtered by month."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if month:
            rows = conn.execute(
                """
                SELECT * FROM traffic_sources
                WHERE business_id = ? AND month = ?
                ORDER BY visitors DESC, source_name ASC;
                """,
                (int(business_id), str(month).strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM traffic_sources
                WHERE business_id = ?
                ORDER BY month DESC, visitors DESC, source_name ASC;
                """,
                (int(business_id),),
            ).fetchall()
    return [dict(r) for r in rows]


def delete_traffic_source(
    source_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a single traffic source entry by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM traffic_sources WHERE id = ?;", (int(source_id),)
        )
        conn.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Phase 4: Website & SEO Audit History CRUD
# ---------------------------------------------------------------------------

def save_seo_audit(
    business_id: int,
    audit: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Persist a completed SEO audit report linked to a business."""
    init_db(db_path)
    now = _utc_now_iso()
    issues = audit.get("issues", [])
    details = audit.get("details", {})

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO seo_audits (
                business_id, url, seo_score, status_code, load_time_ms,
                title, meta_description, h1_count, h2_count,
                images_total, images_missing_alt, internal_links, external_links,
                broken_links_count, word_count, has_canonical, has_viewport,
                issues_json, details_json, created_at
            )
            VALUES (
                ?, ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?
            );
            """,
            (
                int(business_id),
                str(audit.get("url", "")).strip(),
                int(audit.get("seo_score", 0) or 0),
                int(audit.get("status_code", 0) or 0),
                int(audit.get("load_time_ms", 0) or 0),
                str(audit.get("title", "")).strip(),
                str(audit.get("meta_description", "")).strip(),
                int(audit.get("h1_count", 0) or 0),
                int(audit.get("h2_count", 0) or 0),
                int(audit.get("images_total", 0) or 0),
                int(audit.get("images_missing_alt", 0) or 0),
                int(audit.get("internal_links", 0) or 0),
                int(audit.get("external_links", 0) or 0),
                int(audit.get("broken_links_count", 0) or 0),
                int(audit.get("word_count", 0) or 0),
                1 if audit.get("has_canonical") else 0,
                1 if audit.get("has_viewport") else 0,
                json.dumps(issues),
                json.dumps(details),
                now,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_seo_audits(
    business_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch saved SEO audits for a business, newest first."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM seo_audits WHERE business_id = ? ORDER BY id DESC;",
            (int(business_id),),
        ).fetchall()

    results: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        try:
            item["issues"] = json.loads(item.get("issues_json") or "[]")
        except json.JSONDecodeError:
            item["issues"] = []
        try:
            item["details"] = json.loads(item.get("details_json") or "{}")
        except json.JSONDecodeError:
            item["details"] = {}
        item["has_canonical"] = bool(item.get("has_canonical"))
        item["has_viewport"] = bool(item.get("has_viewport"))
        results.append(item)
    return results


def delete_seo_audit(
    audit_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a saved SEO audit report by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM seo_audits WHERE id = ?;", (int(audit_id),)
        )
        conn.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Phase 5: Competitor Intelligence CRUD
# ---------------------------------------------------------------------------

def add_competitor(
    business_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert a new competitor record linked to a business."""
    init_db(db_path)
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO competitors (
                business_id, name, website_url, instagram_handle, notes,
                social_platform, followers, avg_reach, avg_engagements,
                engagement_rate, posting_frequency_weekly,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                int(business_id),
                str(data.get("name", "")).strip(),
                normalize_url(str(data.get("website_url", ""))),
                str(data.get("instagram_handle", "")).strip().lstrip("@"),
                str(data.get("notes", "")).strip(),
                str(data.get("social_platform", "Instagram")).strip() or "Instagram",
                max(0, int(data.get("followers", 0) or 0)),
                max(0, int(data.get("avg_reach", 0) or 0)),
                max(0, int(data.get("avg_engagements", 0) or 0)),
                max(0.0, float(data.get("engagement_rate", 0.0) or 0.0)),
                max(0.0, float(data.get("posting_frequency_weekly", 0.0) or 0.0)),
                now,
                now,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_competitors(
    business_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch all saved competitors for a business, newest first."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM competitors WHERE business_id = ? ORDER BY id DESC;",
            (int(business_id),),
        ).fetchall()

    results: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        try:
            item["keywords"] = json.loads(item.get("keywords_json") or "[]")
        except json.JSONDecodeError:
            item["keywords"] = []
        item["has_meta_description"] = bool(item.get("has_meta_description"))
        item["has_canonical"] = bool(item.get("has_canonical"))
        item["has_viewport"] = bool(item.get("has_viewport"))
        item["is_https"] = bool(item.get("is_https"))
        results.append(item)
    return results


def update_competitor(
    competitor_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Update a competitor's core identity details."""
    init_db(db_path)
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE competitors
            SET name = ?, website_url = ?, instagram_handle = ?, notes = ?, updated_at = ?
            WHERE id = ?;
            """,
            (
                str(data.get("name", "")).strip(),
                normalize_url(str(data.get("website_url", ""))),
                str(data.get("instagram_handle", "")).strip().lstrip("@"),
                str(data.get("notes", "")).strip(),
                now,
                int(competitor_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0


def save_competitor_seo_snapshot(
    competitor_id: int,
    audit: dict[str, Any],
    keywords: list[str],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Save the latest SEO audit metrics and extracted keywords for a competitor."""
    init_db(db_path)
    now = _utc_now_iso()
    details = audit.get("details", {}) or {}
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE competitors
            SET seo_score = ?,
                load_time_ms = ?,
                word_count = ?,
                h1_count = ?,
                h2_count = ?,
                images_missing_alt = ?,
                has_meta_description = ?,
                has_canonical = ?,
                has_viewport = ?,
                is_https = ?,
                keywords_json = ?,
                last_audited_at = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (
                int(audit.get("seo_score", 0) or 0),
                int(audit.get("load_time_ms", 0) or 0),
                int(audit.get("word_count", 0) or 0),
                int(audit.get("h1_count", 0) or 0),
                int(audit.get("h2_count", 0) or 0),
                int(audit.get("images_missing_alt", 0) or 0),
                1 if str(audit.get("meta_description", "")).strip() else 0,
                1 if audit.get("has_canonical") else 0,
                1 if audit.get("has_viewport") else 0,
                1 if details.get("is_https") else 0,
                json.dumps(list(keywords)[:25]),
                now,
                now,
                int(competitor_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0


def update_competitor_social_metrics(
    competitor_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Update social media comparison metrics for a competitor."""
    init_db(db_path)
    now = _utc_now_iso()
    reach = max(0, int(data.get("avg_reach", 0) or 0))
    engagements = max(0, int(data.get("avg_engagements", 0) or 0))
    eng_rate = round((engagements / reach) * 100.0, 2) if reach > 0 else float(data.get("engagement_rate", 0.0) or 0.0)

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE competitors
            SET social_platform = ?,
                followers = ?,
                avg_reach = ?,
                avg_engagements = ?,
                engagement_rate = ?,
                posting_frequency_weekly = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (
                str(data.get("social_platform", "Instagram")).strip() or "Instagram",
                max(0, int(data.get("followers", 0) or 0)),
                reach,
                engagements,
                round(max(0.0, eng_rate), 2),
                round(max(0.0, float(data.get("posting_frequency_weekly", 0.0) or 0.0)), 1),
                now,
                int(competitor_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_competitor(
    competitor_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a competitor record by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM competitors WHERE id = ?;", (int(competitor_id),)
        )
        conn.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Phase 6: Social Media Insights CRUD
# ---------------------------------------------------------------------------

def add_social_post(
    business_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert a single social media post performance row linked to a business."""
    init_db(db_path)
    now = _utc_now_iso()
    reach = max(0, int(data.get("reach", 0) or 0))
    likes = max(0, int(data.get("likes", 0) or 0))
    comments = max(0, int(data.get("comments", 0) or 0))
    shares = max(0, int(data.get("shares", 0) or 0))
    engagements = likes + comments + shares
    eng_rate = round((engagements / reach) * 100.0, 2) if reach > 0 else 0.0

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO social_posts (
                business_id, platform, post_date, post_title, content_type,
                followers, reach, impressions, likes, comments, shares,
                engagement_rate, notes, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                int(business_id),
                str(data.get("platform", "Instagram")).strip() or "Instagram",
                str(data.get("post_date", "")).strip(),
                str(data.get("post_title", "")).strip(),
                str(data.get("content_type", "Static Post")).strip() or "Static Post",
                max(0, int(data.get("followers", 0) or 0)),
                reach,
                max(0, int(data.get("impressions", 0) or 0)),
                likes,
                comments,
                shares,
                eng_rate,
                str(data.get("notes", "")).strip(),
                now,
                now,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def bulk_add_social_posts(
    business_id: int,
    rows: list[dict[str, Any]],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert multiple social media post rows inside one SQLite transaction."""
    init_db(db_path)
    now = _utc_now_iso()
    count = 0
    with get_connection(db_path) as conn:
        for data in rows:
            reach = max(0, int(data.get("reach", 0) or 0))
            likes = max(0, int(data.get("likes", 0) or 0))
            comments = max(0, int(data.get("comments", 0) or 0))
            shares = max(0, int(data.get("shares", 0) or 0))
            eng_rate = round(((likes + comments + shares) / reach) * 100.0, 2) if reach > 0 else 0.0
            conn.execute(
                """
                INSERT INTO social_posts (
                    business_id, platform, post_date, post_title, content_type,
                    followers, reach, impressions, likes, comments, shares,
                    engagement_rate, notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    int(business_id),
                    str(data.get("platform", "Instagram")).strip() or "Instagram",
                    str(data.get("post_date", "")).strip(),
                    str(data.get("post_title", "")).strip(),
                    str(data.get("content_type", "Static Post")).strip() or "Static Post",
                    max(0, int(data.get("followers", 0) or 0)),
                    reach,
                    max(0, int(data.get("impressions", 0) or 0)),
                    likes,
                    comments,
                    shares,
                    eng_rate,
                    str(data.get("notes", "")).strip(),
                    now,
                    now,
                ),
            )
            count += 1
        conn.commit()
    return count


def get_social_posts(
    business_id: int,
    platform: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch social media posts for a business, optionally filtered by platform."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if platform and platform != "All Platforms":
            rows = conn.execute(
                """
                SELECT * FROM social_posts
                WHERE business_id = ? AND platform = ?
                ORDER BY post_date DESC, id DESC;
                """,
                (int(business_id), str(platform).strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM social_posts
                WHERE business_id = ?
                ORDER BY post_date DESC, id DESC;
                """,
                (int(business_id),),
            ).fetchall()
    return [dict(r) for r in rows]


def delete_social_post(
    post_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a social media post record by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM social_posts WHERE id = ?;", (int(post_id),)
        )
        conn.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Phase 7: Lead Management CRM CRUD
# ---------------------------------------------------------------------------

def add_lead(
    business_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert a new customer lead linked to a business."""
    init_db(db_path)
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO leads (
                business_id, name, phone, email, source, status,
                estimated_value, follow_up_date, notes, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                int(business_id),
                str(data.get("name", "")).strip(),
                str(data.get("phone", "")).strip(),
                str(data.get("email", "")).strip(),
                str(data.get("source", "Website Form")).strip() or "Website Form",
                str(data.get("status", "New")).strip() or "New",
                max(0.0, float(data.get("estimated_value", 0.0) or 0.0)),
                str(data.get("follow_up_date", "")).strip(),
                str(data.get("notes", "")).strip(),
                now,
                now,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def bulk_add_leads(
    business_id: int,
    rows: list[dict[str, Any]],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert multiple customer leads inside one SQLite transaction."""
    init_db(db_path)
    now = _utc_now_iso()
    count = 0
    with get_connection(db_path) as conn:
        for data in rows:
            conn.execute(
                """
                INSERT INTO leads (
                    business_id, name, phone, email, source, status,
                    estimated_value, follow_up_date, notes, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    int(business_id),
                    str(data.get("name", "")).strip(),
                    str(data.get("phone", "")).strip(),
                    str(data.get("email", "")).strip(),
                    str(data.get("source", "Website Form")).strip() or "Website Form",
                    str(data.get("status", "New")).strip() or "New",
                    max(0.0, float(data.get("estimated_value", 0.0) or 0.0)),
                    str(data.get("follow_up_date", "")).strip(),
                    str(data.get("notes", "")).strip(),
                    now,
                    now,
                ),
            )
            count += 1
        conn.commit()
    return count


def get_leads(
    business_id: int,
    status: str | None = None,
    source: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch leads for a business with optional status and source filters."""
    init_db(db_path)
    clauses = ["business_id = ?"]
    params: list[Any] = [int(business_id)]
    if status and status != "All Statuses":
        clauses.append("status = ?")
        params.append(str(status).strip())
    if source and source != "All Sources":
        clauses.append("source = ?")
        params.append(str(source).strip())

    where_sql = " AND ".join(clauses)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM leads WHERE {where_sql} ORDER BY id DESC;",
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def update_lead(
    lead_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Update full lead record fields."""
    init_db(db_path)
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE leads
            SET name = ?, phone = ?, email = ?, source = ?, status = ?,
                estimated_value = ?, follow_up_date = ?, notes = ?, updated_at = ?
            WHERE id = ?;
            """,
            (
                str(data.get("name", "")).strip(),
                str(data.get("phone", "")).strip(),
                str(data.get("email", "")).strip(),
                str(data.get("source", "Website Form")).strip() or "Website Form",
                str(data.get("status", "New")).strip() or "New",
                max(0.0, float(data.get("estimated_value", 0.0) or 0.0)),
                str(data.get("follow_up_date", "")).strip(),
                str(data.get("notes", "")).strip(),
                now,
                int(lead_id),
            ),
        )
        conn.commit()
        return cursor.rowcount > 0


def update_lead_status(
    lead_id: int,
    new_status: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Quickly update a lead's pipeline stage."""
    init_db(db_path)
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE leads SET status = ?, updated_at = ? WHERE id = ?;",
            (str(new_status).strip(), now, int(lead_id)),
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_lead(
    lead_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a lead record by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM leads WHERE id = ?;", (int(lead_id),)
        )
        conn.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Phase 8: Marketing Budget Optimizer CRUD
# ---------------------------------------------------------------------------

def upsert_budget_item(
    business_id: int,
    data: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Insert or update a monthly channel budget & campaign performance record."""
    init_db(db_path)
    now = _utc_now_iso()
    payload = {
        "business_id": int(business_id),
        "month": str(data["month"]).strip(),
        "platform": str(data["platform"]).strip(),
        "planned_budget": max(0.0, float(data.get("planned_budget", 0.0) or 0.0)),
        "actual_spend": max(0.0, float(data.get("actual_spend", 0.0) or 0.0)),
        "impressions": max(0, int(data.get("impressions", 0) or 0)),
        "clicks": max(0, int(data.get("clicks", 0) or 0)),
        "conversions": max(0, int(data.get("conversions", 0) or 0)),
        "revenue": max(0.0, float(data.get("revenue", 0.0) or 0.0)),
        "notes": str(data.get("notes", "")).strip(),
        "created_at": now,
        "updated_at": now,
    }
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO budget_items (
                business_id, month, platform, planned_budget, actual_spend,
                impressions, clicks, conversions, revenue, notes, created_at, updated_at
            )
            VALUES (
                :business_id, :month, :platform, :planned_budget, :actual_spend,
                :impressions, :clicks, :conversions, :revenue, :notes, :created_at, :updated_at
            )
            ON CONFLICT(business_id, month, platform) DO UPDATE SET
                planned_budget = excluded.planned_budget,
                actual_spend = excluded.actual_spend,
                impressions = excluded.impressions,
                clicks = excluded.clicks,
                conversions = excluded.conversions,
                revenue = excluded.revenue,
                notes = excluded.notes,
                updated_at = excluded.updated_at;
            """,
            payload,
        )
        row = conn.execute(
            """
            SELECT id FROM budget_items
            WHERE business_id = ? AND month = ? AND platform = ?;
            """,
            (payload["business_id"], payload["month"], payload["platform"]),
        ).fetchone()
        conn.commit()
        return int(row["id"])


def get_budget_items(
    business_id: int,
    month: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch budget items for a business, optionally filtered by month."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if month and month != "All Months":
            rows = conn.execute(
                """
                SELECT * FROM budget_items
                WHERE business_id = ? AND month = ?
                ORDER BY planned_budget DESC, platform ASC;
                """,
                (int(business_id), str(month).strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM budget_items
                WHERE business_id = ?
                ORDER BY month DESC, planned_budget DESC, platform ASC;
                """,
                (int(business_id),),
            ).fetchall()
    return [dict(r) for r in rows]


def delete_budget_item(
    item_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a budget item record by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM budget_items WHERE id = ?;", (int(item_id),)
        )
        conn.commit()
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Phase 9: Marketing Strategy Generator History CRUD
# ---------------------------------------------------------------------------

def save_strategy(
    business_id: int,
    strategy: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Persist a generated growth strategy report linked to a business."""
    init_db(db_path)
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO strategies (
                business_id, title, growth_score, summary,
                signals_json, recommendations_json, roadmap_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                int(business_id),
                str(strategy.get("title", "Growth Strategy")).strip(),
                int(strategy.get("growth_score", 0) or 0),
                str(strategy.get("summary", "")).strip(),
                json.dumps(strategy.get("signals", {})),
                json.dumps(strategy.get("recommendations", [])),
                json.dumps(strategy.get("roadmap", {})),
                now,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_strategies(
    business_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Fetch saved marketing strategies for a business, newest first."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM strategies WHERE business_id = ? ORDER BY id DESC;",
            (int(business_id),),
        ).fetchall()

    results: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        try:
            item["signals"] = json.loads(item.get("signals_json") or "{}")
        except json.JSONDecodeError:
            item["signals"] = {}
        try:
            item["recommendations"] = json.loads(item.get("recommendations_json") or "[]")
        except json.JSONDecodeError:
            item["recommendations"] = []
        try:
            item["roadmap"] = json.loads(item.get("roadmap_json") or "{}")
        except json.JSONDecodeError:
            item["roadmap"] = {}
        results.append(item)
    return results


def delete_strategy(
    strategy_id: int,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> bool:
    """Delete a saved strategy report by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM strategies WHERE id = ?;", (int(strategy_id),)
        )
        conn.commit()
        return cursor.rowcount > 0







