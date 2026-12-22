"""Checks every AI value must pass before it reaches a form."""

from __future__ import annotations

import re

from .models import FieldDescriptor

BANNED_PHRASES = (
    "I am thrilled",
    "I'm thrilled",
    "excited to",
    "I am writing to express",
    "passionate about",
    "leverage",
    "synergy",
    "delve",
    "in today's fast-paced world",
    "I believe I would be a great fit",
)

# Questions whose answer is the applicant's own statement or consent. The AI never
# answers these itself; only the user's standing answers fill them.
DECLARATION_PATTERN = re.compile(
    # AI use while applying, not AI as a skill: "Did you use ChatGPT to write this?"
    r"\b(use|used|using|help|helped|assist\w*|generat\w*|writ\w*|wrote|fill\w*|complet\w*)\b"
    r"[^.?!]{0,60}\b(ai|artificial intelligence|chat ?gpt|gpt|llms?|copilot|gemini|claude)\b"
    r"|\b(ai|artificial intelligence|chat ?gpt|gpt|llms?)\b[^.?!]{0,40}"
    r"\b(used|help|helped|assist\w*|generat\w*|writ\w*|wrote|fill\w*|complet\w*)\b"
    r"|\bi (confirm|certify|declare|agree|consent|acknowledge|accept|understand)\b"
    r"|\b(criminal|convicted|conviction)\b|\bcriminal offen[cs]es?\b"
    r"|\bsponsor(ship)?\b"
    r"|\b(require|need|needs|requiring)\b[^.?!]{0,40}\bvisas?\b"
    r"|\b(legally )?(authori[sz]ed|eligible|permitted) to work\b|\bwork (permit|authori[sz]ation)\b"
    r"|\brelatives?\b|\brelated to (any|an?|someone|anyone)\b"
    r"|\bnotice period\b.*\b(serve|commit|buy ?out)\b"
    r"|\bconsent\b|\bprivacy (policy|notice)\b|\bterms (and|&) conditions\b",
    re.IGNORECASE,
)

SOURCE_PREFIXES = ("profile:", "cat:", "fact:", "piece:", "past:")
HIDDEN_MARK = "[hidden]"
DATE_TYPES = {"date", "datetime-local", "month", "week", "time"}
_YES_NO = re.compile(r"\s*(yes|no)\b", re.IGNORECASE)
_TICK = re.compile(r"\s*(yes|i (agree|confirm|consent|accept|certify|declare|understand))\b", re.IGNORECASE)
_NO_TICK = re.compile(r"\s*(no|i (do not|don't|don’t|disagree|decline))\b", re.IGNORECASE)
_SENTENCE_END = re.compile(r"[.!?](?=\s|$)")
_NUMBER = re.compile(r"[+-]?(\d+(\.\d+)?|\.\d+)")


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def exact_option(value: str, options: list[str]) -> str | None:
    wanted = _squash(value)
    for option in options:
        if _squash(option) == wanted:
            return option
    return None


def _trim(value: str, limit: int) -> str:
    if len(value) <= limit:
        return value
    head = value[:limit]
    ends = [m.end() for m in _SENTENCE_END.finditer(head)]
    if ends:
        return head[: ends[-1]].strip()
    cut = head.rsplit(" ", 1)[0] if " " in head else head
    return cut.strip()


def _fit_phone(value: str, limit: int) -> str | None:
    """A phone number that is too long may fit without separators or the country code."""
    compact = re.sub(r"[\s().-]", "", value)
    if len(compact) <= limit:
        return compact
    digits = re.sub(r"\D", "", value)
    if len(digits) <= limit:
        return digits
    if value.strip().startswith("+") and len(digits) - limit <= 3:
        return digits[-limit:]
    return None


def declaration_value(field: FieldDescriptor, answer: str) -> str | None:
    """What the user's own standing answer means for this field, or None if unclear.

    The model never decides a declaration: its suggested value is ignored.
    """
    answer = (answer or "").strip()
    if not answer:
        return None
    if field.tag == "checkbox":
        if _NO_TICK.match(answer):
            return "unchecked"
        if _TICK.match(answer):
            return "checked"
        return None
    if field.options:
        option = exact_option(answer, field.options)
        if option:
            return option
        lead = _YES_NO.match(answer)
        return exact_option(lead.group(1), field.options) if lead else None
    return answer


def _as_float(text: str | None) -> float | None:
    if text is None or not _NUMBER.fullmatch(text.strip()):
        return None
    return float(text)


def check_value(
    field: FieldDescriptor, value: str, kind: str, used: list[str]
) -> tuple[str | None, str | None]:
    """Returns (clean value, None) or (None, problem)."""
    value = (value or "").strip()
    if not value:
        return None, "empty"
    if HIDDEN_MARK in value.lower():
        return None, "contains a masked value"

    if kind in {"fact", "converted"} and not any(u.startswith(SOURCE_PREFIXES) for u in used):
        return None, "a fact value must name the fact it came from"

    if field.tag == "checkbox":
        lowered = value.lower()
        return (lowered, None) if lowered in {"checked", "unchecked"} else (None, "checkbox value")

    if field.options:
        option = exact_option(value, field.options)
        return (option, None) if option else (None, "not one of the options")

    numeric = field.type == "number" or (
        field.type not in DATE_TYPES
        and (_as_float(field.min) is not None or _as_float(field.max) is not None)
    )
    if numeric:
        number = _as_float(value.replace(",", ""))
        if number is None:
            return None, "not a number"
        low, high = _as_float(field.min), _as_float(field.max)
        if (low is not None and number < low) or (high is not None and number > high):
            return None, "out of range"
        value = value.replace(",", "")

    if field.type == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        return None, "not an email"
    if field.type == "url" and not re.fullmatch(r"https?://\S+", value, re.IGNORECASE):
        return None, "not a URL"

    if field.max_length and field.max_length > 0 and len(value) > field.max_length:
        if kind == "written":
            value = _trim(value, field.max_length)
        elif field.type == "tel" or re.fullmatch(r"\+?[\d\s().-]{7,}", value):
            value = _fit_phone(value, field.max_length) or ""
        else:
            # Cutting an email, ID or address would put a wrong value in the form.
            value = ""
        if not value:
            return None, "too long"
    return value, None


def ai_tells(text: str) -> list[str]:
    lowered = text.replace("\u2019", "'").replace("\u2018", "'").lower()
    found = [phrase for phrase in BANNED_PHRASES if phrase.lower() in lowered]
    # "excited to" is part of no other banned phrase; avoid double-reporting overlaps.
    if "—" in text:
        found.append("em dash")
    return found
