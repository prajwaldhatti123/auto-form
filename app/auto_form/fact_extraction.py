"""Ask the AI to pull short, sourced facts out of one document."""

from __future__ import annotations

from typing import Any

from .sarvam import SarvamClient
from .sensitive import is_sensitive, redact

PART_CHARS = 30_000

FACT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["facts"],
    "properties": {
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["label", "value", "unit", "period", "kind", "page", "confidence"],
                "properties": {
                    "label": {"type": "string"},
                    "value": {"type": "string"},
                    "unit": {"type": "string"},
                    "period": {"type": "string", "enum": ["year", "month", "none"]},
                    "kind": {"type": "string", "enum": ["fact", "story"]},
                    "page": {"type": ["integer", "null"]},
                    "confidence": {"type": "number"},
                },
            },
        }
    },
}

SYSTEM = """You read one of a person's own documents (a resume, offer letter, payslip, bill, \
tax paper, certificate or note) and list facts about that person that could help fill forms.

Rules:
- Only what the document states. Never guess, infer or add knowledge from outside it.
- label: a short plain name, like "Annual CTC", "Current employer", "Notice period", \
"Degree", "University", "Graduation year", "Skill", "Electricity account holder".
- value: exactly as written, without extra words. Keep numbers as written (18,00,000 stays \
18,00,000).
- unit: an ISO currency code for money (INR, USD...), otherwise "none".
- period: "year" or "month" for amounts paid per period, otherwise "none".
- kind "story": one or two sentences about an achievement, project or responsibility, in \
the person's own words where possible. Everything else is kind "fact".
- page: the page number shown in the text as "--- page N ---", or null.
- confidence: 0 to 1, how clearly the document states it.
- Include IDs and account numbers if present; they are handled privately.
- No duplicates. At most 80 facts."""


def _parts(document_name: str, pages: list[str]) -> list[str]:
    marked = [f"--- page {n} ---\n{text}" if len(pages) > 1 else text
              for n, text in enumerate(pages, start=1) if text.strip()]
    parts: list[str] = []
    current = ""
    for block in marked:
        while len(block) > PART_CHARS:
            if current:
                parts.append(current)
                current = ""
            parts.append(block[:PART_CHARS])
            block = block[PART_CHARS:]
        if len(current) + len(block) + 2 > PART_CHARS and current:
            parts.append(current)
            current = block
        else:
            current = f"{current}\n\n{block}" if current else block
    if current:
        parts.append(current)
    return parts


def extract_facts(
    client: SarvamClient, *, document_name: str, pages: list[str], timeout: float = 120.0
) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for part in _parts(document_name, pages):
        reply = client.chat_json(
            [
                {"role": "system", "content": SYSTEM},
                # ID numbers never leave the machine, even when reading a document.
                {"role": "user", "content": f"Document: {document_name}\n\n{redact(part)}"},
            ],
            FACT_SCHEMA,
            name="facts",
            max_tokens=8000,
            reasoning_effort="low",
            timeout=timeout,
        )
        for item in reply.get("facts") or []:
            label = str(item.get("label") or "").strip()[:120]
            value = str(item.get("value") or "").strip()[:2000]
            key = (label.lower(), value)
            if not label or not value or key in seen:
                continue
            seen.add(key)
            confidence = item.get("confidence")
            found.append({
                "label": label,
                "value": value,
                "unit": str(item.get("unit") or "none")[:12] or "none",
                "period": item.get("period") if item.get("period") in {"year", "month"} else "none",
                "kind": "story" if item.get("kind") == "story" else "fact",
                "page": item.get("page") if isinstance(item.get("page"), int) else None,
                "confidence": min(max(float(confidence), 0.0), 1.0)
                if isinstance(confidence, (int, float)) else 0.5,
                "status": "suggested",
                "sensitive": is_sensitive(label, value),
            })
    return found
