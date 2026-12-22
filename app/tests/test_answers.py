from __future__ import annotations

import uuid

from conftest import signed_in_client


def new_client():
    return signed_in_client(f"answers-{uuid.uuid4().hex[:8]}")


def payload(*answers: dict) -> dict:
    return {"url": "https://jobs.example/apply", "company": "Razorpay", "role": "Engineer",
            "answers": list(answers)}


def test_answers_saved_for_current_user() -> None:
    client = new_client()

    response = client.post("/api/v1/fill/answers", json=payload(
        {"question": "Why us?", "answer": "Payments at scale.", "edited": False}))

    assert response.status_code == 200 and response.json() == {"saved": 1}
    items = client.get("/api/v1/brain/past-answers").json()["items"]
    assert items[0]["company"] == "Razorpay" and items[0]["url"] == "https://jobs.example/apply"
    assert items[0]["editedByUser"] is False


def test_edited_flag_stored() -> None:
    client = new_client()
    client.post("/api/v1/fill/answers", json=payload({"question": "Why us?", "answer": "Mine.", "edited": True}))

    assert client.get("/api/v1/brain/past-answers").json()["items"][0]["editedByUser"] is True


def test_empty_answers_ignored() -> None:
    client = new_client()

    response = client.post("/api/v1/fill/answers", json=payload(
        {"question": "Why us?", "answer": "   ", "edited": False}))

    assert response.json() == {"saved": 0}


def test_too_many_answers_rejected() -> None:
    client = new_client()
    many = [{"question": f"Q{i}", "answer": "a", "edited": False} for i in range(31)]

    assert client.post("/api/v1/fill/answers", json=payload(*many)).status_code == 422


def test_answers_need_login() -> None:
    client = new_client()
    client.cookies.clear()

    assert client.post("/api/v1/fill/answers", json=payload()).status_code == 401
