"""Routes for the brain: facts, standing answers, past answers, writing notes, AI status."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response

from . import brain_db, json_edit, sarvam
from .models import (
    AIStatus,
    BrainFact,
    BrainFactList,
    FactCreateRequest,
    FactUpdateRequest,
    JsonDocument,
    JsonEditRequest,
    JsonEditResponse,
    PastAnswer,
    PastAnswerList,
    PastAnswerUpdateRequest,
    StandingAnswer,
    StandingAnswerList,
    StandingAnswerRequest,
    WritingNotes,
)
from .security import CurrentScope, CurrentUser
from .sensitive import is_sensitive

router = APIRouter(prefix="/api/v1/brain", tags=["brain"])
status_router = APIRouter(prefix="/api/v1/ai", tags=["brain"])

_FACT_COMPARE = ("label", "value", "unit", "period", "kind", "status", "sensitive")


def _not_found(what: str) -> HTTPException:
    return HTTPException(status_code=404, detail=f"{what} not found.")


# ---------------------------------------------------------------- facts

@router.get("/facts", response_model=BrainFactList)
def read_facts(scope: CurrentScope) -> dict:
    return {"items": brain_db.list_facts(scope)}


@router.post("/facts", response_model=BrainFact, status_code=201)
def add_fact(scope: CurrentScope, request: FactCreateRequest) -> dict:
    fields = request.model_dump()
    if fields["sensitive"] is None:
        fields["sensitive"] = is_sensitive(fields["label"], fields["value"])
    return brain_db.create_fact(scope, **fields, status="confirmed", confidence=1.0)


@router.get("/facts/json", response_model=JsonDocument)
def read_facts_json(scope: CurrentScope) -> dict:
    return {"text": json_edit.export_facts(brain_db.list_facts(scope))}


@router.put("/facts/json", response_model=JsonEditResponse)
def save_facts_json(scope: CurrentScope, request: JsonEditRequest) -> dict:
    current = brain_db.list_facts(scope)
    try:
        facts = json_edit.read_facts(request.text, current)
    except json_edit.JsonProblems as exc:
        return {"valid": False, "errors": exc.errors}
    changes = json_edit.list_changes(facts, current, label_key="label", compare=_FACT_COMPARE)
    if not request.dry_run:
        kept = {fact["id"] for fact in facts if fact["id"]}
        for old in current:
            if old["id"] not in kept:
                brain_db.delete_fact(scope, old["id"])
        for fact in facts:
            fields = {k: v for k, v in fact.items() if k != "id" and v is not None}
            if fact["id"]:
                brain_db.update_fact(scope, fact["id"], fields)
            else:
                if fact["sensitive"] is None:
                    fields["sensitive"] = is_sensitive(fact["label"], fact["value"])
                brain_db.create_fact(scope, **fields, confidence=1.0)
    return {"valid": True, "saved": not request.dry_run, "changes": changes}


@router.patch("/facts/{fact_id}", response_model=BrainFact)
def edit_fact(scope: CurrentScope, fact_id: str, request: FactUpdateRequest) -> dict:
    changes = {k: v for k, v in request.model_dump().items() if v is not None}
    fact = brain_db.update_fact(scope, fact_id, changes)
    if fact is None:
        raise _not_found("Fact")
    return fact


@router.delete("/facts/{fact_id}", status_code=204)
def remove_fact(scope: CurrentScope, fact_id: str) -> Response:
    if not brain_db.delete_fact(scope, fact_id):
        raise _not_found("Fact")
    return Response(status_code=204)


# ---------------------------------------------------------------- standing answers

@router.get("/standing-answers", response_model=StandingAnswerList)
def read_standing_answers(scope: CurrentScope) -> dict:
    return {"items": brain_db.list_standing_answers(scope)}


@router.post("/standing-answers", response_model=StandingAnswer, status_code=201)
def add_standing_answer(scope: CurrentScope, request: StandingAnswerRequest) -> dict:
    return brain_db.create_standing_answer(scope, request.question, request.answer)


@router.get("/standing-answers/json", response_model=JsonDocument)
def read_standing_answers_json(scope: CurrentScope) -> dict:
    return {"text": json_edit.export_standing_answers(brain_db.list_standing_answers(scope))}


@router.put("/standing-answers/json", response_model=JsonEditResponse)
def save_standing_answers_json(scope: CurrentScope, request: JsonEditRequest) -> dict:
    current = brain_db.list_standing_answers(scope)
    try:
        answers = json_edit.read_standing_answers(request.text, current)
    except json_edit.JsonProblems as exc:
        return {"valid": False, "errors": exc.errors}
    changes = json_edit.list_changes(answers, current, label_key="question",
                                     compare=("question", "answer"))
    if not request.dry_run:
        brain_db.replace_standing_answers(scope, answers)
    return {"valid": True, "saved": not request.dry_run, "changes": changes}


@router.put("/standing-answers/{answer_id}", response_model=StandingAnswer)
def edit_standing_answer(scope: CurrentScope, answer_id: str, request: StandingAnswerRequest) -> dict:
    answer = brain_db.update_standing_answer(scope, answer_id, request.question, request.answer)
    if answer is None:
        raise _not_found("Standing answer")
    return answer


@router.delete("/standing-answers/{answer_id}", status_code=204)
def remove_standing_answer(scope: CurrentScope, answer_id: str) -> Response:
    if not brain_db.delete_standing_answer(scope, answer_id):
        raise _not_found("Standing answer")
    return Response(status_code=204)


# ---------------------------------------------------------------- past answers (per user)

@router.get("/past-answers", response_model=PastAnswerList)
def read_past_answers(scope: CurrentScope, user: CurrentUser) -> dict:
    return {"items": brain_db.list_past_answers(scope, user["id"])}


@router.get("/past-answers/json", response_model=JsonDocument)
def read_past_answers_json(scope: CurrentScope, user: CurrentUser) -> dict:
    return {"text": json_edit.export_past_answers(brain_db.list_past_answers(scope, user["id"]))}


@router.put("/past-answers/json", response_model=JsonEditResponse)
def save_past_answers_json(scope: CurrentScope, user: CurrentUser, request: JsonEditRequest) -> dict:
    current = brain_db.list_past_answers(scope, user["id"])
    try:
        answers = json_edit.read_past_answers(request.text, current)
    except json_edit.JsonProblems as exc:
        return {"valid": False, "errors": exc.errors}
    compare = ("company", "role", "question", "answer")
    changes = json_edit.list_changes(answers, current, label_key="question", compare=compare)
    if not request.dry_run and changes:
        old = {a["id"]: a for a in current}
        merged = []
        for answer in answers:
            before = old.get(answer["id"]) if answer["id"] else None
            changed = before is None or before["answer"] != answer["answer"]
            merged.append({**(before or {}), **answer,
                           "edited_by_user": True if changed else before["edited_by_user"],
                           "url": (before or {}).get("url", ""),
                           # An answer added by hand is the user's own.
                           "source": (before or {}).get("source", "typed")})
        brain_db.replace_past_answers(scope, user["id"], merged)
    return {"valid": True, "saved": not request.dry_run, "changes": changes}


@router.put("/past-answers/{answer_id}", response_model=PastAnswer)
def edit_past_answer(scope: CurrentScope, user: CurrentUser, answer_id: str,
                     request: PastAnswerUpdateRequest) -> dict:
    answer = brain_db.update_past_answer(scope, user["id"], answer_id, request.answer)
    if answer is None:
        raise _not_found("Answer")
    return answer


@router.delete("/past-answers/{answer_id}", status_code=204)
def remove_past_answer(scope: CurrentScope, user: CurrentUser, answer_id: str) -> Response:
    if not brain_db.delete_past_answer(scope, user["id"], answer_id):
        raise _not_found("Answer")
    return Response(status_code=204)


# ---------------------------------------------------------------- writing notes (per user)

@router.get("/writing-notes", response_model=WritingNotes)
def read_writing_notes(scope: CurrentScope, user: CurrentUser) -> dict:
    return {"notes": brain_db.get_writing_notes(scope, user["id"])}


@router.put("/writing-notes", response_model=WritingNotes)
def save_writing_notes(scope: CurrentScope, user: CurrentUser, request: WritingNotes) -> dict:
    return {"notes": brain_db.set_writing_notes(scope, user["id"], request.notes)}


# ---------------------------------------------------------------- AI status (app-wide)

@status_router.get("/status", response_model=AIStatus)
def read_ai_status(_user: CurrentUser) -> dict:
    return {
        "key_set": sarvam.get_client() is not None,
        "model": sarvam.MODEL,
        "usage_this_month": brain_db.usage_this_month(),
    }
