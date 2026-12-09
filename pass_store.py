from datetime import datetime, timedelta, timezone
import os
import sqlite3

DB_PATH = os.getenv("DATAKLENA_DB_PATH", "dataklena.db")
BRONZE_DURATION_HOURS = 24


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS bronze_passes (
                email TEXT PRIMARY KEY,
                expires_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mpesa_checkouts (
                checkout_request_id TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                receipt_number TEXT,
                created_at TEXT NOT NULL
            );
            """
        )


def save_pending_checkout(checkout_request_id: str, email: str) -> None:
    """Call immediately after Daraja STK Push succeeds."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO mpesa_checkouts
                (checkout_request_id, email, status, created_at)
            VALUES (?, ?, 'pending', ?)
            """,
            (checkout_request_id, email.strip().lower(), now_iso),
        )


def get_bronze_expiry(email: str) -> datetime | None:
    """Returns UTC expiry datetime if the user has an active 24h Bronze pass."""
    clean_email = email.strip().lower()
    with _connect() as conn:
        row = conn.execute(
            "SELECT expires_at FROM bronze_passes WHERE email = ?",
            (clean_email,),
        ).fetchone()

    if not row:
        return None

    expires_at = datetime.fromisoformat(row["expires_at"])
    if datetime.now(timezone.utc) < expires_at:
        return expires_at
    return None


def activate_bronze_pass(email: str) -> datetime:
    """Adds 24 hours to existing active pass (if any) or starts 24 hours from now."""
    clean_email = email.strip().lower()
    now = datetime.now(timezone.utc)
    current_expiry = get_bronze_expiry(clean_email)
    base_time = max(now, current_expiry) if current_expiry else now
    new_expiry = base_time + timedelta(hours=BRONZE_DURATION_HOURS)

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO bronze_passes (email, expires_at, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                expires_at = excluded.expires_at,
                updated_at = excluded.updated_at
            """,
            (clean_email, new_expiry.isoformat(), now.isoformat()),
        )
    return new_expiry


def complete_checkout_and_activate(
    checkout_request_id: str, receipt_number: str | None = None
) -> datetime | None:
    """Idempotent helper for your M-PESA callback when ResultCode == 0."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT email, status FROM mpesa_checkouts WHERE checkout_request_id = ?",
            (checkout_request_id,),
        ).fetchone()

        if not row or row["status"] == "paid":
            return None

        conn.execute(
            """
            UPDATE mpesa_checkouts
            SET status = 'paid', receipt_number = ?
            WHERE checkout_request_id = ?
            """,
            (receipt_number, checkout_request_id),
        )

    return activate_bronze_pass(row["email"])
