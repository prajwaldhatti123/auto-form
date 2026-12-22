from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass

from auto_form import brain_db, db
from auto_form.main import app  # noqa: F401  (runs init_db on the test database)


@dataclass
class P:
    page: int | None
    ordinal: int
    text: str


def new_scope() -> db.Scope:
    return db.Scope(uuid.uuid4().hex, "tester")


def make_source(scope: db.Scope, name: str = "Offer letter") -> str:
    source = db.create_data_source(
        scope, name=name, original_filename="offer.pdf", stored_filename=f"{uuid.uuid4().hex}.pdf",
        extension=".pdf", kind="document", content_type="application/pdf", size_bytes=10,
        preview_text="", char_count=0,
    )
    return source["id"]


def fact(**overrides) -> dict:
    base = {"label": "Annual CTC", "value": "1800000", "unit": "INR", "period": "year",
            "kind": "fact", "source_id": None, "page": 2, "confidence": 0.9,
            "status": "suggested", "sensitive": False}
    return {**base, **overrides}


def test_facts_are_scoped_to_workspace() -> None:
    a, b = new_scope(), new_scope()
    brain_db.create_fact(a, **fact())

    assert [f["label"] for f in brain_db.list_facts(a)] == ["Annual CTC"]
    assert brain_db.list_facts(b) == []


def test_update_fact_marks_edited() -> None:
    scope = new_scope()
    created = brain_db.create_fact(scope, **fact())
    assert created["edited"] is False

    updated = brain_db.update_fact(scope, created["id"], {"value": "1900000"})

    assert updated is not None and updated["value"] == "1900000" and updated["edited"] is True
    assert brain_db.update_fact(new_scope(), created["id"], {"value": "1"}) is None


def test_status_change_alone_does_not_mark_edited() -> None:
    scope = new_scope()
    created = brain_db.create_fact(scope, **fact())

    updated = brain_db.update_fact(scope, created["id"], {"status": "confirmed"})

    assert updated["status"] == "confirmed" and updated["edited"] is False


def test_rejected_facts_hidden_unless_asked() -> None:
    scope = new_scope()
    brain_db.create_fact(scope, **fact(status="rejected"))

    assert brain_db.list_facts(scope) == []
    assert len(brain_db.list_facts(scope, include_rejected=True)) == 1


def test_replace_source_facts_keeps_edited_and_confirmed() -> None:
    scope = new_scope()
    source_id = make_source(scope)
    plain = brain_db.create_fact(scope, **fact(label="Plain", source_id=source_id))
    edited = brain_db.create_fact(scope, **fact(label="Edited", source_id=source_id))
    brain_db.update_fact(scope, edited["id"], {"value": "x"})
    brain_db.create_fact(scope, **fact(label="Confirmed", source_id=source_id, status="confirmed"))

    inserted = brain_db.replace_source_facts(scope, source_id, [fact(label="New", source_id=source_id)])

    labels = {f["label"] for f in brain_db.list_facts(scope)}
    assert inserted == 1
    assert labels == {"Edited", "Confirmed", "New"}
    assert plain["id"] not in {f["id"] for f in brain_db.list_facts(scope)}


def test_delete_source_keeps_edited_fact_marked_deleted() -> None:
    scope = new_scope()
    source_id = make_source(scope)
    brain_db.create_fact(scope, **fact(label="Plain", source_id=source_id))
    kept = brain_db.create_fact(scope, **fact(label="Kept", source_id=source_id, status="confirmed"))
    brain_db.replace_source_pieces(scope, source_id, [P(1, 0, "hello world")])
    brain_db.upsert_job(scope, source_id, "facts", "queued")

    db.delete_data_source(scope, source_id)

    facts = brain_db.list_facts(scope)
    assert [f["id"] for f in facts] == [kept["id"]]
    assert facts[0]["source_deleted"] is True
    assert brain_db.search_pieces(scope, ["hello"]) == []
    assert brain_db.get_job(scope, source_id) is None


def test_list_facts_includes_source_name() -> None:
    scope = new_scope()
    source_id = make_source(scope, "My offer")
    brain_db.create_fact(scope, **fact(source_id=source_id))

    assert brain_db.list_facts(scope)[0]["source_name"] == "My offer"


def test_search_pieces_ranks_and_caps_chars() -> None:
    scope = new_scope()
    source_id = make_source(scope)
    pieces = [P(i + 1, i, ("notice period " + "filler " * 210)[:1500]) for i in range(10)]
    pieces.append(P(11, 10, "nothing relevant here"))
    brain_db.replace_source_pieces(scope, source_id, pieces)

    found = brain_db.search_pieces(scope, ["notice", "period"])

    assert 1 <= len(found) <= 6
    assert sum(len(p["text"]) for p in found) <= 8000
    assert all("notice" in p["text"] for p in found)
    assert found[0]["source_name"] == "Offer letter"
    assert brain_db.search_pieces(new_scope(), ["notice"]) == []


