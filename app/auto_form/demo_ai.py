"""A stand-in for Sarvam used only for local browser checks (AUTO_FORM_FAKE_SARVAM=1).

It answers with simple rules instead of a model, so the extension's whole AI flow can be
seen working without a key or spending credits. Never used when the switch is off.
"""

from __future__ import annotations

import json
import re
from typing import Any

from .fill_checks import DECLARATION_PATTERN
from .sarvam import AIUnavailable

_FACT_LINE = re.compile(r"^\s*([A-Za-z][A-Za-z /()&-]{1,60}):\s*(\S.{0,200})$")


def _section(prompt: str, heading: str) -> list[dict[str, Any]]:
    match = re.search(re.escape(heading) + r"\n(\[.*?\])(\n\n|$)", prompt, re.DOTALL)
    if not match:
        return []
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return []


class DemoSarvam:
    def chat_json(self, messages: list[dict[str, str]], schema: dict[str, Any], *, name: str,
                  max_tokens: int, reasoning_effort: str = "low", timeout: float = 60.0) -> dict[str, Any]:
        prompt = messages[-1]["content"]
        if name == "facts":
            facts, page = [], None
            for line in prompt.splitlines():
                marker = re.match(r"--- page (\d+) ---", line)
                if marker:
                    page = int(marker.group(1))
                    continue
                match = _FACT_LINE.match(line)
                if match:
                    facts.append({"label": match.group(1).strip(), "value": match.group(2).strip(), "unit": "none",
                                  "period": "none", "kind": "fact", "page": page, "confidence": 0.8})
            return {"facts": facts}
        if name == "fill_values":
            known = _section(prompt, "Known about the applicant:")
            fields = []
            for field in _section(prompt, "Fields:"):
                entry = {"id": field["id"], "kind": "unknown", "value": None, "used": [],
                         "confidence": 0.5, "standing_answer_id": None}
                question = field.get("question", "")
                if DECLARATION_PATTERN.search(question):
                    entry["kind"] = "declaration"
                elif field.get("tag") == "textarea":
                    entry["kind"] = "written"
                elif field.get("hint"):
                    source = next((k["id"] for k in known if str(k.get("value")) == str(field["hint"])), None)
                    if source:
                        entry.update(kind="fact", value=str(field["hint"]), used=[source], confidence=0.9)
                fields.append(entry)
            return {"company": "Demo Company", "role": "Engineer", "fields": fields}
        answers = [
            {"id": q["id"], "used": [],
             "text": "I've spent the last few years building tools people use every day, and this role "
                     "looks like the place to keep doing that with a team that cares about the details."}
            for q in _section(prompt, "Questions to answer:") or _section(prompt, "Answers to fix:")
        ]
        return {"answers": answers}

    def parse_document(self, data: bytes, filename: str, *, timeout: float = 60.0) -> str:
        raise AIUnavailable("The demo AI cannot read scans or photos.")
