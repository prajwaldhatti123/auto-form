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


# ---------------------------------------------------------------- brain lists

FACT_INSTRUCTIONS = [
    "These are Auto Form facts: what the app knows about you, used to fill and write form answers.",
    "Edit them, then paste the whole JSON back into Auto Form. It is checked before saving.",
    "Each item needs a label and a value. Delete an item to delete that fact. Add an item to add one.",
    "kind is fact (a single value) or story (a sentence or two about an achievement or project).",
    "unit is a currency code such as INR or USD for money, otherwise none.",
    "period is year or month for amounts paid per period, otherwise none.",
    "status is suggested, confirmed or rejected. sensitive true keeps a fact away from the AI.",
    "id identifies an existing fact: leave it as it is, and leave it out for new facts.",
]

STANDING_INSTRUCTIONS = [
    "These are your standing answers: your own fixed answers to declaration questions on forms,",
    "such as whether you use AI tools, visa sponsorship or consent boxes. The AI never answers these itself.",
    "Each item needs a question and an answer. Delete an item to delete it. Add an item to add one.",
    "id identifies an existing answer: leave it as it is, and leave it out for new ones.",
]

PAST_INSTRUCTIONS = [
    "These are answers filled on earlier forms. The AI reads them to keep your voice and stay consistent.",
    "Edit the answer text to how you would say it. Delete an item to forget it.",
    "id identifies an existing answer: leave it as it is. New items need a question and an answer.",
]

_FACT_KINDS = ("fact", "story")
_FACT_STATUSES = ("suggested", "confirmed", "rejected")
_FACT_PERIODS = ("year", "month", "none")


def export_facts(facts: list[dict[str, Any]]) -> str:
    return _dump({
        "_instructions": FACT_INSTRUCTIONS,
        "facts": [
            {name: fact[name] for name in
             ("id", "label", "value", "unit", "period", "kind", "status", "sensitive")}
            | ({"_source": f"{fact['source_name']}" + (f", page {fact['page']}" if fact["page"] else "")}
               if fact.get("source_name") else {})
            for fact in facts
        ],
    })


def export_standing_answers(items: list[dict[str, Any]]) -> str:
    return _dump({
        "_instructions": STANDING_INSTRUCTIONS,
        "answers": [{"id": a["id"], "question": a["question"], "answer": a["answer"]} for a in items],
    })


def export_past_answers(items: list[dict[str, Any]]) -> str:
    return _dump({
        "_instructions": PAST_INSTRUCTIONS,
        "answers": [
            {name: a[name] for name in ("id", "company", "role", "question", "answer")} for a in items
        ],
    })


def _read_list(text: str, name: str) -> tuple[list[tuple[str, dict[str, Any]]], list[dict[str, Any]]]:
    document = parse_object(text)
    errors = _unknown_keys(document, {name}, "")
    raw = document.get(name)
    if not isinstance(raw, list):
        errors.append(_problem(name, f'Expected a list, like "{name}": [ {{ … }} ].'))
        raise JsonProblems(errors)
    if len(raw) > 500:
        errors.append(_problem(name, "Too many items: the limit is 500."))
        raise JsonProblems(errors)
    items = []
    for index, item in enumerate(raw):
        path = f"{name}[{index}]"
        if not isinstance(item, dict):
            errors.append(_problem(path, "Each item must be an object."))
            continue
        items.append((path, item))
    return items, errors


def _text(item: dict[str, Any], key: str, path: str, errors: list, *, limit: int,
          required: bool, default: str = "") -> str:
    raw = item.get(key, None)
    if raw is None:
        if required:
            errors.append(_problem(f"{path}.{key}", "Required, as text in double quotes."))
        return default
    if not isinstance(raw, str):
        errors.append(_problem(f"{path}.{key}", "Must be text in double quotes."))
        return default
    value = raw.strip()
    if required and not value:
        errors.append(_problem(f"{path}.{key}", "Cannot be empty."))
    if len(value) > limit:
        errors.append(_problem(f"{path}.{key}", f"Too long: the limit is {limit} characters."))
    return value