def test_search_pieces_handles_quotes_and_odd_terms() -> None:
    scope = new_scope()
    brain_db.replace_source_pieces(scope, make_source(scope), [P(None, 0, 'He said "salary" twice')])

    assert len(brain_db.search_pieces(scope, ['"salary"', "AND", "*"])) == 1


def test_search_pieces_empty_terms_returns_empty() -> None:
    scope = new_scope()
    brain_db.replace_source_pieces(scope, make_source(scope), [P(None, 0, "text")])

    assert brain_db.search_pieces(scope, []) == []


def test_replace_source_pieces_replaces_old_ones() -> None:
    scope = new_scope()
    source_id = make_source(scope)
    brain_db.replace_source_pieces(scope, source_id, [P(None, 0, "old words")])
    brain_db.replace_source_pieces(scope, source_id, [P(None, 0, "new words")])

    assert brain_db.search_pieces(scope, ["old"]) == []
    assert len(brain_db.search_pieces(scope, ["new"])) == 1


def test_jobs_round_trip_and_pending() -> None:
    scope = new_scope()
    source_id = make_source(scope)
    brain_db.upsert_job(scope, source_id, "read", "queued")
    brain_db.upsert_job(scope, source_id, "facts", "failed", "boom")

    job = brain_db.get_job(scope, source_id)
    assert job["step"] == "facts" and job["status"] == "failed" and job["error"] == "boom"
    assert job["attempts"] == 2
    assert (scope, source_id) not in brain_db.pending_jobs(key_set=True)

    brain_db.upsert_job(scope, source_id, "read", "waiting_for_key")
    assert (scope, source_id) not in brain_db.pending_jobs(key_set=False)
    assert (scope.workspace_id, source_id) in {
        (s.workspace_id, sid) for s, sid in brain_db.pending_jobs(key_set=True)
    }


def test_standing_answers_crud() -> None:
    scope = new_scope()
    created = brain_db.create_standing_answer(scope, "Do you use AI?", "Yes, for spelling")

    updated = brain_db.update_standing_answer(scope, created["id"], "Do you use AI tools?", "No")

    assert updated["question"] == "Do you use AI tools?"
    assert [a["answer"] for a in brain_db.list_standing_answers(scope)] == ["No"]
    assert brain_db.delete_standing_answer(new_scope(), created["id"]) is False
    assert brain_db.delete_standing_answer(scope, created["id"]) is True


def answer(question: str, company: str | None = "Acme", edited: bool = False) -> dict:
    return {"company": company, "role": "Engineer", "question": question, "answer": "a",
            "edited_by_user": edited, "url": "https://x"}


def test_past_answers_are_per_user() -> None:
    scope = new_scope()
    brain_db.add_past_answers(scope, "u1", [answer("Why us?")])

    assert len(brain_db.list_past_answers(scope, "u1")) == 1
    assert brain_db.list_past_answers(scope, "u2") == []


def test_similar_past_answers_prefers_same_company_and_edited() -> None:
    scope = new_scope()
    brain_db.add_past_answers(scope, "u1", [
        answer("Why do you want to join us?", company="Other"),
        answer("Why do you want to join us?", company="Razorpay"),
        answer("Why do you want to join this team?", company="Other", edited=True),
        answer("What is your notice period?", company="Razorpay"),
    ])

    found = brain_db.similar_past_answers(scope, "u1", "Why do you want to join us?", "Razorpay")

    assert found[0]["company"] == "Razorpay" and "join" in found[0]["question"]
    assert "notice" not in found[-1]["question"] or len(found) == 4
    assert len(found) <= 5
    assert brain_db.similar_past_answers(scope, "u2", "Why join?", None) == []


def test_writing_notes_per_user() -> None:
    scope = new_scope()
    assert brain_db.get_writing_notes(scope, "u1") == ""

    brain_db.set_writing_notes(scope, "u1", "Short sentences.")

    assert brain_db.get_writing_notes(scope, "u1") == "Short sentences."
    assert brain_db.get_writing_notes(scope, "u2") == ""


def test_usage_this_month_estimates_cost() -> None:
    before = brain_db.usage_this_month()

    brain_db.record_usage("test-usage", 1_000_000, 1_000_000)

    after = brain_db.usage_this_month()
    assert after["requests"] == before["requests"] + 1
    assert round(after["estimated_inr"] - before["estimated_inr"], 6) == 35.0


def test_init_db_adds_tables_to_existing_db(tmp_path, monkeypatch) -> None:
    from test_migration import LEGACY

    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "UPLOADS_DIR", tmp_path / "uploads")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "auto_form.db")
    conn = sqlite3.connect(db.DB_PATH)
    conn.executescript(LEGACY)
    conn.close()

    db.init_db()

    conn = sqlite3.connect(db.DB_PATH)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master")}
    conn.close()
    for table in ("brain_facts", "brain_pieces", "brain_pieces_fts", "document_jobs",
                  "standing_answers", "past_answers", "user_writing_notes", "ai_usage"):
        assert table in tables
