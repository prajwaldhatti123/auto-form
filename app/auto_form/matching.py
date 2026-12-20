from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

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


def match_field(field: FieldDescriptor, profile: ProfileData = None) -> dict[str, Any] | None:
    haystack = _field_haystack(field)
    if not haystack:
        return None

    fields = _profile_fields(profile)
    by_key = {candidate["key"]: candidate for candidate in fields}

    custom_fields = [
        candidate
        for candidate in fields
        if candidate["is_custom"]
        and candidate["value"].strip()
        and len(_normalize(candidate["label"])) >= 2
    ]
    custom_fields.sort(key=lambda candidate: len(_normalize(candidate["label"])), reverse=True)

    for candidate in custom_fields:
        phrase = _normalize(candidate["label"])
        if re.search(rf"\b{re.escape(phrase)}\b", haystack):
            return candidate

    for key, keywords in _FIELD_RULES:
        for keyword in keywords:
            if re.search(rf"\b{re.escape(keyword)}\b", haystack):
                candidate = by_key.get(key)
                if candidate and candidate["value"].strip():
                    return candidate
                break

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
