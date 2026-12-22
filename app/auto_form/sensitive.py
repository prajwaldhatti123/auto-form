"""Spotting government IDs, bank and card numbers and dates of birth.

Facts flagged sensitive are never sent to the AI, and document text sent to it is
passed through redact() first.
"""

from __future__ import annotations

import re

HIDDEN = "[hidden]"

_SENSITIVE_LABEL = re.compile(
    r"\b(pan|aadh?aar|uidai|passport|ifsc|iban|swift|bank|account (?:no|number)|a/c|acct|"
    r"card|cvv|date of birth|birth ?date|dob|ssn|social security)\b",
    re.IGNORECASE,
)

_PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_IFSC = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
_AADHAAR = re.compile(r"(?<![\d+])\b\d{4}[ -]?\d{4}[ -]?\d{4}\b(?![\d-])")
_CARD = re.compile(r"(?<![\d+])\b(?:\d[ -]?){12,18}\d\b")
_ACCOUNT = re.compile(
    r"(?P<lead>\b(?:a/c|acct|account)(?:\s*(?:no\.?|number|#))?\s*[:\-]?\s*)(?P<num>\d{9,18})\b",
    re.IGNORECASE,
)
_PASSPORT = re.compile(
    r"(?P<lead>\bpassport(?:\s*(?:no\.?|number|#))?\s*[:\-]?\s*)(?P<num>[A-Z]\d{7})\b",
    re.IGNORECASE,
)
_DATE = r"(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{1,2} [A-Za-z]{3,9},? \d{4})"
_DOB = re.compile(
    rf"(?P<lead>\b(?:date of birth|birth ?date|dob|born on)\s*[:\-]?\s*)(?P<num>{_DATE})",
    re.IGNORECASE,
)


def _luhn(digits: str) -> bool:
    total = 0
    for index, char in enumerate(reversed(digits)):
        number = int(char)
        if index % 2 == 1:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


def _is_card(text: str) -> bool:
    digits = re.sub(r"\D", "", text)
    return 13 <= len(digits) <= 19 and _luhn(digits)


def is_sensitive(label: str, value: str) -> bool:
    if _SENSITIVE_LABEL.search(label or ""):
        return True
    text = value or ""
    if _PAN.search(text) or _IFSC.search(text) or _AADHAAR.search(text):
        return True
    if any(_is_card(match.group(0)) for match in _CARD.finditer(text)):
        return True
    return bool(_ACCOUNT.search(text) or _PASSPORT.search(text) or _DOB.search(text))


def redact(text: str) -> str:
    out = _ACCOUNT.sub(lambda m: m.group("lead") + HIDDEN, text)
    out = _PASSPORT.sub(lambda m: m.group("lead") + HIDDEN, out)
    out = _DOB.sub(lambda m: m.group("lead") + HIDDEN, out)
    out = _PAN.sub(HIDDEN, out)
    out = _IFSC.sub(HIDDEN, out)
    out = _CARD.sub(lambda m: HIDDEN if _is_card(m.group(0)) else m.group(0), out)
    out = _AADHAAR.sub(HIDDEN, out)
    return out
