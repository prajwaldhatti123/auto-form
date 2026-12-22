"""Usernames, passwords, sessions, workspaces and workspace membership."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from .db import (
    UNCLAIMED_WORKSPACE_ID,
    Scope,
    _connect,
    _insert_activity,
    now_iso,
    seed_profile,
)

SESSION_DAYS = 30
MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 60

_SCRYPT = {"n": 2**15, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024}


class TooManyAttempts(Exception):
    """Raised when a username is temporarily locked after repeated wrong passwords."""


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored: str) -> bool:
    _, salt, digest = stored.split("$")
    candidate = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), **_SCRYPT)
    return hmac.compare_digest(candidate, base64.b64decode(digest))


# Checked when the username does not exist, so both cases take equally long.
_DUMMY_HASH = hash_password(secrets.token_hex(16))


class _LoginThrottle:
    """Counts failed logins in memory, per username and client address."""

    def __init__(self) -> None:
        self._failures: dict[tuple[str, str], tuple[int, float]] = {}
        self._lock = threading.Lock()

    def check(self, key: tuple[str, str]) -> None:
        with self._lock:
            count, last = self._failures.get(key, (0, 0.0))
            if count >= MAX_FAILED_LOGINS and time.monotonic() - last < LOCKOUT_SECONDS:
                raise TooManyAttempts

    def fail(self, key: tuple[str, str]) -> None:
        now = time.monotonic()
        with self._lock:
            self._failures = {
                k: v for k, v in self._failures.items() if now - v[1] < LOCKOUT_SECONDS
            }
            count, _ = self._failures.get(key, (0, 0.0))
            self._failures[key] = (count + 1, now)

    def clear(self, key: tuple[str, str]) -> None:
        with self._lock:
            self._failures.pop(key, None)


throttle = _LoginThrottle()


def create_user(username: str, password: str) -> dict[str, str]:
    """Create an account with its own workspace.

    The very first account takes over any data saved before accounts existed.
    """
    password_hash = hash_password(password)
    user_id = uuid.uuid4().hex
    workspace_id = uuid.uuid4().hex
    now = now_iso()

    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        first_account = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None
        try:
            conn.execute(
                "INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (user_id, username, password_hash, now),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("That username is taken.") from exc

        conn.execute(
            "INSERT INTO workspaces (id, name, created_at) VALUES (?, ?, ?)",
            (workspace_id, f"{username}'s workspace", now),
        )
        _add_member(conn, workspace_id, user_id, "owner", now)

        if first_account:
            for table in ("profile_fields", "categories", "data_sources", "activity_events"):
                conn.execute(
                    f"UPDATE {table} SET workspace_id = ? WHERE workspace_id = ?",
                    (workspace_id, UNCLAIMED_WORKSPACE_ID),
                )
        seed_profile(conn, workspace_id)
        _insert_activity(
            conn,
            Scope(workspace_id, username),
            "workspace.initialized",
            "Workspace created",
            "Fill in your profile to start using it on forms.",
        )

    return {"id": user_id, "username": username}


def check_login(username: str, password: str, client: str) -> dict[str, str] | None:
    key = (username.lower(), client)
    throttle.check(key)

    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

    matches = verify_password(password, row["password_hash"] if row else _DUMMY_HASH)
    if row is None or not matches:
        throttle.fail(key)
        return None

    throttle.clear(key)
    return {"id": row["id"], "username": row["username"]}


def set_password(username: str, password: str) -> bool:
    """Change a password and sign the user out everywhere."""
    password_hash = hash_password(password)
    with _connect() as conn:
        row = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if row is None:
            return False
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, row["id"])
        )
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["id"],))
    return True


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    now = now_iso()
    expires = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")
    with _connect() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        conn.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (_hash_token(token), user_id, now, expires),
        )
    return token


def get_session_user(token: str) -> dict[str, str] | None:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.username FROM sessions s JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ? AND s.expires_at > ?
            """,
            (_hash_token(token), now_iso()),
        ).fetchone()
    return dict(row) if row else None


def delete_session(token: str) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(token),))


def _add_member(
    conn: sqlite3.Connection, workspace_id: str, user_id: str, role: str, now: str
) -> None:
    conn.execute(
        "INSERT INTO workspace_members (workspace_id, user_id, role, created_at) VALUES (?, ?, ?, ?)",
        (workspace_id, user_id, role, now),
    )


def list_workspaces(user_id: str) -> list[dict[str, Any]]:
    """Workspaces the user can enter, their own first."""
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT w.id, w.name, m.role,
                (SELECT COUNT(*) FROM workspace_members c WHERE c.workspace_id = w.id) AS member_count
            FROM workspace_members m JOIN workspaces w ON w.id = m.workspace_id
            WHERE m.user_id = ?
            ORDER BY m.role = 'owner' DESC, m.created_at
            """,
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_role(workspace_id: str, user_id: str) -> str | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT role FROM workspace_members WHERE workspace_id = ? AND user_id = ?",
            (workspace_id, user_id),
        ).fetchone()
    return row["role"] if row else None


def rename_workspace(scope: Scope, name: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE workspaces SET name = ? WHERE id = ?", (name, scope.workspace_id))
        _insert_activity(
            conn, scope, "workspace.renamed", "Workspace renamed", f'Renamed to "{name}".'
        )


def list_members(workspace_id: str) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT u.id AS user_id, u.username, m.role, m.created_at AS joined_at
            FROM workspace_members m JOIN users u ON u.id = m.user_id
            WHERE m.workspace_id = ?
            ORDER BY m.role = 'owner' DESC, m.created_at
            """,
            (workspace_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def add_member(scope: Scope, username: str) -> None:
    with _connect() as conn:
        user = conn.execute(
            "SELECT id, username FROM users WHERE username = ?", (username,)
        ).fetchone()
        if user is None:
            raise LookupError("No account has that username. Ask them to sign up first.")
        try:
            _add_member(conn, scope.workspace_id, user["id"], "member", now_iso())
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"{user['username']} is already in this workspace.") from exc
        _insert_activity(
            conn, scope, "workspace.member.added", "Member added", f"Added {user['username']}."
        )


def remove_member(scope: Scope, user_id: str) -> None:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT u.username, m.role FROM workspace_members m JOIN users u ON u.id = m.user_id
            WHERE m.workspace_id = ? AND m.user_id = ?
            """,
            (scope.workspace_id, user_id),
        ).fetchone()
        if row is None:
            raise LookupError("That person is not in this workspace.")
        if row["role"] == "owner":
            raise ValueError("The owner cannot be removed from their own workspace.")
        conn.execute(
            "DELETE FROM workspace_members WHERE workspace_id = ? AND user_id = ?",
            (scope.workspace_id, user_id),
        )
        _insert_activity(
            conn, scope, "workspace.member.removed", "Member removed", f"{row['username']} left or was removed."
        )
