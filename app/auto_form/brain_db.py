"""Storage for the brain: facts, document pieces, document jobs, standing answers,
past answers, writing notes and app-wide AI usage.

Every query on workspace data takes a Scope. Past answers and writing notes also take
the user's id, because they belong to one person within the workspace.
"""

from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Protocol

from .db import Scope, _connect, now_iso
from .sensitive import is_sensitive

FACT_FIELDS = ("label", "value", "unit", "period", "kind", "source_id", "page", "confidence",
               "status", "sensitive")
_EDIT_MARKING = {"label", "value"}

INR_PER_MILLION_PROMPT = 10.0
INR_PER_MILLION_COMPLETION = 25.0


class PieceLike(Protocol):
    page: int | None
    ordinal: int
    text: str


# ---------------------------------------------------------------- facts

def _row_to_fact(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "label": row["label"],
        "value": row["value"],
        "unit": row["unit"],
        "period": row["period"],
        "kind": row["kind"],
        "source_id": row["source_id"],
        "source_name": row["source_name"],
        "page": row["page"],
        "confidence": float(row["confidence"]),
        "status": row["status"],
        "sensitive": bool(row["sensitive"]),
        "edited": bool(row["edited"]),
        "source_deleted": bool(row["source_deleted"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


_FACT_SELECT = """
SELECT f.*, s.name AS source_name
FROM brain_facts f
LEFT JOIN data_sources s ON s.id = f.source_id AND s.workspace_id = f.workspace_id
"""


def list_facts(scope: Scope, *, include_rejected: bool = False) -> list[dict[str, Any]]:
    query = _FACT_SELECT + " WHERE f.workspace_id = ?"
    if not include_rejected:
        query += " AND f.status != 'rejected'"
    query += " ORDER BY f.source_id IS NULL, f.source_id, COALESCE(f.page, 0), f.rowid"
    with _connect() as conn:
        rows = conn.execute(query, (scope.workspace_id,)).fetchall()
    return [_row_to_fact(row) for row in rows]


def get_fact(scope: Scope, fact_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute(
            _FACT_SELECT + " WHERE f.workspace_id = ? AND f.id = ?", (scope.workspace_id, fact_id)
        ).fetchone()
    return _row_to_fact(row) if row else None


def _insert_fact(conn: sqlite3.Connection, scope: Scope, fields: dict[str, Any]) -> str:
    fact_id = uuid.uuid4().hex
    now = now_iso()
    conn.execute(
        """
        INSERT INTO brain_facts (
            id, workspace_id, label, value, unit, period, kind, source_id, page, confidence,
            status, sensitive, edited, source_deleted, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
        """,
        (
            fact_id,
            scope.workspace_id,
            str(fields["label"]).strip(),
            str(fields["value"]).strip(),
            fields.get("unit") or "none",
            fields.get("period") or "none",
            fields.get("kind") or "fact",
            fields.get("source_id"),
            fields.get("page"),
            float(fields.get("confidence", 1.0)),
            fields.get("status") or "suggested",
            int(bool(fields.get("sensitive", False))),
            now,
            now,
        ),
    )
    return fact_id


def create_fact(scope: Scope, **fields: Any) -> dict[str, Any]:
    with _connect() as conn:
        fact_id = _insert_fact(conn, scope, fields)
    created = get_fact(scope, fact_id)
    assert created is not None
    return created


def update_fact(scope: Scope, fact_id: str, changes: dict[str, Any]) -> dict[str, Any] | None:
    current = get_fact(scope, fact_id)
    if current is None:
        return None
    updates = {key: value for key, value in changes.items() if key in FACT_FIELDS}
    marks_edit = any(
        key in _EDIT_MARKING and str(value).strip() != current[key] for key, value in updates.items()
    ) or ("sensitive" in updates and bool(updates["sensitive"]) != bool(current["sensitive"]))
    if "sensitive" in updates:
        updates["sensitive"] = int(bool(updates["sensitive"]))
    for key in ("label", "value"):
        if key in updates:
            updates[key] = str(updates[key]).strip()
    if not updates:
        return current
    assignments = ", ".join(f"{key} = ?" for key in updates)
    params: list[Any] = [*updates.values(), now_iso()]
    with _connect() as conn:
        conn.execute(
            f"UPDATE brain_facts SET {assignments}, updated_at = ?"
            + (", edited = 1" if marks_edit else "")
            + " WHERE workspace_id = ? AND id = ?",
            (*params, scope.workspace_id, fact_id),
        )
    return get_fact(scope, fact_id)


def delete_fact(scope: Scope, fact_id: str) -> bool:
    with _connect() as conn:
        cursor = conn.execute(
            "DELETE FROM brain_facts WHERE workspace_id = ? AND id = ?", (scope.workspace_id, fact_id)
        )
    return cursor.rowcount > 0


def replace_source_facts(scope: Scope, source_id: str, facts: list[dict[str, Any]]) -> int:
    """Replace what the AI found in one document. Facts the user confirmed or edited stay."""
    with _connect() as conn:
        conn.execute(
            """
            DELETE FROM brain_facts WHERE workspace_id = ? AND source_id = ?
                AND edited = 0 AND status = 'suggested'
            """,
            (scope.workspace_id, source_id),
        )
        # Facts the user kept (confirmed, rejected, edited) are not added again.
        kept = {
            (str(label).strip().lower(), str(value).strip())
            for label, value in conn.execute(
                "SELECT label, value FROM brain_facts WHERE workspace_id = ? AND source_id = ?",
                (scope.workspace_id, source_id),
            )
        }
        added = 0
        for fields in facts:
            key = (str(fields.get("label", "")).strip().lower(), str(fields.get("value", "")).strip())
            if key in kept:
                continue
            kept.add(key)
            _insert_fact(conn, scope, {**fields, "source_id": source_id})
            added += 1
    return added


# ---------------------------------------------------------------- pieces

def replace_source_pieces(scope: Scope, source_id: str, pieces: list[PieceLike]) -> None:
    with _connect() as conn:
        conn.execute(
            "DELETE FROM brain_pieces WHERE workspace_id = ? AND source_id = ?",
            (scope.workspace_id, source_id),
        )
        conn.executemany(
            """
            INSERT INTO brain_pieces (id, workspace_id, source_id, page, ordinal, text)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (uuid.uuid4().hex, scope.workspace_id, source_id, piece.page, piece.ordinal, piece.text)
                for piece in pieces
            ],
        )


def count_pieces(scope: Scope, source_id: str) -> int:
    with _connect() as conn:
        return int(conn.execute(
            "SELECT COUNT(*) FROM brain_pieces WHERE workspace_id = ? AND source_id = ?",
            (scope.workspace_id, source_id),
        ).fetchone()[0])


_WORD = re.compile(r"[^\W_]+", re.UNICODE)


def search_pieces(
    scope: Scope, terms: list[str], *, limit: int = 6, max_chars: int = 8000
) -> list[dict[str, Any]]:
    """Pieces that share the most words with the terms, best first, within the caps."""
    words: list[str] = []
    for term in terms:
        for word in _WORD.findall(term.lower()):
            if word not in words and word not in {"and", "or", "not", "near"}:
                words.append(word)
    if not words:
        return []
    match = " OR ".join(f'"{word}"' for word in words)
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT p.id, p.source_id, p.page, p.text, s.name AS source_name
            FROM brain_pieces_fts
            JOIN brain_pieces p ON p.rowid = brain_pieces_fts.rowid
            LEFT JOIN data_sources s ON s.id = p.source_id AND s.workspace_id = p.workspace_id
            WHERE brain_pieces_fts MATCH ? AND p.workspace_id = ?
            ORDER BY bm25(brain_pieces_fts)
            LIMIT ?
            """,
            (match, scope.workspace_id, limit * 3),
        ).fetchall()
    found: list[dict[str, Any]] = []
    used = 0
    for row in rows:
        if len(found) >= limit or used + len(row["text"]) > max_chars:
            continue
        found.append(dict(row))
        used += len(row["text"])
    return found


# ---------------------------------------------------------------- document jobs

def upsert_job(scope: Scope, source_id: str, step: str, status: str, error: str | None = None) -> None:
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO document_jobs (workspace_id, source_id, step, status, error, attempts, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(source_id) DO UPDATE SET
                step = excluded.step, status = excluded.status, error = excluded.error,
                attempts = document_jobs.attempts + 1, updated_at = excluded.updated_at
            """,
            (scope.workspace_id, source_id, step, status, error, now_iso()),
        )


def get_job(scope: Scope, source_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM document_jobs WHERE workspace_id = ? AND source_id = ?",
            (scope.workspace_id, source_id),
        ).fetchone()
    return dict(row) if row else None


def delete_job(scope: Scope, source_id: str) -> None:
    with _connect() as conn:
        conn.execute(
            "DELETE FROM document_jobs WHERE workspace_id = ? AND source_id = ?",
            (scope.workspace_id, source_id),
        )


def pending_jobs(*, key_set: bool) -> list[tuple[Scope, str]]:
    """Jobs to run, in every workspace. Jobs waiting for a key count only once one is set."""
    statuses = ["queued", "running"] + (["waiting_for_key"] if key_set else [])
    marks = ", ".join("?" for _ in statuses)
    with _connect() as conn:
        rows = conn.execute(
            f"SELECT workspace_id, source_id FROM document_jobs WHERE status IN ({marks}) "
            "ORDER BY updated_at",
            statuses,
        ).fetchall()
    return [(Scope(row["workspace_id"], "brain-worker"), row["source_id"]) for row in rows]


def sources_without_job() -> list[tuple[Scope, str]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT s.workspace_id, s.id FROM data_sources s
            LEFT JOIN document_jobs j ON j.source_id = s.id
            WHERE j.source_id IS NULL AND s.workspace_id != ''
            """
        ).fetchall()
    return [(Scope(row[0], "brain-worker"), row[1]) for row in rows]


# ---------------------------------------------------------------- standing answers

def list_standing_answers(scope: Scope) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, question, answer, updated_at FROM standing_answers "
            "WHERE workspace_id = ? ORDER BY rowid",
            (scope.workspace_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def create_standing_answer(scope: Scope, question: str, answer: str) -> dict[str, Any]:
    answer_id = uuid.uuid4().hex
    with _connect() as conn:
        conn.execute(
            "INSERT INTO standing_answers (id, workspace_id, question, answer, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (answer_id, scope.workspace_id, question.strip(), answer.strip(), now_iso()),
        )
    return next(a for a in list_standing_answers(scope) if a["id"] == answer_id)


def update_standing_answer(
    scope: Scope, answer_id: str, question: str, answer: str
) -> dict[str, Any] | None:
    with _connect() as conn:
        cursor = conn.execute(
            "UPDATE standing_answers SET question = ?, answer = ?, updated_at = ? "
            "WHERE workspace_id = ? AND id = ?",
            (question.strip(), answer.strip(), now_iso(), scope.workspace_id, answer_id),
        )
    if cursor.rowcount == 0:
        return None
    return next(a for a in list_standing_answers(scope) if a["id"] == answer_id)


def delete_standing_answer(scope: Scope, answer_id: str) -> bool:
    with _connect() as conn:
        cursor = conn.execute(
            "DELETE FROM standing_answers WHERE workspace_id = ? AND id = ?",
            (scope.workspace_id, answer_id),
        )
    return cursor.rowcount > 0


def replace_standing_answers(scope: Scope, items: list[dict[str, str]]) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM standing_answers WHERE workspace_id = ?", (scope.workspace_id,))
        for item in items:
            conn.execute(
                "INSERT INTO standing_answers (id, workspace_id, question, answer, updated_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (item.get("id") or uuid.uuid4().hex, scope.workspace_id, item["question"].strip(),
                 item["answer"].strip(), now_iso()),
            )


# ---------------------------------------------------------------- past answers

def _row_to_past(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    item["edited_by_user"] = bool(item["edited_by_user"])
    item.pop("workspace_id", None)
    item.pop("user_id", None)
    return item


def list_past_answers(scope: Scope, user_id: str) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM past_answers WHERE workspace_id = ? AND user_id = ? "
            "ORDER BY created_at DESC, rowid DESC",
            (scope.workspace_id, user_id),
        ).fetchall()
    return [_row_to_past(row) for row in rows]


def add_past_answers(scope: Scope, user_id: str, items: list[dict[str, Any]]) -> int:
    now = now_iso()
    rows = [
        (uuid.uuid4().hex, scope.workspace_id, user_id, item.get("company"), item.get("role"),
         str(item["question"]).strip(), str(item["answer"]).strip(),
         int(bool(item.get("edited_by_user"))), item.get("url") or "", now,
         "typed" if item.get("source") == "typed" else "written")
        for item in items
        if str(item.get("answer") or "").strip() and str(item.get("question") or "").strip()
        # ID numbers typed into a form are not kept: they belong in the profile, marked sensitive.
        and not is_sensitive(str(item["question"]), str(item["answer"]))
    ]
    with _connect() as conn:
        # Submitting the same form again (or after a failed validation) replaces the earlier text.
        conn.executemany(
            "DELETE FROM past_answers WHERE workspace_id = ? AND user_id = ? AND url = ? AND question = ?",
            [(scope.workspace_id, user_id, row[8], row[5]) for row in rows if row[8]],
        )
        conn.executemany(
            """
            INSERT INTO past_answers (id, workspace_id, user_id, company, role, question, answer,
                edited_by_user, url, created_at, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
    return len(rows)


def update_past_answer(scope: Scope, user_id: str, answer_id: str, answer: str) -> dict[str, Any] | None:
    with _connect() as conn:
        cursor = conn.execute(
            "UPDATE past_answers SET answer = ?, edited_by_user = 1 "
            "WHERE workspace_id = ? AND user_id = ? AND id = ?",
            (answer.strip(), scope.workspace_id, user_id, answer_id),
        )
    if cursor.rowcount == 0:
        return None
    return next(a for a in list_past_answers(scope, user_id) if a["id"] == answer_id)


def delete_past_answer(scope: Scope, user_id: str, answer_id: str) -> bool:
    with _connect() as conn:
        cursor = conn.execute(
            "DELETE FROM past_answers WHERE workspace_id = ? AND user_id = ? AND id = ?",
            (scope.workspace_id, user_id, answer_id),
        )
    return cursor.rowcount > 0


def replace_past_answers(scope: Scope, user_id: str, items: list[dict[str, Any]]) -> None:
    with _connect() as conn:
        conn.execute(
            "DELETE FROM past_answers WHERE workspace_id = ? AND user_id = ?",
            (scope.workspace_id, user_id),
        )
    add_past_answers(scope, user_id, items)


def _words(text: str) -> set[str]:
    return {word for word in _WORD.findall(text.lower()) if len(word) > 2}


def similar_past_answers(
    scope: Scope, user_id: str, question: str, company: str | None, limit: int = 5
) -> list[dict[str, Any]]:
    wanted = _words(question)
    if not wanted:
        return []
    company_key = (company or "").strip().lower()
    scored = []
    for item in list_past_answers(scope, user_id):
        shared = len(wanted & _words(item["question"]))
        if shared == 0:
            continue
        same_company = bool(company_key) and (item["company"] or "").strip().lower() == company_key
        scored.append(((same_company, shared, item["edited_by_user"], item["created_at"]), item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _key, item in scored[:limit]]


# ---------------------------------------------------------------- writing notes

def get_writing_notes(scope: Scope, user_id: str) -> str:
    with _connect() as conn:
        row = conn.execute(
            "SELECT notes FROM user_writing_notes WHERE workspace_id = ? AND user_id = ?",
            (scope.workspace_id, user_id),
        ).fetchone()
    return row["notes"] if row else ""


def set_writing_notes(scope: Scope, user_id: str, notes: str) -> str:
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO user_writing_notes (workspace_id, user_id, notes, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(workspace_id, user_id) DO UPDATE SET
                notes = excluded.notes, updated_at = excluded.updated_at
            """,
            (scope.workspace_id, user_id, notes.strip(), now_iso()),
        )
    return notes.strip()


# ---------------------------------------------------------------- AI usage (app-wide)

def record_usage(name: str, prompt_tokens: int, completion_tokens: int) -> None:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO ai_usage (day, name, requests, prompt_tokens, completion_tokens)
            VALUES (?, ?, 1, ?, ?)
            ON CONFLICT(day, name) DO UPDATE SET
                requests = ai_usage.requests + 1,
                prompt_tokens = ai_usage.prompt_tokens + excluded.prompt_tokens,
                completion_tokens = ai_usage.completion_tokens + excluded.completion_tokens
            """,
            (day, name, prompt_tokens, completion_tokens),
        )


def usage_this_month() -> dict[str, Any]:
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    with _connect() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(requests), 0), COALESCE(SUM(prompt_tokens), 0), "
            "COALESCE(SUM(completion_tokens), 0) FROM ai_usage WHERE day LIKE ?",
            (f"{month}-%",),
        ).fetchone()
    requests, prompt, completion = int(row[0]), int(row[1]), int(row[2])
    estimated = (prompt * INR_PER_MILLION_PROMPT + completion * INR_PER_MILLION_COMPLETION) / 1_000_000
    return {
        "requests": requests,
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "estimated_inr": round(estimated, 4),
    }
