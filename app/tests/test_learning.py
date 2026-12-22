"""Answers the user typed into a submitted form are learned and used next time."""

from __future__ import annotations

import uuid

import pytest
from conftest import signed_in_client
from fakes import FakeSarvam

from auto_form import sarvam


@pytest.fixture(autouse=True)
def reset():
    sarvam.set_client(None)
    yield
    sarvam.set_client(None)


@pytest.fixture
def client():
    return signed_in_client(f"learn-{uuid.uuid4().hex[:8]}")


def save(client, *answers: dict, url: str = "https://jobs.example/a") -> dict:
    response = client.post("/api/v1/fill/answers", json={"url": url, "company": "Acme", "role": None,
                                                         "answers": list(answers)})
    assert response.status_code == 200, response.text
    return response.json()


def fill(client, *fields: dict) -> dict:
    response = client.post("/api/v1/fill", json={"url": "https://jobs.other/b", "title": "Apply",
                                                 "fields": list(fields)})
    assert response.status_code == 200, response.text
    return response.json()


def by_id(body: dict) -> dict:
    return {f["id"]: f for f in body["fills"]}


def test_typed_answer_is_saved_with_its_source(client) -> None:
    save(client, {"question": "Years of experience with Kafka?", "answer": "3", "source": "typed"})

    items = client.get("/api/v1/brain/past-answers").json()["items"]
    assert [(i["question"], i["answer"], i["source"]) for i in items] == [
        ("Years of experience with Kafka?", "3", "typed")]


def test_typed_answer_fills_the_same_question_next_time(client) -> None:
    save(client, {"question": "Years of experience with Kafka?", "answer": "3", "source": "typed"})

    body = fill(client, {"id": "k", "tag": "input", "label": "Years of experience with Kafka?"})

    assert by_id(body)["k"]["value"] == "3"
    assert by_id(body)["k"]["matchedKey"].startswith("past:")


def test_typed_option_answer_fills_dropdown(client) -> None:
    save(client, {"question": "How did you hear about us?", "answer": "LinkedIn", "source": "typed"})

    body = fill(client, {"id": "h", "tag": "select", "label": "How did you hear about us?",
                         "options": ["Referral", "LinkedIn", "Other"]})

    assert by_id(body)["h"]["value"] == "LinkedIn"


def test_profile_still_beats_a_typed_answer(client) -> None:
    client.put("/api/v1/profile", json={"values": {"email": "me@example.com"}})
    save(client, {"question": "Email", "answer": "old@example.com", "source": "typed"})

    body = fill(client, {"id": "e", "tag": "input", "type": "email", "label": "Email"})

    assert by_id(body)["e"]["value"] == "me@example.com"


def test_ai_written_answer_is_not_reused_as_a_value(client) -> None:
    save(client, {"question": "Why do you want to join us?", "answer": "Because Acme...", "source": "written"})

    body = fill(client, {"id": "w", "tag": "textarea", "label": "Why do you want to join us?"})

    assert "w" not in by_id(body)


def test_sensitive_typed_answers_are_not_kept(client) -> None:
    result = save(client, {"question": "PAN", "answer": "ABCDE1234F", "source": "typed"},
                  {"question": "City", "answer": "Pune", "source": "typed"})

    items = client.get("/api/v1/brain/past-answers").json()["items"]
    assert result["saved"] == 1 and [i["question"] for i in items] == ["City"]


def test_typed_declaration_is_not_filled_but_explained(client) -> None:
    save(client, {"question": "Will you require visa sponsorship?", "answer": "No", "source": "typed"})

    body = fill(client, {"id": "v", "tag": "radio_group", "label": "Will you require visa sponsorship?",
                         "options": ["Yes", "No"]})

    assert "v" not in by_id(body)
    reason = body["needsYou"][0]["reason"]
    assert '"No"' in reason and "Always answer this way" in reason


def test_typed_answers_reach_the_ai_as_known(client) -> None:
    save(client, {"question": "Years of experience with Kafka?", "answer": "3", "source": "typed"})
    fake = FakeSarvam([{"company": None, "role": None, "fields": [
        {"id": "k", "kind": "fact", "value": "3", "used": ["past:x"], "confidence": 0.9,
         "standing_answer_id": None}]}])
    sarvam.set_client(fake)
    past_id = client.get("/api/v1/brain/past-answers").json()["items"][0]["id"]
    fake.responses[0]["fields"][0]["used"] = [f"past:{past_id}"]

    body = fill(client, {"id": "k", "tag": "input", "label": "How many years have you worked with Kafka?"})

    assert "Years of experience with Kafka?" in fake.text_of_calls()
    assert by_id(body)["k"]["value"] == "3"
