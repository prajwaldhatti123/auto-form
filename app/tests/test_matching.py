from __future__ import annotations

from typing import Any

from auto_form.matching import HARDCODED_PROFILE, build_fill_response, match_field
from auto_form.models import FieldDescriptor, FillRequest


def make_field(**overrides: Any) -> FieldDescriptor:
    values: dict[str, Any] = {"id": "af-0", "tag": "input", "type": "text"}
    values.update(overrides)
    return FieldDescriptor(**values)


def test_email_label_wins_over_email_keyword_in_other_text() -> None:
    field = make_field(label="Email", input_id="email", autocomplete="email")
    match = match_field(field)

    assert match is not None
    assert match["key"] == "email"
    assert match["value"] == HARDCODED_PROFILE["email"]
    assert match["type"] == "email"


def test_first_name_is_matched_before_full_name() -> None:
    field = make_field(label="First name", name="firstName")
    match = match_field(field)

    assert match is not None
    assert match["key"] == "first_name"
    assert match["value"] == HARDCODED_PROFILE["first_name"]


def test_company_name_does_not_match_person_name() -> None:
    field = make_field(label="Company name", name="companyName")
    match = match_field(field)

    assert match is not None
    assert match["key"] == "company"
    assert match["value"] == HARDCODED_PROFILE["company"]


def test_select_options_are_part_of_the_match() -> None:
    field = make_field(
        tag="select",
        type=None,
        label="Role",
        options=["Software Engineer", "Data Scientist"],
    )
    match = match_field(field)

    assert match is not None
    assert match["key"] == "role"
    assert match["value"] == HARDCODED_PROFILE["role"]


def test_unknown_field_is_skipped() -> None:
    field = make_field(label="Favourite prime", name="favouritePrime")
    assert match_field(field) is None


def test_builtin_field_types_are_exposed() -> None:
    email = match_field(make_field(label="Email"))
    website = match_field(make_field(label="Website"))
    message = match_field(make_field(tag="textarea", type=None, label="Message"))

    assert email is not None and email["type"] == "email"
    assert website is not None and website["type"] == "url"
    assert message is not None and message["type"] == "long_text"


def test_custom_field_overrides_builtin_when_label_matches() -> None:
    profile: list[dict[str, Any]] = [
        {
            "key": "email",
            "label": "Email",
            "category": "Contact",
            "type": "email",
            "value": "ada@example.com",
            "source_id": None,
            "is_custom": False,
        },
        {
            "key": "work_email",
            "label": "Work email",
            "category": "Custom",
            "type": "email",
            "value": "ada@work.example",
            "source_id": "source-1",
            "is_custom": True,
        },
    ]

    match = match_field(make_field(label="Work email", type="email"), profile)

    assert match is not None
    assert match["key"] == "work_email"
    assert match["value"] == "ada@work.example"
    assert match["type"] == "email"
    assert match["source_id"] == "source-1"


def test_fill_suggestion_carries_type_label_and_source() -> None:
    request = FillRequest(
        url="https://example.com/apply",
        title="Apply",
        fields=[make_field(id="af-0", label="GitHub handle")],
    )
    profile: list[dict[str, Any]] = [
        {
            "key": "github_handle",
            "label": "GitHub handle",
            "category": "Custom",
            "type": "text",
            "value": "ada",
            "source_id": "doc-1",
            "is_custom": True,
        }
    ]

    response = build_fill_response(request, profile)

    assert len(response.fills) == 1
    dumped = response.fills[0].model_dump(by_alias=True, exclude_none=True)
    assert dumped == {
        "id": "af-0",
        "value": "ada",
        "matchedKey": "github_handle",
        "label": "GitHub handle",
        "fieldType": "text",
        "kind": "matched",
        "needsReview": False,
        "sourceId": "doc-1",
    }


def test_build_fill_response_preserves_order_and_skips_unknowns() -> None:
    request = FillRequest(
        url="https://example.com/demo",
        title="Demo",
        fields=[
            make_field(id="af-0", label="Full name"),
            make_field(id="af-1", label="Favourite prime"),
            make_field(id="af-2", tag="textarea", type=None, label="Message"),
        ],
    )

    response = build_fill_response(request)

    assert [(fill.id, fill.matched_key, fill.value) for fill in response.fills] == [
        ("af-0", "full_name", HARDCODED_PROFILE["full_name"]),
        ("af-2", "message", HARDCODED_PROFILE["message"]),
    ]
