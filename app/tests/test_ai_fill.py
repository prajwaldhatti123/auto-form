from __future__ import annotations

import time
import uuid

import pytest
from conftest import signed_in_client
from fakes import FakeSarvam

from auto_form import brain_db, db, rates, sarvam
from auto_form.pieces import Piece
from auto_form.sarvam import AIUnavailable


@pytest.fixture(autouse=True)
def reset():
    sarvam.set_client(None)
    yield
    sarvam.set_client(None)
    rates.clear_cache()
    rates.set_rate_fetcher(lambda codes: {})


@pytest.fixture
def client():
    return signed_in_client(f"ai-fill-{uuid.uuid4().hex[:8]}")


def scope_of(client) -> db.Scope:
    return db.Scope(client.headers["X-Workspace-Id"], "x")


def user_id(client) -> str:
    return client.get("/api/v1/auth/me").json()["id"]


def values(*fields: dict, company: str | None = "Razorpay", role: str | None = "Engineer") -> dict:
    return {"company": company, "role": role, "fields": [
        {"kind": "fact", "value": None, "used": [], "confidence": 0.9, "standing_answer_id": None, **f}
        for f in fields
    ]}


def writing(*answers: dict) -> dict:
    return {"answers": [{"used": [], **a} for a in answers]}


def fill(client, *fields: dict, context: str = "") -> dict:
    response = client.post("/api/v1/fill", json={
        "url": "https://jobs.example/apply", "title": "Apply at Razorpay", "fields": list(fields),
        "context": context,
    })
    assert response.status_code == 200, response.text
    return response.json()


def by_id(body: dict) -> dict:
    return {f["id"]: f for f in body["fills"]}


LPA = {"id": "ctc", "tag": "input", "type": "text", "label": "Expected CTC (LPA)"}
WHY = {"id": "why", "tag": "textarea", "label": "Why do you want to join us?", "maxLength": 600}
AI_Q = {"id": "ai", "tag": "radio_group", "label": "Are you using AI tools to fill this application?",
        "options": ["Yes", "No"]}


def test_salary_converted_to_lpa(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="Annual CTC", value="1800000", unit="INR",
                                period="year", status="confirmed")
    fake = FakeSarvam([values({"id": "ctc", "kind": "converted", "value": "18",
                               "used": [f"fact:{fact['id']}"]})])
    sarvam.set_client(fake)

    body = fill(client, LPA)

    assert body["aiStatus"] == "ok"
    assert by_id(body)["ctc"]["value"] == "18" and by_id(body)["ctc"]["kind"] == "converted"
    assert body["company"] == "Razorpay"
    assert "Annual CTC" in fake.text_of_calls() and "1800000" in fake.text_of_calls()


def test_plain_value_replaced_by_ai_conversion(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="Expected CTC", value="1800000", status="confirmed")
    sarvam.set_client(FakeSarvam([values({"id": "ctc", "kind": "converted", "value": "18",
                                          "used": [f"fact:{fact['id']}"]})]))

    assert by_id(fill(client, LPA))["ctc"]["value"] == "18"


def test_written_answer_returned_and_uses_context(client) -> None:
    brain_db.create_fact(scope_of(client), label="Project", value="Built a payments dashboard",
                         kind="story", status="confirmed")
    text = "I've built payment dashboards for two years, and your UPI tooling is where I want to go next."
    fake = FakeSarvam([values({"id": "why", "kind": "written"}), writing({"id": "why", "text": text})])
    sarvam.set_client(fake)

    body = fill(client, WHY, context="We are hiring for UPI payments tooling")

    assert by_id(body)["why"]["value"] == text and by_id(body)["why"]["kind"] == "written"
    assert [c["name"] for c in fake.calls] == ["fill_values", "fill_writing"]
    writing_text = "\n".join(m["content"] for m in fake.calls[1]["messages"])
    assert "UPI payments tooling" in writing_text and "payments dashboard" in writing_text
    assert "passionate about" in writing_text  # the banned list is in the rules


def test_ai_tells_trigger_one_rewrite(client) -> None:
    clean = "I've shipped two payment tools and I'd like to build more here."
    fake = FakeSarvam([
        values({"id": "why", "kind": "written"}),
        writing({"id": "why", "text": "I am passionate about payments."}),
        writing({"id": "why", "text": clean}),
    ])
    sarvam.set_client(fake)

    body = fill(client, WHY)

    assert by_id(body)["why"]["value"] == clean and by_id(body)["why"]["needsReview"] is False
    assert [c["name"] for c in fake.calls] == ["fill_values", "fill_writing", "fill_rewrite"]


def test_rewrite_still_bad_marks_needs_review(client) -> None:
    sarvam.set_client(FakeSarvam([
        values({"id": "why", "kind": "written"}),
        writing({"id": "why", "text": "I am passionate about payments."}),
        writing({"id": "why", "text": "I'm thrilled — truly."}),
    ]))

    fill_ = by_id(fill(client, WHY))["why"]

    assert fill_["needsReview"] is True and fill_["value"] == "I'm thrilled — truly."


