from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from .sensitive import is_sensitive
from .models import FieldDescriptor, FillRequest, FillResponse, FillSuggestion
from .profile_fields import BUILTIN_PROFILE_FIELDS, DEFAULT_PROFILE_VALUES

HARDCODED_PROFILE: dict[str, str] = DEFAULT_PROFILE_VALUES

_FIELD_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("email", ("email", "e mail")),
    ("phone", ("phone", "mobile", "telephone", "tel")),
    ("company", ("company", "organization", "organisation", "employer")),
    ("first_name", ("first name", "given name", "fname")),
    ("last_name", ("last name", "surname", "family name", "lname")),
    ("postal_code", ("postal code", "zip code", "zip", "postcode")),
    ("address", ("address", "street")),
    ("city", ("city", "town")),
    ("country", ("country",)),
    ("website", ("website", "portfolio", "linkedin", "url")),
    ("role", ("role", "position", "job title")),
    ("message", ("message", "cover letter", "notes", "comments", "description", "why")),
    ("full_name", ("full name", "your name", "name")),
)

ProfileData = Mapping[str, str] | Sequence[Mapping[str, Any]] | None


def _normalize(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _field_haystack(field: FieldDescriptor) -> str:
    parts = [
        field.label,
        field.name,
        field.placeholder,
        field.aria_label,
        field.autocomplete,
        field.input_id,
        field.type,
        " ".join(field.options),
    ]
    return _normalize(" ".join(part for part in parts if part))


def _builtin_fields() -> list[dict[str, Any]]:
    return [
        {
            "key": key,
            "label": label,
            "category": category,
            "type": field_type,
            "value": HARDCODED_PROFILE.get(key, ""),
            "source_id": None,
            "source_name": None,
            "source_kind": None,
            "is_custom": False,
        }
        for key, label, category, field_type in BUILTIN_PROFILE_FIELDS
    ]


def _profile_fields(profile: ProfileData) -> list[dict[str, Any]]:
    if profile is None:
        return _builtin_fields()

    if isinstance(profile, Mapping):
        metadata = {
            key: (label, category, field_type)
            for key, label, category, field_type in BUILTIN_PROFILE_FIELDS
        }
        normalized: list[dict[str, Any]] = []

        for key, value in profile.items():
            label, category, field_type = metadata.get(
                key, (key.replace("_", " ").title(), "Custom", "text")
            )
            normalized.append(
                {
                    "key": key,
                    "label": label,
                    "category": category,
                    "type": field_type,
                    "value": str(value),
                    "source_id": None,
                    "source_name": None,
                    "source_kind": None,
                    "is_custom": False,
                }
            )
        return normalized

    normalized = []
    for field in profile:
        key = str(field["key"])
        normalized.append(
            {
                **{k: field[k] for k in ("sensitive", "fact_kind", "status", "unit", "period") if k in field},
                "key": key,
                "label": str(field.get("label") or key.replace("_", " ").title()),
                "category": str(field.get("category") or "Custom"),
                "type": str(field.get("type") or "text"),
                "value": str(field.get("value") or ""),
                "source_id": field.get("source_id"),
                "source_name": field.get("source_name"),
                "source_kind": field.get("source_kind"),
                "is_custom": bool(field.get("is_custom", False)),
            }
        )
    return normalized


def brain_candidates(
    profile_fields: Sequence[Mapping[str, Any]],
    category_fields: Sequence[Mapping[str, Any]],
    facts: Sequence[Mapping[str, Any]],
    typed_answers: Sequence[Mapping[str, Any]] = (),
) -> list[dict[str, Any]]:
    """Everything plain matching may use: profile, category fields and non-rejected facts.

    Facts carry key "fact:<id>" and their sensitive flag, so the AI step can leave
    sensitive ones out while plain matching still fills them.
    """
    candidates = _profile_fields([*profile_fields, *category_fields])
    # Profile and category values can be IDs too (a passport number in a Visa category).
    for candidate in candidates:
        candidate["sensitive"] = bool(candidate.get("sensitive")) or is_sensitive(
            candidate["label"], candidate["value"])
    for fact in facts:
        if fact.get("status") == "rejected":
            continue
        candidates.append({
            "key": f"fact:{fact['id']}",
            "label": str(fact["label"]),
            "category": "Brain",
            "type": "text",
            "value": str(fact["value"]),
            "source_id": fact.get("source_id"),
            "source_name": fact.get("source_name"),
            "source_kind": None,
            "is_custom": True,
            "sensitive": bool(fact.get("sensitive")) or is_sensitive(str(fact["label"]), str(fact["value"])),
            "fact_kind": fact.get("kind", "fact"),
            "status": fact.get("status"),
            "unit": fact.get("unit"),
            "period": fact.get("period"),
        })
    # Answers the user typed into earlier forms, newest first; one per question.
    seen_questions: set[str] = set()
    for answer in typed_answers:
        question = _normalize(str(answer["question"]))
        if not question or question in seen_questions:
            continue
        seen_questions.add(question)
        candidates.append({
            "key": f"past:{answer['id']}",
            "label": str(answer["question"]),
            "category": "Past answers",
            "type": "text",
            "value": str(answer["answer"]),
            "source_id": None,
            "source_name": None,
            "source_kind": None,
            "is_custom": True,
            "sensitive": is_sensitive(str(answer["question"]), str(answer["answer"])),
            "fact_kind": "past",
            "status": None,
            "unit": None,
            "period": None,
        })
    return candidates


def match_field(field: FieldDescriptor, profile: ProfileData = None) -> dict[str, Any] | None:
    if field.current_value:
        return None
    haystack = _field_haystack(field)
    if not haystack:
        return None

    fields = _profile_fields(profile)
    by_key = {candidate["key"]: candidate for candidate in fields}

    def by_label(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
        usable = [
            candidate for candidate in candidates
            if candidate.get("fact_kind") != "story"
            and candidate["value"].strip()
            and len(_normalize(candidate["label"])) >= 2
        ]
        usable.sort(key=lambda candidate: len(_normalize(candidate["label"])), reverse=True)
        for candidate in usable:
            phrase = _normalize(candidate["label"])
            if re.search(rf"\b{re.escape(phrase)}\b", haystack):
                return candidate
        return None

    # Category fields first, then the user's own profile, and facts read from documents
    # last: an offer letter's "Email: hr@acme.com" must not beat the saved email.
    is_fact = lambda candidate: str(candidate["key"]).startswith("fact:")  # noqa: E731
    is_past = lambda candidate: str(candidate["key"]).startswith("past:")  # noqa: E731
    match = by_label([c for c in fields if c["is_custom"] and not is_fact(c) and not is_past(c)])
    if match:
        return match

    for key, keywords in _FIELD_RULES:
        for keyword in keywords:
            if re.search(rf"\b{re.escape(keyword)}\b", haystack):
                candidate = by_key.get(key)
                if candidate and candidate["value"].strip():
                    return candidate
                break

    facts = [c for c in fields if is_fact(c)]
    match = by_label([c for c in facts if c.get("status") == "confirmed"]) or by_label(facts)
    if match:
        return match
    # Last: what the user typed for the very same question on an earlier form.
    for candidate in fields:
        if is_past(candidate) and _normalize(candidate["label"]) == _normalize(
                field.label or field.aria_label or field.placeholder or ""):
            if not field.options or candidate["value"] in field.options:
                return candidate
    return None


def build_fill_response(request: FillRequest, profile: ProfileData = None) -> FillResponse:
    fills: list[FillSuggestion] = []

    for field in request.fields:
        match = match_field(field, profile)
        if match is None:
            continue
        fills.append(
            FillSuggestion(
                id=field.id,
                value=match["value"],
                matched_key=match["key"],
                label=match["label"],
                field_type=match["type"],
                source_id=match.get("source_id"),
            )
        )

    return FillResponse(fills=fills)
