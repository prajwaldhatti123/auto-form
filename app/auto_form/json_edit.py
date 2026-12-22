"""Editing a profile or category as JSON: writing the text out, and checking text pasted in.

The exported text carries an `_instructions` list, because JSON has no comments and people
copy the text elsewhere (often to an AI assistant) to have it filled in. Any key starting
with an underscore is ignored when the text comes back.
"""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any

from .profile_fields import PROFILE_FIELD_TYPES

MAX_JSON_CHARS = 1_000_000
MAX_FIELDS = 200
MAX_VALUE = 5000

CATEGORY_INSTRUCTIONS = [
    "This is an Auto Form category: a list of answers used to fill in web forms.",
    "Edit the values, then paste the whole JSON back into Auto Form. It is checked before saving.",
    "Each item in fields needs a label (the question as forms word it), a type and a value.",
    f"type is one of: {', '.join(PROFILE_FIELD_TYPES)}.",
    "value is text in double quotes. Use \"\" when you do not know the answer; do not invent one.",
    "Dates are YYYY-MM-DD, URLs start with http:// or https://, numbers contain digits only.",
    "Add an item to add a field. Delete an item to delete that field.",
    "key identifies an existing field: leave it as it is, and leave it out for new fields.",
]

PROFILE_INSTRUCTIONS = [
    "This is an Auto Form profile: common answers used to fill in every web form.",
    "Edit the values, then paste the whole JSON back into Auto Form. It is checked before saving.",
    "Only the text to the right of each colon can change. Field names are fixed.",
    "value is text in double quotes. Use \"\" when you do not know the answer; do not invent one.",
    "URLs start with http:// or https://. A field you leave out keeps its current value.",
]


class JsonProblems(Exception):
    """The text cannot be used. `errors` lists every problem found, each with its location."""

    def __init__(self, errors: list[dict[str, Any]]) -> None:
        super().__init__("Invalid JSON")
        self.errors = errors


class _Number(str):
    """A JSON number kept exactly as typed, so 007-style loss or 1.10 -> 1.1 cannot happen."""


class _Duplicate(ValueError):
    pass


def _problem(path: str, message: str, line: int | None = None) -> dict[str, Any]:
    return {"path": path, "message": message, "line": line}


def _dump(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, ensure_ascii=False)


def export_profile(fields: list[dict[str, Any]]) -> str:
    return _dump(
        {
            "_instructions": PROFILE_INSTRUCTIONS,
            "fields": {field["key"]: field["value"] for field in fields},
        }
    )


def export_category(category: dict[str, Any]) -> str:
    return _dump(
        {
            "_instructions": CATEGORY_INSTRUCTIONS,
            "name": category["name"],
            "description": category["description"],
            "fields": [
                {name: field[name] for name in ("key", "label", "type", "value")}
                for field in category["fields"]
            ],
        }
    )


def example_category() -> str:
    return _dump(
        {
            "_instructions": CATEGORY_INSTRUCTIONS,
            "name": "My category",
            "description": "What this category is for",
            "fields": [
                {"label": "LinkedIn", "type": "url", "value": "https://www.linkedin.com/in/you"},
                {"label": "Years of experience", "type": "number", "value": "5"},
                {"label": "Available from", "type": "date", "value": "2027-01-15"},
                {"label": "Why do you want to work here", "type": "long_text", "value": ""},
            ],
        }
    )


