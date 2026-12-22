"""Filling every field of a form with the brain and Sarvam.

The extension sends one request and waits. Behind it this module runs its own loop:

1. a values call: facts, conversions, options and declarations, field by field;
2. a writing call for fields that need a written answer;
3. one rewrite pass for answers that sound AI-written or don't fit.

Every value is checked before it is returned. Sensitive facts never leave the server:
they are left out of the prompt, and their values are masked anywhere else they appear.
If the AI fails, plain matching's values are returned instead.
"""

from __future__ import annotations

import json
import time
from typing import Any

from . import brain_db
from .db import Scope
from .fill_checks import DECLARATION_PATTERN, ai_tells, check_value, declaration_value
from .models import FieldDescriptor, FillRequest, FillResponse, FillSuggestion, NeedsYou
from .pieces import search_terms
from .rates import currencies_in, rates_from_inr
from .sarvam import AIUnavailable, SarvamClient
from .sensitive import HIDDEN, redact

DECLARATION_REASON = "Answer this yourself, or save a standing answer for it."
UNKNOWN_REASON = "Not in your brain."
WRITING_FAILED_REASON = "The AI could not write this answer in time."
WRONG_FORMAT_REASON = "Found a value, but not in the format this field needs."
MIN_CALL_SECONDS = 2.0
UNREADABLE = "The AI's answer could not be read."
_KINDS = {"fact", "converted", "written", "declaration", "unknown"}

WRITING_RULES = """\
- First person, plain words. Write the way the applicant would talk to a hiring manager. \
Use contractions. Vary sentence length.
- Specific over general. Use at least one concrete detail from the applicant's facts or \
stories, and at least one from the pasted job description or company. If there's no job \
description, use the company name and role from the page.
- Never use these phrases: "I am thrilled", "I'm thrilled", "excited to", "I am writing to \
express", "passionate about", "leverage", "synergy", "delve", "in today's fast-paced world", \
"I believe I would be a great fit".
- No em dashes. No three-item lists used for rhythm. No closing summary sentence.
- Fit the character limit. Without one, 60 to 120 words for "why" questions and one sentence \
for short text fields.
- Follow the applicant's writing notes, and match the tone of their past answers, \
especially the ones they edited themselves.
- Never claim anything that is not in the applicant's facts, stories or past answers."""

VALUES_SYSTEM = """You fill in a job application form for the applicant, using only what \
the app knows about them (their profile, category fields, facts, document excerpts and \
standing answers) plus the pasted context about the job.

For every field, return one entry:
- kind "fact": the value comes straight from something known.
- kind "converted": a known value changed to the form's format or unit. Read the expected \
unit from the label, placeholder, help text and pattern: lakhs per annum (LPA) vs full \
rupees, monthly vs yearly, CTC vs fixed pay (only if both are known), another currency \
(only using the rates given), date formats, phone formats.
- kind "written": the field needs a sentence or more written for this application, such as \
"Why do you want to join us?", a cover letter or "Tell us about a project". Leave value null; \
it is written in a later step.
- kind "declaration": the answer is the applicant's own statement or consent, for example \
whether they use AI tools, "I confirm...", criminal record, visa or sponsorship, relatives at \
the company, consent or privacy boxes, notice-period promises. Never answer these yourself. \
If one of the standing answers clearly answers it, set standing_answer_id and give the \
value that answer implies (for options, the option text). Otherwise standing_answer_id null \
and value null.
- kind "unknown": nothing known supports a value. Value null. Never guess or invent.

Rules:
- value is text. For dropdowns and radio groups it must be exactly one of the options. For \
checkboxes it is "checked" or "unchecked".
- used lists the ids of everything the value came from (profile:..., cat:..., fact:..., \
piece:..., past:..., standing:..., context). fact and converted values must list at least one \
profile, cat, fact, piece or past id.
- Known items with ids past:... are answers the applicant typed on earlier forms. Use one when \
the field asks the same thing in other words; for options, map it to the matching option.
- Facts with status "suggested" were read from documents by software and not yet checked by \
the applicant; prefer confirmed facts when they disagree.
- A field's "hint" is what simple keyword matching found; use it if it fits, replace it if \
the form wants another format.
- confidence is 0 to 1.
- Also return the company and role this application is for, from the context and page, or \
null if unclear."""

