"""Data saved by version 0.1.0 must survive, and go to the first account only."""

from __future__ import annotations

import sqlite3

from auto_form import accounts, db

LEGACY = """
CREATE TABLE profile_fields (key TEXT PRIMARY KEY, label TEXT NOT NULL, category TEXT NOT NULL,
    value TEXT NOT NULL DEFAULT '', type TEXT NOT NULL DEFAULT 'text', source_id TEXT,
    is_custom INTEGER NOT NULL DEFAULT 0, sort_order INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
CREATE TABLE categories (id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE activity_events (id TEXT PRIMARY KEY, event_type TEXT NOT NULL, title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '', metadata TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL);
INSERT INTO profile_fields VALUES ('city','City','Address','Oslo','text',NULL,0,10,'t');
INSERT INTO profile_fields VALUES ('pet','Pet','Custom','Cat','text',NULL,1,20,'t');
INSERT INTO categories VALUES ('c1','Visa','',0,'t','t');
INSERT INTO activity_events VALUES ('a1','workspace.initialized','Old','','{}','t');
"""


def test_legacy_data_goes_to_the_first_account(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "UPLOADS_DIR", tmp_path / "uploads")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "auto_form.db")
    conn = sqlite3.connect(db.DB_PATH)
    conn.executescript(LEGACY)
    conn.close()

    db.init_db()
    db.init_db()  # safe to run on every start

    assert (tmp_path / "auto_form.before-accounts.db").is_file()

    def scope_of(user):
        return db.Scope(accounts.list_workspaces(user["id"])[0]["id"], user["username"])

    first = scope_of(accounts.create_user("first", "password1"))
    second = scope_of(accounts.create_user("second", "password2"))

    profile = {f["key"]: f["value"] for f in db.get_profile(first)["fields"]}
    assert profile["city"] == "Oslo" and len(profile) == 13
    assert {c["name"] for c in db.list_categories(first)} == {"Visa", "General"}
    assert db.count_activity(first) == 2

    assert not any(f["value"] for f in db.get_profile(second)["fields"])
    assert db.list_categories(second) == []