def parse_object(text: str) -> dict[str, Any]:
    if len(text) > MAX_JSON_CHARS:
        raise JsonProblems([_problem("", "This JSON is too large (limit 1 MB).")])

    # AI assistants usually wrap JSON in a ``` code block. Blank the fences out rather than
    # cutting them, so reported line numbers still match what the person sees.
    text = text.lstrip("\ufeff")
    fenced = re.fullmatch(r"(\s*)```\w*[ \t]*(\r?\n.*?)```\s*", text, flags=re.S)
    if fenced:
        text = fenced.group(1) + fenced.group(2)
    if not text.strip():
        raise JsonProblems([_problem("", "Paste some JSON first.")])

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise _Duplicate(f'"{key}" appears twice in the same object. Keep only one.')
            result[key] = value
        return result

    def constant(name: str) -> None:
        raise _Duplicate(f"{name} is not a valid value. Put text in double quotes.")

    try:
        document = json.loads(
            text,
            object_pairs_hook=pairs,
            parse_int=_Number,
            parse_float=_Number,
            parse_constant=constant,
        )
        text.encode("utf-8")
        json.dumps(document, ensure_ascii=False).encode("utf-8")
    except json.JSONDecodeError as exc:
        hint = ""
        if "double quotes" in exc.msg or "trailing comma" in exc.msg.lower():
            hint = " Check for an extra comma just before this, or single or curly quotes."
        elif "delimiter" in exc.msg:
            hint = " A comma or a closing quote is probably missing just before this."
        elif "control character" in exc.msg:
            hint = " Write line breaks inside text as \\n."
        raise JsonProblems(
            [_problem("", f"{exc.msg} (column {exc.colno}).{hint}", exc.lineno)]
        ) from exc
    except _Duplicate as exc:
        raise JsonProblems([_problem("", str(exc))]) from exc
    except UnicodeEncodeError as exc:
        raise JsonProblems([_problem("", "The text contains broken characters.")]) from exc
    except RecursionError as exc:
        raise JsonProblems([_problem("", "This JSON is nested too deeply.")]) from exc

    if not isinstance(document, dict):
        raise JsonProblems([_problem("", "The JSON must be one object, starting with { and ending with }.")])
    return document


def _unknown_keys(item: dict[str, Any], allowed: set[str], path: str) -> list[dict[str, Any]]:
    return [
        _problem(f"{path}{key}", f"Unknown name. Allowed here: {', '.join(sorted(allowed))}.")
        for key in item
        if key not in allowed and not key.startswith("_")
    ]


def _value_problem(value: str, field_type: str) -> str | None:
    if len(value) > MAX_VALUE:
        return f"Too long: {len(value)} characters, the limit is {MAX_VALUE}."
    text = value.strip()
    if not text:
        return None
    if field_type == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", text):
        return "Not a valid email address."
    if field_type == "url" and not re.fullmatch(r"https?://\S+", text, flags=re.I):
        return "URLs must start with http:// or https:// and contain no spaces."
    if field_type == "phone" and not re.fullmatch(r"\+?[\d\s().\-/]{3,}(\s*(x|ext\.?)\s*\d+)?", text, flags=re.I):
        return "Not a valid phone number."
    if field_type == "number" and not re.fullmatch(r"[+-]?(\d+(\.\d+)?|\.\d+)", text, flags=re.A):
        return "Use digits only, for example 42 or 3.5."
    if field_type == "date":
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text, flags=re.A):
                raise ValueError
            date.fromisoformat(text)
        except ValueError:
            return "Use a real date written as YYYY-MM-DD."
    return None


def _read_value(
    raw: Any, field_type: str, path: str, errors: list[dict[str, Any]]
) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str):
        errors.append(_problem(path, "The value must be text in double quotes."))
        return ""
    problem = _value_problem(raw, field_type)
    if problem:
        errors.append(_problem(path, problem))
    return str(raw)


def read_profile(text: str, current: list[dict[str, Any]]) -> dict[str, str]:
    """Check profile JSON and return the values to save. Raises JsonProblems."""
    document = parse_object(text)
    errors = _unknown_keys(document, {"fields"}, "")
    fields = document.get("fields")
    if not isinstance(fields, dict):
        errors.append(_problem("fields", 'Expected an object, like "fields": { "email": "" }.'))
        raise JsonProblems(errors)

    types = {field["key"]: field["type"] for field in current}
    errors += _unknown_keys(fields, set(types), "fields.")
    values = {
        key: _read_value(raw, types[key], f"fields.{key}", errors)
        for key, raw in fields.items()
        if key in types
    }
    if errors:
        raise JsonProblems(errors)
    return values


def profile_changes(
    values: dict[str, str], current: list[dict[str, Any]]
) -> list[dict[str, str]]:
    return [
        {"kind": "updated", "label": field["label"]}
        for field in current
        if field["key"] in values and values[field["key"]] != field["value"]
    ]


