"""SQLite database layer for GrowthLens (Phase 2: Business Profile Persistence)."""

from __future__ import annotations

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
