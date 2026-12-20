from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .profile_fields import (
    BUILTIN_PROFILE_FIELDS,
    DEFAULT_PROFILE_VALUES,
    PROFILE_FIELD_TYPES,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("AUTO_FORM_DATA_DIR", BASE_DIR / "data")).resolve()
DB_PATH = DATA_DIR / "auto_form.db"
UPLOADS_DIR = DATA_DIR / "uploads"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS profile_fields (
    key TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    category TEXT NOT NULL,
    value TEXT NOT NULL DEFAULT '',
    type TEXT NOT NULL DEFAULT 'text',
    source_id TEXT,
    is_custom INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS category_fields (
    category_id TEXT NOT NULL,
    key TEXT NOT NULL,
    label TEXT NOT NULL,
    value TEXT NOT NULL DEFAULT '',
    type TEXT NOT NULL DEFAULT 'text',
    source_id TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (category_id, key)
);

CREATE TABLE IF NOT EXISTS data_sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    extension TEXT NOT NULL,
    kind TEXT NOT NULL,
    content_type TEXT,
    size_bytes INTEGER NOT NULL,
    status TEXT NOT NULL,
    preview_text TEXT NOT NULL DEFAULT '',
    char_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_events (
    id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
"""

_PROFILE_SELECT = """
SELECT
    pf.key,
    pf.label,
    pf.category,
    pf.value,
    pf.type,
    pf.source_id,
    pf.updated_at AS updated_at,
    ds.name AS source_name,
    ds.kind AS source_kind
FROM profile_fields pf
LEFT JOIN data_sources ds ON ds.id = pf.source_id
"""

_CATEGORY_SELECT = """
SELECT
    c.id,
    c.name,
    c.description,
    c.sort_order,
    c.created_at,
    c.updated_at,
    (SELECT COUNT(*) FROM category_fields cf WHERE cf.category_id = c.id) AS field_count
FROM categories c
"""

_CATEGORY_FIELD_SELECT = """
SELECT
    cf.key,
    cf.label,
    cf.value,
    cf.type,
    cf.source_id,
    ds.name AS source_name,
    ds.kind AS source_kind
FROM category_fields cf
LEFT JOIN data_sources ds ON ds.id = cf.source_id
WHERE cf.category_id = ?
ORDER BY cf.sort_order
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _row_to_activity(row: sqlite3.Row) -> dict[str, Any]:
    raw_metadata = row["metadata"]
    try:
        metadata = json.loads(raw_metadata) if raw_metadata else {}
    except json.JSONDecodeError:
        metadata = {}

    return {
        "id": row["id"],
        "event_type": row["event_type"],
        "title": row["title"],
        "description": row["description"],
        "metadata": metadata,
        "created_at": row["created_at"],
    }


def _row_to_source(row: sqlite3.Row, include_preview: bool = False) -> dict[str, Any]:
    source: dict[str, Any] = {
        "id": row["id"],
        "name": row["name"],
        "original_filename": row["original_filename"],
        "stored_filename": row["stored_filename"],
        "extension": row["extension"],
        "kind": row["kind"],
        "content_type": row["content_type"],
        "size_bytes": row["size_bytes"],
        "status": row["status"],
        "char_count": row["char_count"],
        "created_at": row["created_at"],
    }

    if include_preview:
        source["preview_text"] = row["preview_text"]

    return source


def _row_to_profile_field(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "key": row["key"],
        "label": row["label"],
        "category": row["category"],
        "value": row["value"],
        "type": row["type"] or "text",
        "source_id": row["source_id"],
        "source_name": row["source_name"],
        "source_kind": row["source_kind"],
    }


def _row_to_category_summary(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "field_count": int(row["field_count"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _row_to_category_field(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "key": row["key"],
        "label": row["label"],
        "value": row["value"],
        "type": row["type"] or "text",
        "source_id": row["source_id"],
        "source_name": row["source_name"],
        "source_kind": row["source_kind"],
    }


def _insert_activity(
    conn: sqlite3.Connection,
    event_type: str,
    title: str,
    description: str = "",
    metadata: dict[str, Any] | None = None,
    created_at: str | None = None,
) -> dict[str, Any]:
    event = {
        "id": uuid.uuid4().hex,
        "event_type": event_type,
        "title": title,
        "description": description,
        "metadata": metadata or {},
        "created_at": created_at or now_iso(),
    }
    conn.execute(
        """
        INSERT INTO activity_events (id, event_type, title, description, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            event["id"],
            event["event_type"],
            event["title"],
            event["description"],
            json.dumps(event["metadata"]),
            event["created_at"],
        ),
    )
    return event


def _slugify_label(label: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    return slug[:40] or "field"


def _next_category_field_key(conn: sqlite3.Connection, category_id: str, label: str) -> str:
    base = _slugify_label(label)
    key = base
    suffix = 2
    while conn.execute(
        "SELECT 1 FROM category_fields WHERE category_id = ? AND key = ?",
        (category_id, key),
    ).fetchone():
        key = f"{base}_{suffix}"
        suffix += 1
    return key


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

    with _connect() as conn:
        conn.executescript(_SCHEMA)

        columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(profile_fields)").fetchall()
        }
        added_type = "type" not in columns
        if added_type:
            conn.execute("ALTER TABLE profile_fields ADD COLUMN type TEXT NOT NULL DEFAULT 'text'")
        if "source_id" not in columns:
            conn.execute("ALTER TABLE profile_fields ADD COLUMN source_id TEXT")
        if "is_custom" not in columns:
            conn.execute(
                "ALTER TABLE profile_fields ADD COLUMN is_custom INTEGER NOT NULL DEFAULT 0"
            )
        if added_type:
            for key, _label, _category, field_type in BUILTIN_PROFILE_FIELDS:
                conn.execute(
                    "UPDATE profile_fields SET type = ? WHERE key = ?", (field_type, key)
                )

        profile_count = conn.execute("SELECT COUNT(*) FROM profile_fields").fetchone()[0]
        if profile_count == 0:
            now = now_iso()
            conn.executemany(
                """
                INSERT INTO profile_fields (
                    key, label, category, value, type, source_id, is_custom, sort_order, updated_at
                ) VALUES (?, ?, ?, ?, ?, NULL, 0, ?, ?)
                """,
                [
                    (
                        key,
                        label,
                        category,
                        DEFAULT_PROFILE_VALUES.get(key, ""),
                        field_type,
                        index,
                        now,
                    )
                    for index, (key, label, category, field_type) in enumerate(
                        BUILTIN_PROFILE_FIELDS
                    )
                ],
            )

        legacy_custom = conn.execute(
            "SELECT * FROM profile_fields WHERE is_custom = 1 ORDER BY sort_order"
        ).fetchall()
        if legacy_custom:
            now = now_iso()
            existing = conn.execute(
                "SELECT id FROM categories WHERE LOWER(name) = LOWER(?)", ("General",)
            ).fetchone()
            if existing:
                category_id = existing["id"]
            else:
                category_id = uuid.uuid4().hex
                conn.execute(
                    """
                    INSERT INTO categories (id, name, description, sort_order, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        category_id,
                        "General",
                        "Fields migrated from the original custom field list.",
                        0,
                        now,
                        now,
                    ),
                )
            next_order = int(
                conn.execute(
                    "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM category_fields WHERE category_id = ?",
                    (category_id,),
                ).fetchone()[0]
            )
            for row in legacy_custom:
                key = _next_category_field_key(conn, category_id, row["label"])
                conn.execute(
                    """
                    INSERT INTO category_fields (
                        category_id, key, label, value, type, source_id, sort_order, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        category_id,
                        key,
                        row["label"],
                        row["value"],
                        row["type"] or "text",
                        row["source_id"],
                        next_order,
                        now,
                    ),
                )
                next_order += 1
            conn.execute("DELETE FROM profile_fields WHERE is_custom = 1")

        activity_count = conn.execute("SELECT COUNT(*) FROM activity_events").fetchone()[0]
        if activity_count == 0:
            _insert_activity(
                conn,
                "workspace.initialized",
                "Workspace initialized",
                "Default profile loaded and ready for form filling.",
                {"profile_fields": len(BUILTIN_PROFILE_FIELDS)},
            )


def log_activity(
    event_type: str,
    title: str,
    description: str = "",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    with _connect() as conn:
        return _insert_activity(conn, event_type, title, description, metadata)


def list_activity(limit: int = 100) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM activity_events ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_row_to_activity(row) for row in rows]


def count_activity() -> int:
    with _connect() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM activity_events").fetchone()[0])


def get_profile() -> dict[str, Any]:
    with _connect() as conn:
        rows = conn.execute(
            f"{_PROFILE_SELECT} WHERE pf.is_custom = 0 ORDER BY pf.sort_order"
        ).fetchall()

    fields = [_row_to_profile_field(row) for row in rows]
    updated_at = max((row["updated_at"] for row in rows), default=None)
    return {"fields": fields, "updated_at": updated_at}


def get_profile_values() -> dict[str, str]:
    return {field["key"]: field["value"] for field in get_profile()["fields"]}


def update_profile(values: dict[str, str]) -> dict[str, Any]:
    if not values:
        return get_profile()

    now = now_iso()

    with _connect() as conn:
        rows = conn.execute(
            "SELECT key, label, value FROM profile_fields WHERE is_custom = 0"
        ).fetchall()
        existing = {row["key"]: row["value"] for row in rows}
        labels = {row["key"]: row["label"] for row in rows}

        unknown = sorted(set(values) - set(existing))
        if unknown:
            raise ValueError(f"Unknown profile fields: {', '.join(unknown)}")

        changed = [key for key, value in values.items() if existing.get(key, "") != value]

        if changed:
            conn.executemany(
                "UPDATE profile_fields SET value = ?, updated_at = ? WHERE key = ? AND is_custom = 0",
                [(values[key], now, key) for key in changed],
            )
            changed_labels = [labels[key] for key in changed]
            label_summary = ", ".join(changed_labels)
            _insert_activity(
                conn,
                "profile.updated",
                "Profile updated",
                f"Updated {len(changed)} field{'s' if len(changed) != 1 else ''}: {label_summary}",
                {"fields": changed},
                now,
            )

    return get_profile()


def list_categories() -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            f"{_CATEGORY_SELECT} ORDER BY c.sort_order, c.created_at"
        ).fetchall()
    return [_row_to_category_summary(row) for row in rows]


def get_category(category_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute(f"{_CATEGORY_SELECT} WHERE c.id = ?", (category_id,)).fetchone()
        if row is None:
            return None
        fields = [_row_to_category_field(field_row) for field_row in conn.execute(_CATEGORY_FIELD_SELECT, (category_id,)).fetchall()]

    category = _row_to_category_summary(row)
    category["fields"] = fields
    return category


def create_category(*, name: str, description: str = "") -> dict[str, Any]:
    name = name.strip()
    description = description.strip()
    if not name:
        raise ValueError("Category name cannot be empty.")

    now = now_iso()

    with _connect() as conn:
        duplicate = conn.execute(
            "SELECT 1 FROM categories WHERE LOWER(name) = LOWER(?)", (name,)
        ).fetchone()
        if duplicate:
            raise ValueError("A category with this name already exists.")

        category_id = uuid.uuid4().hex
        next_order = int(
            conn.execute("SELECT COALESCE(MAX(sort_order), -1) + 1 FROM categories").fetchone()[0]
        )
        conn.execute(
            """
            INSERT INTO categories (id, name, description, sort_order, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (category_id, name, description, next_order, now, now),
        )
        _insert_activity(
            conn,
            "category.created",
            "Category created",
            f'Created category "{name}".',
            {"category_id": category_id, "name": name},
            now,
        )

    category = get_category(category_id)
    if category is None:
        raise RuntimeError("Category was not stored")
    return category


def update_category(category_id: str, changes: dict[str, Any]) -> dict[str, Any]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
        if row is None:
            raise LookupError("Category not found.")

        updates: dict[str, Any] = {}

        if "name" in changes:
            name = str(changes["name"]).strip()
            if not name:
                raise ValueError("Category name cannot be empty.")
            duplicate = conn.execute(
                "SELECT 1 FROM categories WHERE LOWER(name) = LOWER(?) AND id != ?",
                (name, category_id),
            ).fetchone()
            if duplicate:
                raise ValueError("A category with this name already exists.")
            updates["name"] = name

        if "description" in changes:
            updates["description"] = str(changes["description"]).strip()

        if updates:
            now = now_iso()
            assignments = ", ".join(f"{column} = ?" for column in updates)
            conn.execute(
                f"UPDATE categories SET {assignments}, updated_at = ? WHERE id = ?",
                (*updates.values(), now, category_id),
            )
            final_name = str(updates.get("name", row["name"]))
            _insert_activity(
                conn,
                "category.updated",
                "Category updated",
                f'Updated category "{final_name}".',
                {"category_id": category_id, "fields": list(updates)},
                now,
            )

    category = get_category(category_id)
    if category is None:
        raise LookupError("Category not found.")
    return category


def delete_category(category_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
        if row is None:
            return None
        field_count = int(
            conn.execute(
                "SELECT COUNT(*) FROM category_fields WHERE category_id = ?", (category_id,)
            ).fetchone()[0]
        )
        conn.execute("DELETE FROM category_fields WHERE category_id = ?", (category_id,))
        conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        suffix = (
            f" and {field_count} field{'s' if field_count != 1 else ''}" if field_count else ""
        )
        _insert_activity(
            conn,
            "category.deleted",
            "Category deleted",
            f'Deleted category "{row["name"]}"{suffix}.',
            {"category_id": category_id, "name": row["name"], "field_count": field_count},
        )
    return {"id": category_id, "name": row["name"], "field_count": field_count}


def _ensure_source_exists(conn: sqlite3.Connection, source_id: str | None) -> None:
    if source_id is None:
        return
    row = conn.execute("SELECT 1 FROM data_sources WHERE id = ?", (source_id,)).fetchone()
    if row is None:
        raise ValueError("Linked data source not found.")


def create_category_field(
    category_id: str,
    *,
    label: str,
    value: str,
    field_type: str,
    source_id: str | None,
) -> dict[str, Any]:
    label = label.strip()
    if not label:
        raise ValueError("Label cannot be empty.")
    if field_type not in PROFILE_FIELD_TYPES:
        raise ValueError("Unsupported field type.")

    now = now_iso()

    with _connect() as conn:
        category_row = conn.execute(
            "SELECT id, name FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        if category_row is None:
            raise LookupError("Category not found.")
        _ensure_source_exists(conn, source_id)

        key = _next_category_field_key(conn, category_id, label)
        next_order = int(
            conn.execute(
                "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM category_fields WHERE category_id = ?",
                (category_id,),
            ).fetchone()[0]
        )
        conn.execute(
            """
            INSERT INTO category_fields (
                category_id, key, label, value, type, source_id, sort_order, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (category_id, key, label, value, field_type, source_id, next_order, now),
        )

        source_name = None
        if source_id is not None:
            source_row = conn.execute(
                "SELECT name FROM data_sources WHERE id = ?", (source_id,)
            ).fetchone()
            source_name = source_row["name"] if source_row else None

        description = f'Added "{label}" ({field_type}) to "{category_row["name"]}".'
        if source_name:
            description += f" Linked to {source_name}."
        _insert_activity(
            conn,
            "category.field.created",
            "Category field added",
            description,
            {
                "category_id": category_id,
                "category_name": category_row["name"],
                "key": key,
                "label": label,
                "type": field_type,
                "source_id": source_id,
            },
            now,
        )

    category = get_category(category_id)
    if category is None:
        raise LookupError("Category not found.")
    return category


def update_category_field(
    category_id: str, key: str, changes: dict[str, Any]
) -> dict[str, Any]:
    with _connect() as conn:
        category_row = conn.execute(
            "SELECT id, name FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        if category_row is None:
            raise LookupError("Category not found.")
        row = conn.execute(
            "SELECT * FROM category_fields WHERE category_id = ? AND key = ?",
            (category_id, key),
        ).fetchone()
        if row is None:
            raise LookupError("Category field not found.")

        updates: dict[str, Any] = {}
        if "label" in changes:
            label = str(changes["label"]).strip()
            if not label:
                raise ValueError("Label cannot be empty.")
            updates["label"] = label
        if "value" in changes:
            updates["value"] = str(changes["value"])
        if "type" in changes:
            field_type = str(changes["type"])
            if field_type not in PROFILE_FIELD_TYPES:
                raise ValueError("Unsupported field type.")
            updates["type"] = field_type
        if "source_id" in changes:
            source_id = changes["source_id"]
            _ensure_source_exists(conn, source_id)
            updates["source_id"] = source_id

        if updates:
            now = now_iso()
            assignments = ", ".join(f"{column} = ?" for column in updates)
            conn.execute(
                f"UPDATE category_fields SET {assignments}, updated_at = ? WHERE category_id = ? AND key = ?",
                (*updates.values(), now, category_id, key),
            )
            final_label = str(updates.get("label", row["label"]))
            final_source_id = updates.get("source_id", row["source_id"])
            _insert_activity(
                conn,
                "category.field.updated",
                "Category field updated",
                f'Updated {", ".join(updates)} for "{final_label}" in "{category_row["name"]}".',
                {
                    "category_id": category_id,
                    "category_name": category_row["name"],
                    "key": key,
                    "label": final_label,
                    "fields": list(updates),
                    "source_id": final_source_id,
                },
                now,
            )

    category = get_category(category_id)
    if category is None:
        raise LookupError("Category not found.")
    return category


def delete_category_field(category_id: str, key: str) -> dict[str, Any]:
    with _connect() as conn:
        category_row = conn.execute(
            "SELECT id, name FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        if category_row is None:
            raise LookupError("Category not found.")
        row = conn.execute(
            "SELECT key, label FROM category_fields WHERE category_id = ? AND key = ?",
            (category_id, key),
        ).fetchone()
        if row is None:
            raise LookupError("Category field not found.")

        conn.execute(
            "DELETE FROM category_fields WHERE category_id = ? AND key = ?", (category_id, key)
        )
        _insert_activity(
            conn,
            "category.field.deleted",
            "Category field deleted",
            f'Removed "{row["label"]}" from "{category_row["name"]}".',
            {
                "category_id": category_id,
                "category_name": category_row["name"],
                "key": key,
                "label": row["label"],
            },
        )

    category = get_category(category_id)
    if category is None:
        raise LookupError("Category not found.")
    return category


def list_data_sources(limit: int | None = None) -> list[dict[str, Any]]:
    query = "SELECT * FROM data_sources ORDER BY created_at DESC, rowid DESC"
    params: tuple[Any, ...] = ()
    if limit is not None:
        query += " LIMIT ?"
        params = (limit,)

    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_source(row) for row in rows]


def get_data_source(source_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM data_sources WHERE id = ?", (source_id,)).fetchone()
        if row is None:
            return None
        linked = [
            linked_row["label"]
            for linked_row in conn.execute(
                """
                SELECT cf.label
                FROM category_fields cf
                JOIN categories c ON c.id = cf.category_id
                WHERE cf.source_id = ?
                ORDER BY c.sort_order, cf.sort_order
                """,
                (source_id,),
            ).fetchall()
        ]

    source = _row_to_source(row, include_preview=True)
    source["linked_fields"] = linked
    return source


def create_data_source(
    *,
    name: str,
    original_filename: str,
    stored_filename: str,
    extension: str,
    kind: str,
    content_type: str | None,
    size_bytes: int,
    preview_text: str,
    char_count: int,
) -> dict[str, Any]:
    source_id = uuid.uuid4().hex
    now = now_iso()

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO data_sources (
                id, name, original_filename, stored_filename, extension, kind,
                content_type, size_bytes, status, preview_text, char_count,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_id,
                name,
                original_filename,
                stored_filename,
                extension,
                kind,
                content_type,
                size_bytes,
                "ready",
                preview_text,
                char_count,
                now,
                now,
            ),
        )

    source = get_data_source(source_id)
    if source is None:
        raise RuntimeError("Data source was not stored")
    return source


def delete_data_source(source_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM data_sources WHERE id = ?", (source_id,)).fetchone()
        if row is None:
            return None

        linked = [
            linked_row["label"]
            for linked_row in conn.execute(
                """
                SELECT cf.label
                FROM category_fields cf
                JOIN categories c ON c.id = cf.category_id
                WHERE cf.source_id = ?
                ORDER BY c.sort_order, cf.sort_order
                """,
                (source_id,),
            ).fetchall()
        ]
        if linked:
            conn.execute(
                "UPDATE category_fields SET source_id = NULL, updated_at = ? WHERE source_id = ?",
                (now_iso(), source_id),
            )
        conn.execute("DELETE FROM data_sources WHERE id = ?", (source_id,))

    source = _row_to_source(row)
    source["unlinked_fields"] = linked
    return source


def get_overview() -> dict[str, Any]:
    with _connect() as conn:
        data_sources = int(conn.execute("SELECT COUNT(*) FROM data_sources").fetchone()[0])
        categories = int(conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0])
        fill_requests = int(
            conn.execute(
                "SELECT COUNT(*) FROM activity_events WHERE event_type = 'fill.completed'"
            ).fetchone()[0]
        )
        activity_events = int(conn.execute("SELECT COUNT(*) FROM activity_events").fetchone()[0])
        profile_total = int(
            conn.execute("SELECT COUNT(*) FROM profile_fields WHERE is_custom = 0").fetchone()[0]
        )
        profile_filled = int(
            conn.execute(
                "SELECT COUNT(*) FROM profile_fields WHERE is_custom = 0 AND TRIM(value) != ''"
            ).fetchone()[0]
        )

    return {
        "stats": {
            "data_sources": data_sources,
            "categories": categories,
            "profile_filled": profile_filled,
            "profile_total": profile_total,
            "fill_requests": fill_requests,
            "activity_events": activity_events,
        },
        "recent_sources": list_data_sources(limit=4),
        "recent_activity": list_activity(limit=6),
    }
