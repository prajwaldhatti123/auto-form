"""Cases from the final branch review: each one failed before its fix."""

from __future__ import annotations

import uuid

import pytest
from conftest import signed_in_client
from fakes import FakeSarvam

from auto_form import brain_db, db, sarvam
from auto_form.fill_checks import ai_tells, check_value
from auto_form.models import FieldDescriptor


@pytest.fixture(autouse=True)
def reset():
    sarvam.set_client(None)
    yield
    sarvam.set_client(None)


@pytest.fixture
def client():
    return signed_in_client(f"review-{uuid.uuid4().hex[:8]}")


def scope_of(client) -> db.Scope:
    return db.Scope(client.headers["X-Workspace-Id"], "x")


def values(*fields: dict) -> dict:
    return {"company": None, "role": None, "fields": [
        {"kind": "fact", "value": None, "used": [], "confidence": 0.9, "standing_answer_id": None, **f}
        for f in fields
    ]}


def fill(client, *fields: dict, category_id: str | None = None) -> dict:
    response = client.post("/api/v1/fill", json={
        "url": "https://jobs.example/apply", "title": "Apply", "fields": list(fields), "categoryId": category_id,
    })
    assert response.status_code == 200, response.text
    return response.json()


def by_id(body: dict) -> dict:
    return {f["id"]: f for f in body["fills"]}


# C1 -----------------------------------------------------------------------------

def test_sensitive_category_values_never_sent(client) -> None:
    category = client.post("/api/v1/categories", json={"name": "Visa"}).json()
    for label, value in [("Passport number", "K1234567"), ("Date of birth", "1995-04-02"),
                         ("Bank account", "12345678901")]:
        assert client.post(f"/api/v1/categories/{category['id']}/fields",
                           json={"label": label, "value": value, "type": "text"}).status_code in (200, 201)
    fake = FakeSarvam([values({"id": "why", "kind": "unknown"})])
    sarvam.set_client(fake)

    body = fill(client, {"id": "why", "tag": "textarea", "label": "Why this country?"},
                {"id": "pp", "tag": "input", "label": "Passport number"}, category_id=category["id"])

    sent = fake.text_of_calls()
    assert "K1234567" not in sent and "1995-04-02" not in sent and "12345678901" not in sent
    assert by_id(body)["pp"]["value"] == "K1234567"  # still filled locally


# C2 -----------------------------------------------------------------------------

def test_model_cannot_flip_standing_answer_option(client) -> None:
    standing = brain_db.create_standing_answer(scope_of(client), "Do you need visa sponsorship?", "No")
    sarvam.set_client(FakeSarvam([values({"id": "visa", "kind": "declaration", "value": "Yes",
                                          "standing_answer_id": standing["id"]})]))

    body = fill(client, {"id": "visa", "tag": "radio_group", "label": "Will you need visa sponsorship?",
                         "options": ["Yes", "No"]})

    assert by_id(body)["visa"]["value"] == "No"


def test_model_cannot_tick_box_user_refused(client) -> None:
    standing = brain_db.create_standing_answer(scope_of(client), "Marketing consent", "No, I do not consent")
    sarvam.set_client(FakeSarvam([values({"id": "c", "kind": "declaration", "value": "checked",
                                          "standing_answer_id": standing["id"]})]))

    body = fill(client, {"id": "c", "tag": "checkbox", "label": "I consent to marketing emails"})

    assert by_id(body).get("c", {}).get("value") != "checked"


def test_unclear_standing_answer_for_options_needs_you(client) -> None:
    standing = brain_db.create_standing_answer(scope_of(client), "Visa sponsorship?", "Not right now")
    sarvam.set_client(FakeSarvam([values({"id": "visa", "kind": "declaration",
                                          "value": "I do not require sponsorship",
                                          "standing_answer_id": standing["id"]})]))

    body = fill(client, {"id": "visa", "tag": "select", "label": "Visa sponsorship",
                         "options": ["I require sponsorship", "I do not require sponsorship"]})

    assert "visa" not in by_id(body) and body["needsYou"][0]["id"] == "visa"


# I1 -----------------------------------------------------------------------------

def test_declarations_not_filled_by_plain_matching_without_ai(client) -> None:
    client.put("/api/v1/profile", json={"values": {"company": "Infosys"}})

    body = fill(client, {"id": "rel", "tag": "input", "label": "Do you have any relatives working at this company?"})

    assert "rel" not in by_id(body)
    assert body["needsYou"][0]["id"] == "rel"


# I2, I3 -------------------------------------------------------------------------

def test_phone_too_long_is_reshaped_not_cut() -> None:
    field = FieldDescriptor(id="p", tag="input", type="tel", max_length=10)

    assert check_value(field, "+91 98765 43210", "matched", []) == ("9876543210", None)


def test_email_too_long_is_rejected_not_cut() -> None:
    field = FieldDescriptor(id="e", tag="input", type="email", max_length=20)

    assert check_value(field, "priya.sharma@example.com", "matched", [])[0] is None


def test_date_with_min_is_not_a_number() -> None:
    field = FieldDescriptor(id="d", tag="input", type="date", min="2026-12-22")

    assert check_value(field, "2027-01-15", "fact", ["fact:1"]) == ("2027-01-15", None)


# I4 -----------------------------------------------------------------------------

def test_profile_beats_unchecked_fact(client) -> None:
    client.put("/api/v1/profile", json={"values": {"email": "me@example.com"}})
    brain_db.create_fact(scope_of(client), label="Email", value="hr@acme.com")

    body = fill(client, {"id": "e", "tag": "input", "type": "email", "label": "Email address"})

    assert by_id(body)["e"]["value"] == "me@example.com"


# I5 -----------------------------------------------------------------------------

