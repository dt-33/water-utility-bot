"""
database/db.py - SQLite logging layer

LEARNING NOTE:
    SQLite is a file-based database - no server needed.
    Perfect for local logging, prototyping, and small deployments.

    We use context managers (`with conn:`) so commits happen automatically
    on success and rollbacks happen automatically on error.

    In production you would swap SQLite for PostgreSQL, and replace
    raw SQL with an ORM like SQLAlchemy.
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import Optional

from config import DATABASE_PATH


def _get_connection() -> sqlite3.Connection:
    """Return a connection with row_factory so rows behave like dicts."""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row      # rows['column_name'] instead of rows[0]
    return conn


def initialise_db() -> None:
    """
    Create the tables if they don't exist yet.
    Called once at application startup.
    """
    conn = _get_connection()
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS customer_cases (
                case_id       TEXT PRIMARY KEY,
                created_at    TEXT NOT NULL,
                customer_name TEXT,
                phone_number  TEXT,
                category      TEXT,
                sub_category  TEXT,
                severity      TEXT,
                water_type    TEXT,
                location      TEXT,
                action_taken  TEXT,
                status        TEXT DEFAULT 'open',
                notes         TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversation_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id     TEXT NOT NULL,
                timestamp   TEXT NOT NULL,
                role        TEXT NOT NULL,   -- 'user' or 'assistant'
                message     TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES customer_cases(case_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tool_calls_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id     TEXT NOT NULL,
                timestamp   TEXT NOT NULL,
                tool_name   TEXT NOT NULL,
                input_data  TEXT,           -- JSON string
                output_data TEXT,           -- JSON string
                FOREIGN KEY (case_id) REFERENCES customer_cases(case_id)
            )
        """)
    conn.close()


def upsert_case(case_data: dict) -> None:
    """
    Insert a new case or update an existing one.
    INSERT OR REPLACE handles both scenarios with one statement.
    """
    conn = _get_connection()
    with conn:
        conn.execute("""
            INSERT INTO customer_cases
                (case_id, created_at, customer_name, phone_number,
                 category, sub_category, severity, water_type,
                 location, action_taken, status, notes)
            VALUES
                (:case_id, :created_at, :customer_name, :phone_number,
                 :category, :sub_category, :severity, :water_type,
                 :location, :action_taken, :status, :notes)
            ON CONFLICT(case_id) DO UPDATE SET
                customer_name = excluded.customer_name,
                phone_number  = excluded.phone_number,
                category      = excluded.category,
                sub_category  = excluded.sub_category,
                severity      = excluded.severity,
                water_type    = excluded.water_type,
                location      = excluded.location,
                action_taken  = excluded.action_taken,
                status        = excluded.status,
                notes         = excluded.notes
        """, case_data)
    conn.close()


def log_message(case_id: str, role: str, message: str) -> None:
    """Append one conversation turn to the conversation log."""
    conn = _get_connection()
    with conn:
        conn.execute(
            "INSERT INTO conversation_log (case_id, timestamp, role, message) VALUES (?, ?, ?, ?)",
            (case_id, datetime.now().isoformat(), role, message),
        )
    conn.close()


def log_tool_call(case_id: str, tool_name: str, input_data: dict, output_data: dict) -> None:
    """Record every tool the agent invokes - great for auditing."""
    conn = _get_connection()
    with conn:
        conn.execute(
            """INSERT INTO tool_calls_log
               (case_id, timestamp, tool_name, input_data, output_data)
               VALUES (?, ?, ?, ?, ?)""",
            (
                case_id,
                datetime.now().isoformat(),
                tool_name,
                json.dumps(input_data),
                json.dumps(output_data),
            ),
        )
    conn.close()


def get_case(case_id: str) -> Optional[dict]:
    """Fetch a single case by ID. Returns None if not found."""
    conn = _get_connection()
    row = conn.execute(
        "SELECT * FROM customer_cases WHERE case_id = ?", (case_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_cases() -> list[dict]:
    """Fetch all cases - useful for a management dashboard."""
    conn = _get_connection()
    rows = conn.execute(
        "SELECT * FROM customer_cases ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
