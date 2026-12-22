from __future__ import annotations

import json

import pytest
from conftest import signed_in_client

from auto_form.category_templates import TEMPLATES
from auto_form.json_edit import JsonProblems, _value_problem, read_category
from auto_form.profile_fields import PROFILE_FIELD_TYPES

client = signed_in_client("json-tests")


def problems(text: str) -> list[dict]:
    with pytest.raises(JsonProblems) as caught:
        read_category(text)
    return caught.value.errors


def test_templates_are_well_formed() -> None:
    assert len({t["id"] for t in TEMPLATES}) == len(TEMPLATES) >= 25
    assert len({t["name"].lower() for t in TEMPLATES}) == len(TEMPLATES)
    for template in TEMPLATES:
        labels = [f["label"].lower() for f in template["fields"]]
        assert len(set(labels)) == len(labels), template["id"]
        # Each template must itself pass the JSON check.
        read_category(json.dumps({k: template[k] for k in ("name", "description", "fields")}))
        assert all(f["type"] in PROFILE_FIELD_TYPES for f in template["fields"])


def test_create_from_template() -> None:
    listed = client.get("/api/v1/category-templates").json()["items"]
    template = next(t for t in listed if t["id"] == "vc-application")
    created = client.post(
        "/api/v1/categories", json={"name": "Seed round", "template_id": "vc-application"}
    )
    assert created.status_code == 201
    fields = created.json()["fields"]
    assert [f["label"] for f in fields] == [f["label"] for f in template["fields"]]
    assert all(f["value"] == "" for f in fields)
    missing = client.post("/api/v1/categories", json={"name": "x", "template_id": "nope"})
    assert missing.status_code == 404


def test_category_json_round_trip_and_edit_keeps_links() -> None:
    source = client.post(
        "/api/v1/data-sources", files={"file": ("cv.txt", b"cv", "text/plain")}
    ).json()["id"]
    category_id = client.post("/api/v1/categories", json={"name": "Round trip"}).json()["id"]
    base = f"/api/v1/categories/{category_id}"
    for label, extra in [("Résumé", {"source_id": source}), ("Old", {}), ("Same", {}), ("Same", {})]:
        client.post(f"{base}/fields", json={"label": label, "value": "v", **extra})

    text = client.get(f"{base}/json").json()["text"]
    assert "_instructions" in text and "Résumé" in text
    unchanged = client.put(f"{base}/json", json={"text": text}).json()
    assert unchanged["valid"] and unchanged["changes"] == []

    document = json.loads(text)
    document["fields"][0]["value"] = "new"
    del document["fields"][1]
    document["fields"].append({"label": "Years", "type": "number", "value": 7})
    edited = json.dumps(document)

    preview = client.put(f"{base}/json", json={"text": edited, "dry_run": True}).json()
    assert preview["valid"] and not preview["saved"]
    assert sorted((c["kind"], c["label"]) for c in preview["changes"]) == [
        ("added", "Years"),
        ("removed", "Old"),
        ("updated", "Résumé"),
    ]
    assert len(client.get(base).json()["fields"]) == 4

    assert client.put(f"{base}/json", json={"text": edited}).json()["saved"]
    fields = client.get(base).json()["fields"]
    assert [(f["label"], f["value"]) for f in fields] == [
        ("Résumé", "new"), ("Same", "v"), ("Same", "v"), ("Years", "7"),
    ]
    assert fields[0]["source_id"] == source


def test_fields_without_keys_pair_by_label() -> None:
    category_id = client.post("/api/v1/categories", json={"name": "By label"}).json()["id"]
    base = f"/api/v1/categories/{category_id}"
    key = client.post(f"{base}/fields", json={"label": "Visa type", "value": "a"}).json()["fields"][0]["key"]
    text = json.dumps({"fields": [{"label": "visa type", "value": "b"}]})
    assert client.put(f"{base}/json", json={"text": text}).json()["saved"]
    field = client.get(base).json()["fields"][0]
    assert (field["key"], field["value"]) == (key, "b")


def test_create_category_from_json() -> None:
    text = client.get("/api/v1/categories/example-json").json()["text"]
    assert client.post("/api/v1/categories/json", json={"text": text, "dry_run": True}).json()["valid"]
    saved = client.post("/api/v1/categories/json", json={"text": f"```json\n{text}\n```"}).json()
    assert saved["saved"]
    assert client.get(f"/api/v1/categories/{saved['category_id']}").json()["field_count"] == 4
    again = client.post("/api/v1/categories/json", json={"text": text}).json()
    assert not again["valid"] and again["errors"][0]["path"] == "name"


def test_profile_json() -> None:
    text = client.get("/api/v1/profile/json").json()["text"]
    document = json.loads(text)
    document["fields"] = {"city": "Pune", "postal_code": 411001}
    result = client.put("/api/v1/profile/json", json={"text": json.dumps(document)}).json()
    assert [c["label"] for c in result["changes"]] == ["City", "Postal code"]
    values = {f["key"]: f["value"] for f in client.get("/api/v1/profile").json()["fields"]}
    assert (values["city"], values["postal_code"]) == ("Pune", "411001")

    bad = {"fields": {"email": "nope", "favourite": "x", "city": "Changed"}}
    result = client.put("/api/v1/profile/json", json={"text": json.dumps(bad)}).json()
    assert {e["path"] for e in result["errors"]} == {"fields.email", "fields.favourite"}
    values = {f["key"]: f["value"] for f in client.get("/api/v1/profile").json()["fields"]}
    assert values["city"] == "Pune"


def test_every_problem_is_reported_with_its_place() -> None:
    errors = problems(
        json.dumps(
            {
                "name": "X",
                "colour": "red",
                "fields": [
                    {"label": "", "value": "x"},
                    {"label": "A", "type": "string"},
                    {"label": "B", "type": "date", "value": "2025-02-30"},
                    {"label": "C", "value": ["x"]},
                    "nope",
                    {"key": "k", "label": "D"},
                    {"key": "k", "label": "E"},
                ],
            }
        )
    )
    assert [e["path"] for e in errors] == [
        "colour", "fields[0].label", "fields[1].type", "fields[2].value",
        "fields[3].value", "fields[4]", "fields[6].key",
    ]


@pytest.mark.parametrize(
    "text, line",
    [
        ('{\n  "name": "X",\n  "fields": [],\n}', None),
        ('{\n  "name": "X"\n  "fields": []\n}', 3),
        ('```json\n{\n  "name": "X"\n  "fields": []\n}\n```', 4),
        ("", None), ("[]", None), ('{"name": NaN}', None), ('{"name":"a","name":"b"}', None),
        ("[" * 100_000, None), ('{"name": "\\ud800", "fields": []}', None),
        ('{"name": "X"}', None), ('{"fields": []}', None), ('{"name": 5, "fields": {}}', None),
    ],
)
def test_broken_json_never_crashes(text: str, line: int | None) -> None:
    errors = problems(text)
    assert errors and errors[0]["message"]
    if line:
        assert errors[0]["line"] == line


@pytest.mark.parametrize(
    "kind, good, bad",
    [
        ("email", "a@b.co", "a@b"),
        ("url", "https://x.dev/a", "x.dev"),
        ("phone", "+91 98765-43210", "call me"),
        ("number", "-3.5", "1,000"),
        ("date", "2024-02-29", "29/02/2024"),
    ],
)
def test_value_formats(kind: str, good: str, bad: str) -> None:
    assert _value_problem(good, kind) is None
    assert _value_problem("", kind) is None
    assert _value_problem(bad, kind)
