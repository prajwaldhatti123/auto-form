from __future__ import annotations

import pytest

from auto_form import sarvam
from auto_form.demo_ai import DemoSarvam


@pytest.fixture(autouse=True)
def clean():
    sarvam.set_client(None)
    yield
    sarvam.set_client(None)


def test_env_switch_returns_demo_client(monkeypatch) -> None:
    monkeypatch.setenv("AUTO_FORM_FAKE_SARVAM", "1")

    assert isinstance(sarvam.get_client(), DemoSarvam)


def test_no_switch_and_no_key_means_no_client(monkeypatch) -> None:
    monkeypatch.delenv("AUTO_FORM_FAKE_SARVAM", raising=False)

    assert sarvam.get_client() is None


def test_demo_writes_answers_for_long_text_and_leaves_declarations() -> None:
    fields = [
        {"id": "why", "question": "Why do you want to join us?", "tag": "textarea"},
        {"id": "ai", "question": "Are you using AI tools to fill this application?", "tag": "radio_group",
         "options": ["Yes", "No"]},
        {"id": "np", "question": "Notice period", "tag": "input", "hint": "30 days"},
    ]
    import json
    prompt = "Known about the applicant:\n" + json.dumps([{"id": "fact:1", "label": "Notice period",
                                                          "value": "30 days"}]) + "\n\nFields:\n" + json.dumps(fields)
    demo = DemoSarvam()

    values = demo.chat_json([{"role": "user", "content": prompt}], {}, name="fill_values", max_tokens=1)
    kinds = {f["id"]: f["kind"] for f in values["fields"]}

    assert kinds == {"why": "written", "ai": "declaration", "np": "fact"}
    written = demo.chat_json([{"role": "user", "content": 'Questions to answer:\n[{"id": "why", "question": "Why?"}]'}],
                             {}, name="fill_writing", max_tokens=1)
    assert written["answers"][0]["id"] == "why" and "—" not in written["answers"][0]["text"]


def test_demo_finds_label_value_lines_as_facts() -> None:
    reply = DemoSarvam().chat_json(
        [{"role": "user", "content": "--- page 1 ---\nNotice period: 30 days\nsome prose here\nCurrent CTC: 18 LPA"}],
        {}, name="facts", max_tokens=1)

    assert [(f["label"], f["value"], f["page"]) for f in reply["facts"]] == [
        ("Notice period", "30 days", 1), ("Current CTC", "18 LPA", 1)]


def test_demo_cannot_read_scans() -> None:
    with pytest.raises(sarvam.AIUnavailable):
        DemoSarvam().parse_document(b"x", "scan.png", timeout=1)