def test_written_answer_trimmed_to_max_length(client) -> None:
    long = "First sentence here. " * 40
    sarvam.set_client(FakeSarvam([
        values({"id": "why", "kind": "written"}),
        writing({"id": "why", "text": long}),
        writing({"id": "why", "text": long}),
    ]))

    assert len(by_id(fill(client, WHY))["why"]["value"]) <= 600


def test_declaration_without_standing_answer_needs_you(client) -> None:
    sarvam.set_client(FakeSarvam([values({"id": "ai", "kind": "fact", "value": "No",
                                          "used": ["profile:email"]})]))

    body = fill(client, AI_Q)

    assert "ai" not in by_id(body)
    assert body["needsYou"] == [{"id": "ai", "reason": "Answer this yourself, or save a standing answer for it."}]


def test_declaration_uses_standing_answer_option(client) -> None:
    standing = brain_db.create_standing_answer(scope_of(client), "Do you use AI tools?",
                                               "Yes, for grammar checks")
    sarvam.set_client(FakeSarvam([values({"id": "ai", "kind": "declaration", "value": "yes",
                                          "standing_answer_id": standing["id"]})]))

    fill_ = by_id(fill(client, AI_Q))["ai"]

    assert fill_["value"] == "Yes" and fill_["kind"] == "declaration"


def test_declaration_text_field_uses_standing_answer_text(client) -> None:
    standing = brain_db.create_standing_answer(scope_of(client), "Visa sponsorship?", "No, I'm an Indian citizen")
    field = {"id": "visa", "tag": "input", "type": "text", "label": "Do you need visa sponsorship?"}
    sarvam.set_client(FakeSarvam([values({"id": "visa", "kind": "declaration", "value": None,
                                          "standing_answer_id": standing["id"]})]))

    assert by_id(fill(client, field))["visa"]["value"] == "No, I'm an Indian citizen"


def test_unknown_standing_answer_id_ignored(client) -> None:
    sarvam.set_client(FakeSarvam([values({"id": "ai", "kind": "declaration", "value": "Yes",
                                          "standing_answer_id": "made-up"})]))

    body = fill(client, AI_Q)

    assert "ai" not in by_id(body) and body["needsYou"][0]["id"] == "ai"


def test_fields_with_current_value_never_returned(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="Expected CTC", value="1800000")
    fake = FakeSarvam([values({"id": "ctc", "kind": "converted", "value": "18",
                               "used": [f"fact:{fact['id']}"]})])
    sarvam.set_client(fake)

    body = fill(client, {**LPA, "currentValue": "20"})

    assert body["fills"] == [] and fake.calls == []


def test_option_answer_mapped_to_exact_option(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="Notice period", value="30 days")
    notice = {"id": "np", "tag": "select", "label": "Notice period",
              "options": ["Immediate", "30 days", "60 days"]}
    sarvam.set_client(FakeSarvam([values({"id": "np", "value": "30 DAYS ", "used": [f"fact:{fact['id']}"]})]))

    assert by_id(fill(client, notice))["np"]["value"] == "30 days"


def test_invalid_ai_value_keeps_plain_value(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="Notice period", value="30 days")
    notice = {"id": "np", "tag": "input", "type": "text", "label": "Notice period"}
    sarvam.set_client(FakeSarvam([values({"id": "np", "value": "45 days", "used": ["context"]})]))

    fill_ = by_id(fill(client, notice))["np"]

    assert fill_["value"] == "30 days" and fill_["kind"] == "matched"
    assert fill_["matchedKey"] == f"fact:{fact['id']}"


def test_unknown_field_needs_you(client) -> None:
    field = {"id": "gpa", "tag": "input", "type": "text", "label": "Undergraduate GPA"}
    sarvam.set_client(FakeSarvam([values({"id": "gpa", "kind": "unknown"})]))

    body = fill(client, field)

    assert body["needsYou"] == [{"id": "gpa", "reason": "Not in your brain."}]


def test_fill_falls_back_when_ai_breaks(client) -> None:
    brain_db.create_fact(scope_of(client), label="Notice period", value="30 days")
    notice = {"id": "np", "tag": "input", "type": "text", "label": "Notice period"}
    sarvam.set_client(FakeSarvam([AIUnavailable("Sarvam credits are used up.")]))

    body = fill(client, notice)

    assert by_id(body)["np"]["value"] == "30 days"
    assert body["aiStatus"] == "unavailable" and body["aiMessage"] == "Sarvam credits are used up."