def _choice(item: dict[str, Any], key: str, path: str, errors: list, options: tuple[str, ...],
            default: str) -> str:
    raw = item.get(key, default)
    if raw not in options:
        errors.append(_problem(f"{path}.{key}", f"Use one of: {', '.join(options)}."))
        return default
    return raw


def _id(item: dict[str, Any], path: str, errors: list, known: set[str], seen: set[str]) -> str | None:
    raw = item.get("id")
    if raw is None:
        return None
    if not isinstance(raw, str) or raw not in known:
        errors.append(_problem(f"{path}.id", "Unknown id. Leave id as it was, or remove it for a new item."))
        return None
    if raw in seen:
        errors.append(_problem(f"{path}.id", f'"{raw}" is used twice. Remove id from the new item.'))
    seen.add(raw)
    return raw


def read_facts(text: str, current: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items, errors = _read_list(text, "facts")
    known = {fact["id"] for fact in current}
    seen: set[str] = set()
    facts = []
    for path, item in items:
        errors += _unknown_keys(item, {"id", "label", "value", "unit", "period", "kind", "status",
                                       "sensitive"}, f"{path}.")
        sensitive = item.get("sensitive")
        if sensitive is not None and not isinstance(sensitive, bool):
            errors.append(_problem(f"{path}.sensitive", "Use true or false, without quotes."))
            sensitive = None
        facts.append({
            "id": _id(item, path, errors, known, seen),
            "label": _text(item, "label", path, errors, limit=120, required=True),
            "value": _text(item, "value", path, errors, limit=2000, required=True),
            "unit": _text(item, "unit", path, errors, limit=12, required=False, default="none") or "none",
            "period": _choice(item, "period", path, errors, _FACT_PERIODS, "none"),
            "kind": _choice(item, "kind", path, errors, _FACT_KINDS, "fact"),
            "status": _choice(item, "status", path, errors, _FACT_STATUSES, "confirmed"),
            "sensitive": sensitive,
        })
    if errors:
        raise JsonProblems(errors)
    return facts


def read_standing_answers(text: str, current: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items, errors = _read_list(text, "answers")
    known = {a["id"] for a in current}
    seen: set[str] = set()
    answers = []
    for path, item in items:
        errors += _unknown_keys(item, {"id", "question", "answer"}, f"{path}.")
        answers.append({
            "id": _id(item, path, errors, known, seen),
            "question": _text(item, "question", path, errors, limit=500, required=True),
            "answer": _text(item, "answer", path, errors, limit=2000, required=True),
        })
    if errors:
        raise JsonProblems(errors)
    return answers


def read_past_answers(text: str, current: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items, errors = _read_list(text, "answers")
    known = {a["id"] for a in current}
    seen: set[str] = set()
    answers = []
    for path, item in items:
        errors += _unknown_keys(item, {"id", "company", "role", "question", "answer"}, f"{path}.")
        answers.append({
            "id": _id(item, path, errors, known, seen),
            "company": _text(item, "company", path, errors, limit=120, required=False) or None,
            "role": _text(item, "role", path, errors, limit=120, required=False) or None,
            "question": _text(item, "question", path, errors, limit=500, required=True),
            "answer": _text(item, "answer", path, errors, limit=5000, required=True),
        })
    if errors:
        raise JsonProblems(errors)
    return answers


def list_changes(new: list[dict[str, Any]], current: list[dict[str, Any]], *, label_key: str,
                 compare: tuple[str, ...]) -> list[dict[str, str]]:
    old = {item["id"]: item for item in current}
    changes = []
    for item in new:
        before = old.pop(item["id"], None) if item["id"] else None
        if before is None:
            changes.append({"kind": "added", "label": item[label_key]})
        elif any(item[k] is not None and item[k] != before[k] for k in compare):
            changes.append({"kind": "updated", "label": item[label_key]})
    changes += [{"kind": "removed", "label": item[label_key]} for item in old.values()]
    return changes
