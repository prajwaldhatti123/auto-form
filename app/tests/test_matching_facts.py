from __future__ import annotations

import uuid

from conftest import signed_in_client

from auto_form import brain_db, db
from auto_form.matching import brain_candidates


def new_client():
    return signed_in_client(f"match-{uuid.uuid4().hex[:8]}")


def scope_of(client) -> db.Scope:
    return db.Scope(client.headers["X-Workspace-Id"], "x")


def fill(client, *fields: dict, **extra) -> dict:
    response = client.post("/api/v1/fill", json={"url": "https://jobs.example/apply", "title": "Apply",
                                                  "fields": list(fields), **extra})
    assert response.status_code == 200, response.text
    return response.json()


def field(fid: str, label: str, **extra) -> dict:
    return {"id": fid, "tag": "input", "type": "text", "label": label, **extra}


def test_fact_label_matches_field() -> None:
    client = new_client()
    fact = brain_db.create_fact(scope_of(client), label="Notice period", value="30 days", status="confirmed")

    fills = fill(client, field("f1", "Notice period"))["fills"]

    assert fills == [{"id": "f1", "value": "30 days", "matchedKey": f"fact:{fact['id']}",
                      "label": "Notice period", "fieldType": "text", "kind": "matched",
                      "needsReview": False}]


def test_suggested_fact_also_matches() -> None:
    client = new_client()
    brain_db.create_fact(scope_of(client), label="Current employer", value="Acme")

    assert fill(client, field("f1", "Current employer"))["fills"][0]["value"] == "Acme"


def test_sensitive_fact_filled_by_plain_match() -> None:
    client = new_client()
    brain_db.create_fact(scope_of(client), label="PAN", value="ABCDE1234F", sensitive=True)

    assert fill(client, field("f1", "PAN number"))["fills"][0]["value"] == "ABCDE1234F"


def test_rejected_fact_ignored() -> None:
    client = new_client()
    brain_db.create_fact(scope_of(client), label="Notice period", value="30 days", status="rejected")

    assert fill(client, field("f1", "Notice period"))["fills"] == []


def test_field_with_current_value_not_matched() -> None:
    client = new_client()
    brain_db.create_fact(scope_of(client), label="Notice period", value="30 days")

    assert fill(client, field("f1", "Notice period", currentValue="60 days"))["fills"] == []


def test_old_field_shape_still_accepted() -> None:
    client = new_client()
    body = fill(client, {"id": "f1", "tag": "input", "label": "Email"})

    assert body["aiStatus"] == "off" and body["needsYou"] == []


def test_radio_group_and_checkbox_tags_accepted() -> None:
    client = new_client()

    fill(client,
         {"id": "r1", "tag": "radio_group", "label": "Are you using AI?", "options": ["Yes", "No"]},
         {"id": "c1", "tag": "checkbox", "label": "I confirm", "maxLength": 10, "helpText": "Tick"},
         context="Job description " * 3000, pageHeading="Apply")


def test_context_is_cut_to_limit() -> None:
    from auto_form.models import FillRequest

    request = FillRequest(fields=[], context="x" * 25_000)

    assert len(request.context) == 20_000


def test_brain_candidates_carry_fact_ids_and_sensitivity() -> None:
    facts = [
        {"id": "a", "label": "PAN", "value": "ABCDE1234F", "status": "suggested", "sensitive": True,
         "source_id": "s", "kind": "fact"},
        {"id": "b", "label": "Old", "value": "x", "status": "rejected", "sensitive": False,
         "source_id": None, "kind": "fact"},
    ]

    candidates = brain_candidates([], [], facts)

    assert [c["key"] for c in candidates] == ["fact:a"]
    assert candidates[0]["sensitive"] is True and candidates[0]["is_custom"] is True
