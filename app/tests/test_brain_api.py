from __future__ import annotations

import json
import uuid

import pytest
from conftest import signed_in_client

from auto_form import brain_db, db


@pytest.fixture
def client():
    return signed_in_client(f"brain-api-{uuid.uuid4().hex[:8]}")


def scope_of(client) -> db.Scope:
    return db.Scope(client.headers["X-Workspace-Id"], "x")


def test_manual_fact_is_confirmed(client) -> None:
    response = client.post("/api/v1/brain/facts", json={"label": "Notice period", "value": "30 days"})

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "confirmed" and body["kind"] == "fact" and body["sourceId"] is None
    assert [f["label"] for f in client.get("/api/v1/brain/facts").json()["items"]] == ["Notice period"]


def test_manual_sensitive_fact_detected(client) -> None:
    body = client.post("/api/v1/brain/facts", json={"label": "PAN", "value": "ABCDE1234F"}).json()

    assert body["sensitive"] is True


def test_patch_fact_value_sets_edited(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="CTC", value="1", status="suggested")

    response = client.patch(f"/api/v1/brain/facts/{fact['id']}", json={"value": "2", "status": "confirmed"})

    assert response.status_code == 200
    assert response.json()["edited"] is True and response.json()["status"] == "confirmed"


def test_patch_rejects_bad_status(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="CTC", value="1")

    assert client.patch(f"/api/v1/brain/facts/{fact['id']}", json={"status": "maybe"}).status_code == 422


def test_fact_routes_404_for_other_workspace(client) -> None:
    other = signed_in_client("brain-api-other")
    fact = brain_db.create_fact(scope_of(client), label="CTC", value="1")

    assert other.patch(f"/api/v1/brain/facts/{fact['id']}", json={"value": "2"}).status_code == 404
    assert other.delete(f"/api/v1/brain/facts/{fact['id']}").status_code == 404
    assert client.delete(f"/api/v1/brain/facts/{fact['id']}").status_code == 204


def test_facts_json_round_trip_and_dry_run(client) -> None:
    brain_db.create_fact(scope_of(client), label="CTC", value="1800000", unit="INR", period="year")
    text = client.get("/api/v1/brain/facts/json").json()["text"]
    document = json.loads(text)
    assert document["_instructions"] and document["facts"][0]["label"] == "CTC"

    document["facts"][0]["value"] = "1900000"
    document["facts"].append({"label": "City", "value": "Pune"})
    edited = json.dumps(document)

    dry = client.put("/api/v1/brain/facts/json", json={"text": edited, "dry_run": True}).json()
    assert dry["valid"] is True and dry["saved"] is False
    assert {(c["kind"], c["label"]) for c in dry["changes"]} == {("updated", "CTC"), ("added", "City")}
    assert client.get("/api/v1/brain/facts").json()["items"][0]["value"] == "1800000"

    saved = client.put("/api/v1/brain/facts/json", json={"text": edited}).json()
    assert saved["saved"] is True
    values = {f["label"]: f for f in client.get("/api/v1/brain/facts").json()["items"]}
    assert values["CTC"]["value"] == "1900000" and values["CTC"]["edited"] is True
    assert values["City"]["status"] == "confirmed"


def test_facts_json_removed_item_is_deleted(client) -> None:
    brain_db.create_fact(scope_of(client), label="Old", value="x")

    result = client.put("/api/v1/brain/facts/json", json={"text": '{"facts": []}'}).json()

    assert result["changes"] == [{"kind": "removed", "label": "Old"}]
    assert client.get("/api/v1/brain/facts").json()["items"] == []


def test_facts_json_reports_bad_kind(client) -> None:
    text = '{"facts": [{"label": "A", "value": "b", "kind": "opinion"}]}'

    result = client.put("/api/v1/brain/facts/json", json={"text": text}).json()

    assert result["valid"] is False
    assert result["errors"][0]["path"] == "facts[0].kind"


def test_facts_json_syntax_error_has_line(client) -> None:
    result = client.put("/api/v1/brain/facts/json", json={"text": '{\n"facts": [,]\n}'}).json()

    assert result["valid"] is False and result["errors"][0]["line"] == 2