def _source(scope: db.Scope) -> str:
    return db.create_data_source(
        scope, name="Offer", original_filename="o.md", stored_filename="o.md", extension=".md",
        kind="document", content_type="text/markdown", size_bytes=1, preview_text="", char_count=0)["id"]


def _fact(label: str, value: str) -> dict:
    return {"label": label, "value": value, "unit": "none", "period": "none", "kind": "fact",
            "page": None, "confidence": 0.9, "status": "suggested", "sensitive": False}


def test_read_again_keeps_review_decisions(client) -> None:
    scope = scope_of(client)
    source = _source(scope)
    brain_db.replace_source_facts(scope, source, [_fact("Notice period", "60 days"), _fact("Team", "Ops"),
                                                  _fact("Employee ID", "LP-0417")])
    by_label = {f["label"]: f for f in brain_db.list_facts(scope)}
    brain_db.update_fact(scope, by_label["Notice period"]["id"], {"status": "confirmed"})
    brain_db.update_fact(scope, by_label["Team"]["id"], {"status": "rejected"})
    brain_db.update_fact(scope, by_label["Employee ID"]["id"], {"sensitive": True})

    brain_db.replace_source_facts(scope, source, [_fact("Notice period", "60 days"), _fact("Team", "Ops"),
                                                  _fact("Employee ID", "LP-0417")])

    facts = brain_db.list_facts(scope, include_rejected=True)
    assert sorted(f["label"] for f in facts) == ["Employee ID", "Notice period", "Team"]
    states = {f["label"]: (f["status"], f["sensitive"]) for f in facts}
    assert states == {"Notice period": ("confirmed", False), "Team": ("rejected", False),
                      "Employee ID": ("suggested", True)}


# I6 -----------------------------------------------------------------------------

def test_sensitive_matched_field_not_sent_to_ai(client) -> None:
    brain_db.create_fact(scope_of(client), label="PAN", value="ABCDE1234F", sensitive=True)
    fake = FakeSarvam([values({"id": "why", "kind": "unknown"})])
    sarvam.set_client(fake)

    body = fill(client, {"id": "pan", "tag": "input", "label": "PAN"},
                {"id": "why", "tag": "textarea", "label": "Anything else?"})

    assert by_id(body)["pan"]["value"] == "ABCDE1234F"
    assert '"pan"' not in fake.text_of_calls()


def test_hidden_marker_is_never_a_value() -> None:
    field = FieldDescriptor(id="x", tag="input", type="text")

    assert check_value(field, "[hidden]", "fact", ["fact:1"])[0] is None


# Broken model output --------------------------------------------------------------

@pytest.mark.parametrize("reply", [
    {"foo": 1},
    {"company": None, "role": None, "fields": [{"id": "np", "kind": "fact", "value": "30 days", "used": 5,
                                                 "confidence": 1, "standing_answer_id": None}]},
    {"company": None, "role": None, "fields": "nope"},
])
def test_malformed_values_reply_falls_back(client, reply) -> None:
    brain_db.create_fact(scope_of(client), label="Notice period", value="30 days")
    sarvam.set_client(FakeSarvam([reply]))

    body = fill(client, {"id": "np", "tag": "input", "label": "Notice period"})

    assert body["aiStatus"] == "unavailable"
    assert by_id(body)["np"]["value"] == "30 days"


def test_curly_apostrophes_still_caught() -> None:
    assert "I'm thrilled" in ai_tells("I’m thrilled to apply")


def test_values_budget_grows_with_form(client) -> None:
    fake = FakeSarvam([values(*({"id": f"f{i}", "kind": "unknown"} for i in range(60)))])
    sarvam.set_client(fake)

    fill(client, *({"id": f"f{i}", "tag": "input", "label": f"Question {i}"} for i in range(60)))

    assert fake.calls[0]["max_tokens"] > 6000


# I8 (server side) -------------------------------------------------------------------

def test_same_answer_saved_twice_is_kept_once(client) -> None:
    payload = {"url": "https://jobs.example/apply", "company": "Kestrel", "role": None,
               "answers": [{"question": "Why us?", "answer": "First draft.", "edited": False}]}
    client.post("/api/v1/fill/answers", json=payload)
    payload["answers"][0].update(answer="Final text.", edited=True)
    client.post("/api/v1/fill/answers", json=payload)

    items = client.get("/api/v1/brain/past-answers").json()["items"]
    assert [(i["answer"], i["editedByUser"]) for i in items] == [("Final text.", True)]


@pytest.mark.parametrize("label", ["Visa type", "Visa expiry date", "Experience related to payments",
                                   "Offence code (traffic)"[:12]])
def test_ordinary_fields_are_not_declarations(label: str) -> None:
    from auto_form.fill_checks import DECLARATION_PATTERN

    assert not DECLARATION_PATTERN.search(label)


@pytest.mark.parametrize("label", ["Are you legally authorized to work in India?",
                                   "Do you require a work visa?", "Are you related to any employee of Kestrel?"])
def test_work_authorisation_and_relations_are_declarations(label: str) -> None:
    from auto_form.fill_checks import DECLARATION_PATTERN

    assert DECLARATION_PATTERN.search(label)


def test_extraction_masks_ids_before_sending() -> None:
    from auto_form.fact_extraction import extract_facts

    fake = FakeSarvam([{"facts": []}])
    extract_facts(fake, document_name="kyc.txt",
                  pages=["PAN: ABCDE1234F\nAadhaar 1234 5678 9012\nAccount number 123456789012\nCity: Pune"])

    sent = fake.text_of_calls()
    assert "ABCDE1234F" not in sent and "1234 5678 9012" not in sent and "123456789012" not in sent
    assert "Pune" in sent
