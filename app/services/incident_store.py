import hashlib
import json
import os
import sqlite3

from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone


DB_PATH = Path(
    os.getenv("OPSPILOT_DB_PATH", "data/opspilot.db")
)


def now_utc():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_connection():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DB_PATH,
        timeout=10,
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=10000")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database():

    with get_connection() as connection:

        connection.execute("PRAGMA journal_mode=WAL")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_key TEXT PRIMARY KEY,
                fingerprint TEXT,
                starts_at TEXT,
                alertname TEXT NOT NULL,
                severity TEXT,
                service TEXT,
                path TEXT,
                summary TEXT,
                status TEXT NOT NULL DEFAULT 'firing',
                investigation_status TEXT NOT NULL DEFAULT 'queued',
                validation_status TEXT,
                report_json TEXT,
                error TEXT,
                received_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                feedback TEXT,
                feedback_comment TEXT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_incidents_received_at
            ON incidents(received_at)
        """)


def build_incident_key(alert: dict) -> str:

    fingerprint = alert.get("fingerprint")
    starts_at = alert.get("startsAt")

    if fingerprint and starts_at:
        return f"{fingerprint}:{starts_at}"

    identity = {
        "alertname": alert.get("alertname"),
        "labels": alert.get("labels", {}),
        "startsAt": starts_at,
    }

    serialized = json.dumps(identity, sort_keys=True)

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def register_firing_alert(alert: dict):

    labels = alert.get("labels") or {}
    annotations = alert.get("annotations") or {}

    incident_key = build_incident_key(alert)
    timestamp = now_utc()

    alertname = (
        alert.get("alertname")
        or labels.get("alertname")
        or "unknown"
    )

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT OR IGNORE INTO incidents (
                incident_key,
                fingerprint,
                starts_at,
                alertname,
                severity,
                service,
                path,
                summary,
                status,
                investigation_status,
                received_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'firing',
                    'queued', ?, ?)
        """, (
            incident_key,
            alert.get("fingerprint"),
            alert.get("startsAt"),
            alertname,
            labels.get("severity"),
            labels.get("service"),
            labels.get("path"),
            annotations.get("summary"),
            timestamp,
            timestamp,
        ))

        inserted = cursor.rowcount == 1

    return incident_key, inserted


def mark_investigation_started(incident_key: str):

    with get_connection() as connection:
        connection.execute("""
            UPDATE incidents
            SET investigation_status = 'investigating',
                updated_at = ?
            WHERE incident_key = ?
        """, (now_utc(), incident_key))


def save_investigation_result(
    incident_key: str,
    report: dict,
    validation_status: str,
):

    with get_connection() as connection:
        connection.execute("""
            UPDATE incidents
            SET investigation_status = 'completed',
                validation_status = ?,
                report_json = ?,
                error = NULL,
                updated_at = ?
            WHERE incident_key = ?
        """, (
            validation_status,
            json.dumps(report),
            now_utc(),
            incident_key,
        ))


def save_investigation_failure(
    incident_key: str,
    error: str,
):

    with get_connection() as connection:
        connection.execute("""
            UPDATE incidents
            SET investigation_status = 'failed',
                error = ?,
                updated_at = ?
            WHERE incident_key = ?
        """, (
            error[:2000],
            now_utc(),
            incident_key,
        ))


def mark_resolved(alert: dict):

    incident_key = build_incident_key(alert)

    with get_connection() as connection:
        connection.execute("""
            UPDATE incidents
            SET status = 'resolved',
                updated_at = ?
            WHERE incident_key = ?
        """, (now_utc(), incident_key))


def list_recent_incidents(limit: int = 20):

    limit = max(1, min(limit, 100))

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM incidents
            ORDER BY received_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]
def get_incident(incident_key: str):

    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM incidents WHERE incident_key = ?",
            (incident_key,),
        ).fetchone()

    return dict(row) if row else None


def save_feedback(
    incident_key: str,
    feedback: str,
    comment: str | None = None,
):

    if feedback not in ("up", "down"):
        raise ValueError("Feedback must be 'up' or 'down'")

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE incidents
            SET feedback = ?,
                feedback_comment = ?,
                updated_at = ?
            WHERE incident_key = ?
        """, (
            feedback,
            comment,
            now_utc(),
            incident_key,
        ))

        return cursor.rowcount == 1


def get_incident_stats():

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'firing'
                    THEN 1 ELSE 0 END) AS firing,
                SUM(CASE WHEN status = 'resolved'
                    THEN 1 ELSE 0 END) AS resolved,
                SUM(CASE WHEN investigation_status = 'completed'
                    THEN 1 ELSE 0 END) AS completed,
                SUM(CASE WHEN investigation_status = 'failed'
                    THEN 1 ELSE 0 END) AS failed,
                SUM(CASE WHEN validation_status = 'passed'
                    THEN 1 ELSE 0 END) AS validated
            FROM incidents
        """).fetchone()

        feedback = connection.execute("""
            SELECT feedback, COUNT(*) AS count
            FROM incidents
            WHERE feedback IS NOT NULL
            GROUP BY feedback
        """).fetchall()

    return {
        **dict(row),
        "feedback": {
            item["feedback"]: item["count"]
            for item in feedback
        },
    }