def test_standing_answers_crud_and_json(client) -> None:
    created = client.post("/api/v1/brain/standing-answers",
                          json={"question": "Do you use AI tools?", "answer": "Yes, for spelling"})
    assert created.status_code == 201
    answer_id = created.json()["id"]

    updated = client.put(f"/api/v1/brain/standing-answers/{answer_id}",
                         json={"question": "Do you use AI tools?", "answer": "No"})
    assert updated.json()["answer"] == "No"

    text = client.get("/api/v1/brain/standing-answers/json").json()["text"]
    document = json.loads(text)
    document["answers"].append({"question": "Willing to relocate?", "answer": "Yes"})
    saved = client.put("/api/v1/brain/standing-answers/json", json={"text": json.dumps(document)}).json()
    assert saved["saved"] is True
    assert len(client.get("/api/v1/brain/standing-answers").json()["items"]) == 2

    assert client.delete(f"/api/v1/brain/standing-answers/{answer_id}").status_code == 204


def test_standing_answer_needs_both_parts(client) -> None:
    assert client.post("/api/v1/brain/standing-answers", json={"question": "", "answer": "x"}).status_code == 422


def test_past_answers_hidden_from_other_member(client) -> None:
    owner_id = client.get("/api/v1/auth/me").json()["id"]
    brain_db.add_past_answers(scope_of(client), owner_id, [
        {"company": "Acme", "role": "Dev", "question": "Why us?", "answer": "Because", "url": ""}
    ])
    member = signed_in_client(f"brain-member-{uuid.uuid4().hex[:8]}")
    member_name = member.get("/api/v1/auth/me").json()["username"]
    assert client.post("/api/v1/workspace/members", json={"username": member_name}).status_code == 201
    member.headers["X-Workspace-Id"] = client.headers["X-Workspace-Id"]

    assert len(client.get("/api/v1/brain/past-answers").json()["items"]) == 1
    assert member.get("/api/v1/brain/past-answers").json()["items"] == []


def test_past_answer_edit_marks_edited_and_json_round_trip(client) -> None:
    owner_id = client.get("/api/v1/auth/me").json()["id"]
    brain_db.add_past_answers(scope_of(client), owner_id, [
        {"company": "Acme", "role": "Dev", "question": "Why us?", "answer": "Because", "url": ""}
    ])
    item = client.get("/api/v1/brain/past-answers").json()["items"][0]

    edited = client.put(f"/api/v1/brain/past-answers/{item['id']}", json={"answer": "Because I use it"})
    assert edited.json()["editedByUser"] is True

    text = client.get("/api/v1/brain/past-answers/json").json()["text"]
    result = client.put("/api/v1/brain/past-answers/json", json={"text": text}).json()
    assert result["valid"] is True and result["changes"] == []


def test_writing_notes_round_trip(client) -> None:
    assert client.get("/api/v1/brain/writing-notes").json() == {"notes": ""}

    saved = client.put("/api/v1/brain/writing-notes", json={"notes": "Short sentences."})

    assert saved.json() == {"notes": "Short sentences."}


def test_writing_notes_too_long_rejected(client) -> None:
    assert client.put("/api/v1/brain/writing-notes", json={"notes": "x" * 2001}).status_code == 422


def test_ai_status_reports_key_and_never_the_key_itself(client, monkeypatch) -> None:
    from auto_form import sarvam

    sarvam.set_client(None)
    monkeypatch.setenv("SARVAM_API_KEY", "secret-123")

    response = client.get("/api/v1/ai/status")

    assert response.status_code == 200
    assert response.json()["keySet"] is True and response.json()["model"] == "sarvam-105b"
    assert "usageThisMonth" in response.json()
    assert "secret-123" not in response.text


def test_ai_status_without_key(client, monkeypatch) -> None:
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)

    assert client.get("/api/v1/ai/status").json()["keySet"] is False


def test_brain_routes_require_workspace(client) -> None:
    del client.headers["X-Workspace-Id"]

    assert client.get("/api/v1/brain/facts").status_code == 400