WRITING_SYSTEM = f"""You write answers to open questions on a job application, as the \
applicant. The text goes straight into the form, so it must read like the applicant wrote it.

Rules:
{WRITING_RULES}

Return one answer per question, with the ids of the facts, pieces or past answers you drew on \
in used."""

REWRITE_SYSTEM = f"""These answers on a job application broke the writing rules. Rewrite \
each one so it follows them, keeping the same facts and meaning. Fix exactly the problems \
listed for each.

Rules:
{WRITING_RULES}"""

VALUES_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["company", "role", "fields"],
    "properties": {
        "company": {"type": ["string", "null"]},
        "role": {"type": ["string", "null"]},
        "fields": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "kind", "value", "used", "confidence", "standing_answer_id"],
                "properties": {
                    "id": {"type": "string"},
                    "kind": {"type": "string",
                             "enum": ["fact", "converted", "written", "declaration", "unknown"]},
                    "value": {"type": ["string", "null"]},
                    "used": {"type": "array", "items": {"type": "string"}},
                    "confidence": {"type": "number"},
                    "standing_answer_id": {"type": ["string", "null"]},
                },
            },
        },
    },
}

WRITING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["answers"],
    "properties": {
        "answers": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "text", "used"],
                "properties": {
                    "id": {"type": "string"},
                    "text": {"type": "string"},
                    "used": {"type": "array", "items": {"type": "string"}},
                },
            },
        }
    },
}


# ---------------------------------------------------------------- helpers

def _question(field: FieldDescriptor) -> str:
    return (field.label or field.aria_label or field.placeholder or field.name or field.id).strip()


def _field_type(field: FieldDescriptor) -> str:
    if field.tag == "textarea":
        return "long_text"
    mapping = {"email": "email", "tel": "phone", "url": "url", "number": "number", "date": "date"}
    return mapping.get(field.type or "", "text")


def _candidate_id(candidate: dict[str, Any]) -> str:
    key = str(candidate["key"])
    if key.startswith(("fact:", "past:")):
        return key
    return f"cat:{key}" if candidate.get("is_custom") else f"profile:{key}"


def _describe_field(field: FieldDescriptor, hint: FillSuggestion | None) -> dict[str, Any]:
    described: dict[str, Any] = {"id": field.id, "question": _question(field), "tag": field.tag}
    for name in ("type", "placeholder", "help_text", "pattern", "min", "max", "step",
                 "max_length", "autocomplete"):
        value = getattr(field, name)
        if value not in (None, ""):
            described[name] = value
    if field.options:
        described["options"] = field.options
    if field.required:
        described["required"] = True
    if hint is not None:
        described["hint"] = hint.value
    return described


class _Masker:
    """Removes sensitive values from anything sent to the AI."""

    def __init__(self, candidates: list[dict[str, Any]]) -> None:
        values = {str(c["value"]).strip() for c in candidates if c.get("sensitive")}
        self._values = sorted((v for v in values if len(v) >= 4), key=len, reverse=True)

    def __call__(self, text: str) -> str:
        for value in self._values:
            text = text.replace(value, HIDDEN)
        return redact(text)


def _remaining(deadline: float) -> float:
    return deadline - time.monotonic()


def _call(client: SarvamClient, *, system: str, user: str, schema: dict[str, Any], name: str,
          max_tokens: int, deadline: float) -> dict[str, Any]:
    remaining = _remaining(deadline)
    if remaining < MIN_CALL_SECONDS:
        raise AIUnavailable("The AI took too long to answer.")
    return client.chat_json(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        schema, name=name, max_tokens=max_tokens, reasoning_effort="low", timeout=remaining,
    )


def is_declaration(field: FieldDescriptor) -> bool:
    return bool(DECLARATION_PATTERN.search(" ".join(filter(None, [field.label, field.help_text, field.aria_label]))))


def hold_declarations(request: FillRequest, plain: FillResponse) -> FillResponse:
    """Plain matching must not answer declarations either ("relatives at the company?" is not
    the user's employer). They are left for the user, or for a standing answer in the AI step."""
    held = {f.id for f in request.fields if not f.current_value and is_declaration(f)}
    if not held:
        return plain
    return plain.model_copy(update={
        "fills": [fill for fill in plain.fills if fill.id not in held],
        "needs_you": [*plain.needs_you,
                      *(NeedsYou(id=f.id, reason=DECLARATION_REASON) for f in request.fields if f.id in held)],
    })