def test_writing_failure_gives_partial(client) -> None:
    fact = brain_db.create_fact(scope_of(client), label="Annual CTC", value="1800000")
    sarvam.set_client(FakeSarvam([
        values({"id": "ctc", "kind": "converted", "value": "18", "used": [f"fact:{fact['id']}"]},
               {"id": "why", "kind": "written"}),
        AIUnavailable("The AI took too long to answer."),
    ]))

    body = fill(client, LPA, WHY)

    assert body["aiStatus"] == "partial" and by_id(body)["ctc"]["value"] == "18"
    assert "why" not in by_id(body)
    assert body["needsYou"] == [{"id": "why", "reason": "The AI could not write this answer in time."}]


def test_no_key_gives_off_and_plain_only(client, monkeypatch) -> None:
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)

    body = fill(client, {"id": "e", "tag": "input", "type": "email", "label": "Email"})

    assert body["aiStatus"] == "off"


def test_fill_prompt_never_contains_sensitive_values(client) -> None:
    scope = scope_of(client)
    brain_db.create_fact(scope, label="PAN", value="ABCDE1234F", sensitive=True)
    brain_db.create_fact(scope, label="Bank account", value="9876543210123", sensitive=True)
    source = db.create_data_source(
        scope, name="Form 16", original_filename="f16.pdf", stored_filename="x.pdf", extension=".pdf",
        kind="document", content_type="application/pdf", size_bytes=1, preview_text="", char_count=0)
    brain_db.replace_source_pieces(scope, source["id"], [
        Piece(1, 0, "Employee PAN ABCDE1234F salary account 9876543210123 notice period 30 days")])
    fake = FakeSarvam([values({"id": "np", "kind": "unknown"}, {"id": "pan", "kind": "unknown"})])
    sarvam.set_client(fake)

    body = fill(client, {"id": "np", "tag": "input", "label": "Notice period"},
                {"id": "pan", "tag": "input", "label": "PAN"}, context="PAN ABCDE1234F please")

    sent = fake.text_of_calls()
    assert "ABCDE1234F" not in sent and "9876543210123" not in sent
    assert "notice period 30 days" in sent  # the rest of the piece still goes
    assert by_id(body)["pan"]["value"] == "ABCDE1234F"  # filled locally by plain matching


def test_rates_given_to_model_for_usd_field(client) -> None:
    rates.set_rate_fetcher(lambda codes: {"USD": 0.012})
    fake = FakeSarvam([values({"id": "usd", "kind": "unknown"})])
    sarvam.set_client(fake)

    fill(client, {"id": "usd", "tag": "input", "label": "Expected salary (USD per year)"})

    assert "USD" in fake.text_of_calls() and "0.012" in fake.text_of_calls()


def test_past_answers_offered_to_writing_call(client) -> None:
    brain_db.add_past_answers(scope_of(client), user_id(client), [
        {"company": "Razorpay", "role": "Engineer", "question": "Why do you want to join us?",
         "answer": "Because payments at your scale are hard and fun.", "edited_by_user": True, "url": ""}])
    fake = FakeSarvam([values({"id": "why", "kind": "written"}), writing({"id": "why", "text": "Sure."})])
    sarvam.set_client(fake)

    fill(client, WHY)

    assert "payments at your scale are hard and fun" in "\n".join(
        m["content"] for m in fake.calls[1]["messages"])


def test_writing_notes_reach_writing_call(client) -> None:
    brain_db.set_writing_notes(scope_of(client), user_id(client), "Mention I'm based in Pune.")
    fake = FakeSarvam([values({"id": "why", "kind": "written"}), writing({"id": "why", "text": "Sure."})])
    sarvam.set_client(fake)

    fill(client, WHY)

    assert "based in Pune" in "\n".join(m["content"] for m in fake.calls[1]["messages"])


def test_deadline_respected(client, monkeypatch) -> None:
    monkeypatch.setenv("AUTO_FORM_AI_TIMEOUT_SECONDS", "1")
    sarvam.set_client(FakeSarvam([values({"id": "ctc", "kind": "unknown"})], delay=5))

    started = time.monotonic()
    body = fill(client, LPA)

    assert time.monotonic() - started < 3
    assert body["aiStatus"] == "unavailable"


def test_fill_activity_logs_ai_status(client) -> None:
    sarvam.set_client(FakeSarvam([AIUnavailable("x")]))
    fill(client, LPA)

    event = client.get("/api/v1/activity").json()["items"][0]
    assert event["metadata"]["ai_status"] == "unavailable"


def test_plain_fallback_must_fit_the_field(client) -> None:
    brain_db.create_fact(scope_of(client), label="Fixed pay", value="1550000 INR per year")
    field = {"id": "fixed", "tag": "input", "type": "number", "label": "Fixed pay per month (INR)"}
    sarvam.set_client(FakeSarvam([values({"id": "fixed", "kind": "unknown"})]))

    body = fill(client, field)

    assert "fixed" not in by_id(body)
    assert body["needsYou"] == [{"id": "fixed", "reason": "Found a value, but not in the format this field needs."}]