def read_category(text: str, current: dict[str, Any] | None = None) -> dict[str, Any]:
    """Check category JSON. Returns name, description and fields. Raises JsonProblems.

    With `current`, each field is paired with an existing one by key, or failing that by
    label, and the paired field's key is set on it.
    """
    document = parse_object(text)
    errors = _unknown_keys(document, {"name", "description", "fields"}, "")

    def read_text(name: str, limit: int, fallback: str | None) -> str:
        raw = document.get(name, fallback)
        if not isinstance(raw, str):
            errors.append(_problem(name, "Required, as text in double quotes."))
            return ""
        cleaned = raw.strip()
        if len(cleaned) > limit:
            errors.append(_problem(name, f"Too long: the limit is {limit} characters."))
        return cleaned

    name = read_text("name", 60, current["name"] if current else None)
    if isinstance(document.get("name"), str) and not name:
        errors.append(_problem("name", "The name cannot be empty."))
    description = read_text("description", 240, current["description"] if current else "")

    raw_fields = document.get("fields")
    if not isinstance(raw_fields, list):
        errors.append(_problem("fields", 'Expected a list, like "fields": [ { "label": "…" } ].'))
        raise JsonProblems(errors)
    if len(raw_fields) > MAX_FIELDS:
        errors.append(_problem("fields", f"Too many fields: the limit is {MAX_FIELDS}."))
        raise JsonProblems(errors)

    fields: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for index, item in enumerate(raw_fields):
        path = f"fields[{index}]"
        if not isinstance(item, dict):
            errors.append(_problem(path, "Each field must be an object with label, type and value."))
            continue
        errors += _unknown_keys(item, {"key", "label", "type", "value"}, f"{path}.")

        label = item.get("label")
        if not isinstance(label, str) or not label.strip():
            errors.append(_problem(f"{path}.label", "Every field needs a label."))
            label = ""
        label = label.strip()
        if len(label) > 80:
            errors.append(_problem(f"{path}.label", "Too long: the limit is 80 characters."))

        field_type = item.get("type", "text")
        if field_type not in PROFILE_FIELD_TYPES:
            errors.append(
                _problem(f"{path}.type", f"Use one of: {', '.join(PROFILE_FIELD_TYPES)}.")
            )
            field_type = "text"

        key = item.get("key")
        if key is not None and not isinstance(key, str):
            errors.append(_problem(f"{path}.key", "Leave key as it was, or remove it."))
            key = None
        if key:
            if key in seen_keys:
                errors.append(
                    _problem(f"{path}.key", f'"{key}" is used twice. Remove key from the new field.')
                )
            seen_keys.add(key)

        fields.append(
            {
                "key": key,
                "label": label,
                "type": field_type,
                "value": _read_value(item.get("value"), field_type, f"{path}.value", errors),
            }
        )

    if errors:
        raise JsonProblems(errors)

    unpaired = {field["key"]: field for field in (current["fields"] if current else [])}
    for field in fields:
        if field["key"] in unpaired:
            del unpaired[field["key"]]
        else:
            field["key"] = None
    for field in fields:
        if field["key"] is None:
            match = next(
                (k for k, old in unpaired.items() if old["label"].lower() == field["label"].lower()),
                None,
            )
            if match is not None:
                field["key"] = match
                del unpaired[match]

    return {"name": name, "description": description, "fields": fields}


def category_changes(
    document: dict[str, Any], current: dict[str, Any] | None = None
) -> list[dict[str, str]]:
    changes: list[dict[str, str]] = []
    old_fields = {field["key"]: field for field in current["fields"]} if current else {}
    if current:
        for name in ("name", "description"):
            if document[name] != current[name]:
                changes.append({"kind": "updated", "label": f"Category {name}"})

    for field in document["fields"]:
        old = old_fields.pop(field["key"], None)
        if old is None:
            changes.append({"kind": "added", "label": field["label"]})
        elif any(old[name] != field[name] for name in ("label", "type", "value")):
            changes.append({"kind": "updated", "label": field["label"]})
    changes += [{"kind": "removed", "label": old["label"]} for old in old_fields.values()]

    if current and not changes:
        before = [field["key"] for field in current["fields"]]
        if before != [field["key"] for field in document["fields"]]:
            changes.append({"kind": "updated", "label": "Field order"})
    return changes