def explain_declarations(request: FillRequest, response: FillResponse,
                         typed: list[dict[str, Any]]) -> FillResponse:
    """A declaration the user answered on an earlier form is still theirs to give each time,
    but the reason says what they answered and how to make it automatic."""
    earlier = {}
    for answer in typed:  # newest first
        earlier.setdefault(" ".join(str(answer["question"]).lower().split()), answer["answer"])
    fields = {f.id: f for f in request.fields}
    changed = False
    needs = []
    for item in response.needs_you:
        field = fields.get(item.id)
        before = earlier.get(" ".join(_question(field).lower().split())) if field else None
        if item.reason == DECLARATION_REASON and before:
            item = item.model_copy(update={"reason": (
                f'You answered "{before[:80]}" before. Use "Always answer this way" in '
                "Brain, Past answers, to fill it automatically.")})
            changed = True
        needs.append(item)
    return response.model_copy(update={"needs_you": needs}) if changed else response


def _values_reply_ok(reply: Any) -> bool:
    if not isinstance(reply, dict) or not isinstance(reply.get("fields"), list):
        return False
    for entry in reply["fields"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            return False
        if entry.get("kind") not in _KINDS or not isinstance(entry.get("used", []), list):
            return False
        if entry.get("value") is not None and not isinstance(entry["value"], str):
            return False
    return True


def _length_target(field: FieldDescriptor) -> str:
    if field.max_length and field.max_length > 0:
        return f"at most {field.max_length} characters"
    if field.tag == "textarea":
        return "60 to 120 words"
    return "one sentence"


# ---------------------------------------------------------------- the loop

def run(client: SarvamClient, scope: Scope, user_id: str, request: FillRequest, plain: FillResponse,
        candidates: list[dict[str, Any]], *, deadline: float) -> FillResponse:
    plain_by_id = {fill.id: fill for fill in plain.fills}
    sensitive_keys = {str(c["key"]) for c in candidates if c.get("sensitive")}
    # A field plain matching filled from a sensitive value stays local: the AI is not even
    # told the field exists, so it cannot replace the value or echo a mask.
    kept_local = {fid for fid, fill in plain_by_id.items() if fill.matched_key in sensitive_keys}
    ask = [field for field in request.fields if not field.current_value and field.id not in kept_local]
    if not ask:
        return plain.model_copy(update={"ai_status": "ok"})

    mask = _Masker(candidates)
    known = [
        {"id": _candidate_id(c), "label": c["label"], "value": c["value"],
         **({"status": c["status"]} if c.get("status") else {}),
         **({"unit": c["unit"]} if c.get("unit") not in (None, "none") else {}),
         **({"period": c["period"]} if c.get("period") not in (None, "none") else {}),
         **({"kind": "story"} if c.get("fact_kind") == "story" else {}),
         **({"kind": "the applicant's own answer on an earlier form"} if c.get("fact_kind") == "past" else {})}
        for c in candidates if not c.get("sensitive") and str(c["value"]).strip()
    ]
    known_ids = {item["id"] for item in known}
    source_of = {_candidate_id(c): c.get("source_id") for c in candidates}

    unmatched = [_question(f) for f in ask if f.id not in plain_by_id]
    pieces = brain_db.search_pieces(scope, search_terms([*unmatched, request.context]))
    excerpts = [{"id": f"piece:{p['id']}", "document": p["source_name"], "page": p["page"],
                 "text": p["text"]} for p in pieces]
    known_ids |= {e["id"] for e in excerpts}

    form_text = " ".join(" ".join(filter(None, [f.label, f.placeholder, f.help_text, *f.options]))
                         for f in ask)
    rates = rates_from_inr(currencies_in(f"{form_text} {request.context}"))
    standing = {a["id"]: a for a in brain_db.list_standing_answers(scope)}

    page = {"url": request.url, "title": request.title, "heading": request.page_heading}
    values_prompt = mask("\n\n".join([
        "Page: " + json.dumps(page, ensure_ascii=False),
        "Pasted context about the job:\n" + (request.context.strip() or "(none)"),
        "Known about the applicant:\n" + json.dumps(known, ensure_ascii=False),
        "Document excerpts:\n" + json.dumps(excerpts, ensure_ascii=False),
        "Currency rates (units per 1 INR, today):\n" + (json.dumps(rates) if rates else "(none)"),
        "Standing answers:\n" + json.dumps(
            [{"id": f"standing:{a['id']}", "standing_answer_id": a["id"], "question": a["question"],
              "answer": a["answer"]} for a in standing.values()], ensure_ascii=False),
        "Fields:\n" + json.dumps([_describe_field(f, plain_by_id.get(f.id)) for f in ask],
                                 ensure_ascii=False),
    ]))

    try:
        reply = _call(client, system=VALUES_SYSTEM, user=values_prompt, schema=VALUES_SCHEMA,
                      name="fill_values", max_tokens=max(6000, min(16000, 2000 + 150 * len(ask))),
                      deadline=deadline)
    except AIUnavailable as exc:
        return plain.model_copy(update={"ai_status": "unavailable", "ai_message": str(exc)})
    if not _values_reply_ok(reply):
        return plain.model_copy(update={"ai_status": "unavailable", "ai_message": UNREADABLE})

    entries = {str(e.get("id")): e for e in reply.get("fields") or [] if isinstance(e, dict)}
    company = (reply.get("company") or None) if isinstance(reply.get("company"), str) else None
    role = (reply.get("role") or None) if isinstance(reply.get("role"), str) else None

    fills: dict[str, FillSuggestion] = {fid: plain_by_id[fid] for fid in kept_local}
    needs: dict[str, str] = {}
    to_write: list[FieldDescriptor] = []

    def ai_fill(field: FieldDescriptor, value: str, kind: str, used: list[str],
                confidence: float | None = None, review: bool = False) -> None:
        first_source = next((source_of.get(u) for u in used if source_of.get(u)), None)
        fills[field.id] = FillSuggestion(
            id=field.id, value=value, matched_key=used[0] if used else None, label=_question(field),
            field_type=_field_type(field), source_id=first_source, kind=kind,
            confidence=confidence, needs_review=review,
        )

    def keep_plain_or(field: FieldDescriptor, reason: str) -> None:
        plain_fill = plain_by_id.get(field.id)
        if plain_fill is None:
            needs[field.id] = reason
            return
        # Plain matching copies values as saved; the form may want another format.
        clean, _problem = check_value(field, plain_fill.value, "matched", [])
        if clean is None:
            needs[field.id] = WRONG_FORMAT_REASON
        else:
            fills[field.id] = plain_fill.model_copy(update={"value": clean})

    for field in ask:
        entry = entries.get(field.id) or {}
        kind = entry.get("kind")
        value = entry.get("value") if isinstance(entry.get("value"), str) else None
        used = [u for u in entry.get("used") or [] if isinstance(u, str)]
        confidence = entry.get("confidence") if isinstance(entry.get("confidence"), (int, float)) else None
        declaration_text = " ".join(filter(None, [field.label, field.help_text, field.aria_label]))

        if kind == "declaration" or DECLARATION_PATTERN.search(declaration_text):
            # The model only points at which standing answer applies; the value always comes
            # from the user's own words, so pasted text cannot flip a declaration.
            answer = standing.get(str(entry.get("standing_answer_id") or ""))
            chosen = declaration_value(field, answer["answer"]) if answer is not None else None
            if chosen:
                chosen, _problem = check_value(field, chosen, "declaration", [])
            if chosen and answer is not None:
                ai_fill(field, chosen, "declaration", [f"standing:{answer['id']}"], confidence)
            else:
                needs[field.id] = DECLARATION_REASON
            continue

        if kind == "written":
            to_write.append(field)
            continue

        if kind in {"fact", "converted"} and value:
            clean, _problem = check_value(field, value, kind, [u for u in used if u in known_ids])
            if clean is not None:
                ai_fill(field, clean, kind, used, confidence)
                continue
        keep_plain_or(field, UNKNOWN_REASON)

    status = "ok"
    if to_write:
        try:
            written = _write(client, scope, user_id, request, to_write, known, excerpts, company, role,
                             mask, deadline)
        except AIUnavailable:
            written = {}
            status = "partial"
        for field in to_write:
            if field.id in written:
                text, used, review = written[field.id]
                ai_fill(field, text, "written", used, None, review)
            elif status == "partial":
                keep_plain_or(field, WRITING_FAILED_REASON)
            else:
                keep_plain_or(field, UNKNOWN_REASON)

    order = [field.id for field in request.fields]
    return FillResponse(
        fills=[fills[i] for i in order if i in fills],
        ai_status=status,
        ai_message="Some answers could not be written in time." if status == "partial" else None,
        needs_you=[NeedsYou(id=i, reason=needs[i]) for i in order if i in needs],
        company=company,
        role=role,
    )


def _write(client: SarvamClient, scope: Scope, user_id: str, request: FillRequest,
           fields: list[FieldDescriptor], known: list[dict[str, Any]], excerpts: list[dict[str, Any]],
           company: str | None, role: str | None, mask: _Masker,
           deadline: float) -> dict[str, tuple[str, list[str], bool]]:
    """Written answers by field id: (text, used ids, needs review)."""
    questions = []
    past: dict[str, dict[str, Any]] = {}
    for field in fields:
        similar = brain_db.similar_past_answers(scope, user_id, _question(field), company, limit=3)
        for item in similar:
            past[item["id"]] = item
        questions.append({
            "id": field.id, "question": _question(field), "length": _length_target(field),
            **({"help_text": field.help_text} if field.help_text else {}),
            "similar_past_answers": [f"past:{item['id']}" for item in similar],
        })
    notes = brain_db.get_writing_notes(scope, user_id)
    prompt = mask("\n\n".join([
        f"Company: {company or 'unknown'}. Role: {role or 'unknown'}. Page: {request.title}",
        "Pasted context about the job:\n" + (request.context.strip() or "(none)"),
        "Applicant's writing notes:\n" + (notes or "(none)"),
        "Known about the applicant:\n" + json.dumps(known, ensure_ascii=False),
        "Document excerpts:\n" + json.dumps(excerpts, ensure_ascii=False),
        "Past answers:\n" + json.dumps(
            [{"id": f"past:{i}", "company": p["company"], "question": p["question"],
              "answer": p["answer"], "edited_by_applicant": p["edited_by_user"]}
             for i, p in past.items()], ensure_ascii=False),
        "Questions to answer:\n" + json.dumps(questions, ensure_ascii=False),
    ]))
    reply = _call(client, system=WRITING_SYSTEM, user=prompt, schema=WRITING_SCHEMA,
                  name="fill_writing", max_tokens=max(8000, min(16000, 1500 * len(fields))), deadline=deadline)
    if not isinstance(reply, dict) or not isinstance(reply.get("answers"), list):
        raise AIUnavailable(UNREADABLE)

    by_id = {field.id: field for field in fields}
    results: dict[str, tuple[str, list[str], bool]] = {}
    to_fix: list[dict[str, Any]] = []
    for answer in [a for a in reply["answers"] if isinstance(a, dict)]:
        field = by_id.get(str(answer.get("id")))
        text = str(answer.get("text") or "").strip()
        if field is None or not text:
            continue
        raw_used = answer.get("used")
        used = [u for u in raw_used if isinstance(u, str)] if isinstance(raw_used, list) else []
        problems = ai_tells(text)
        if field.max_length and len(text) > field.max_length:
            problems.append(f"longer than {field.max_length} characters")
        clean, _ = check_value(field, text, "written", used)
        if clean is None:
            continue
        results[field.id] = (clean, used, False)
        if problems:
            to_fix.append({"id": field.id, "question": _question(field), "answer": text,
                           "problems": problems, "length": _length_target(field)})

    if to_fix:
        try:
            fixed = _call(client, system=REWRITE_SYSTEM,
                          user=mask("Answers to fix:\n" + json.dumps(to_fix, ensure_ascii=False)),
                          schema=WRITING_SCHEMA, name="fill_rewrite", max_tokens=6000, deadline=deadline)
        except AIUnavailable:
            fixed = {"answers": []}
        fixed_answers = fixed.get("answers") if isinstance(fixed, dict) else None
        rewritten = {
            str(a.get("id")): str(a.get("text") or "").strip()
            for a in (fixed_answers if isinstance(fixed_answers, list) else [])
            if isinstance(a, dict)
        }
        for item in to_fix:
            field = by_id[item["id"]]
            text = rewritten.get(item["id"]) or ""
            clean, _ = check_value(field, text, "written", []) if text else (None, None)
            still_bad = not clean or bool(ai_tells(clean))
            if clean:
                results[field.id] = (clean, results[field.id][1], still_bad)
            else:
                old = results[field.id]
                results[field.id] = (old[0], old[1], True)
    return results
