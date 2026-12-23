from __future__ import annotations

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, ai_fill, brain_db, brain_jobs, json_edit
from .brain_api import router as brain_router
from .brain_api import status_router as ai_status_router
from .accounts import (
    SESSION_DAYS,
    TooManyAttempts,
    add_member,
    check_login,
    create_session,
    create_user,
    delete_session,
    list_members,
    list_workspaces,
    remove_member,
    rename_workspace,
)
from .category_templates import TEMPLATES, get_template
from .db import (
    UPLOADS_DIR,
    Scope,
    count_activity,
    create_category,
    create_category_field,
    create_data_source,
    delete_category,
    delete_category_field,
    delete_data_source,
    get_category,
    get_data_source,
    get_overview,
    get_profile,
    init_db,
    list_activity,
    list_categories,
    list_data_sources,
    set_data_source_kind,
    log_activity,
    replace_category,
    update_category,
    update_category_field,
    update_profile,
)
from .documents import (
    ACCEPTED_EXTENSIONS,
    IMAGE_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    accepted_extensions_label,
    build_preview,
    classify_kind,
    default_name,
    extract_text,
)
from .matching import brain_candidates, build_fill_response
from .sarvam import ai_timeout_seconds, get_client
from .models import (
    AccountResponse,
    ActivityListResponse,
    AnswersRequest,
    AnswersResponse,
    CategoryCreateRequest,
    CategoryDetail,
    CategoryFieldCreateRequest,
    CategoryFieldUpdateRequest,
    CategoryListResponse,
    CategoryTemplateListResponse,
    CategoryUpdateRequest,
    DataSourceDetail,
    DataSourceListResponse,
    DataSourceUpdate,
    FillRequest,
    FillResponse,
    HealthResponse,
    JsonDocument,
    JsonEditRequest,
    JsonEditResponse,
    LoginRequest,
    MemberAddRequest,
    OverviewResponse,
    ProfileResponse,
    ProfileUpdateRequest,
    SignupRequest,
    TokenResponse,
    WorkspaceDetail,
    WorkspaceUpdateRequest,
)
from .security import SESSION_COOKIE, CurrentScope, CurrentUser, session_token

BASE_DIR = Path(__file__).resolve().parent
# AUTO_FORM_WEB_DIST serves another build, e.g. for a local browser check.
WEB_DIST_DIR = Path(os.environ.get("AUTO_FORM_WEB_DIST") or BASE_DIR.parents[1] / "web" / "dist")

init_db()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.environ.get("AUTO_FORM_DISABLE_WORKER") != "1":
        brain_jobs.start_worker()
    yield


logger = logging.getLogger("auto_form")

app = FastAPI(
    lifespan=lifespan,
    title="Auto Form",
    version=__version__,
    description="Companion web app for the Auto Form browser extension.",
)

app.include_router(brain_router)
app.include_router(ai_status_router)


@app.get("/api/v1/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(version=__version__)


def _account(user: dict[str, str]) -> dict[str, Any]:
    return {**user, "workspaces": list_workspaces(user["id"])}


def _start_cookie_session(request: Request, response: Response, user: dict[str, str]) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        create_session(user["id"]),
        max_age=SESSION_DAYS * 24 * 3600,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )


def _login(request: Request, credentials: LoginRequest) -> dict[str, str]:
    client = request.client.host if request.client else ""
    try:
        user = check_login(credentials.username.strip(), credentials.password, client)
    except TooManyAttempts as exc:
        raise HTTPException(
            status_code=429, detail="Too many wrong attempts. Wait a minute and try again."
        ) from exc
    if user is None:
        raise HTTPException(status_code=401, detail="Wrong username or password.")
    return user


@app.post("/api/v1/auth/signup", response_model=AccountResponse, status_code=201)
def signup(credentials: SignupRequest, request: Request, response: Response) -> dict:
    try:
        user = create_user(credentials.username, credentials.password)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    _start_cookie_session(request, response, user)
    return _account(user)


@app.post("/api/v1/auth/login", response_model=AccountResponse)
def login(credentials: LoginRequest, request: Request, response: Response) -> dict:
    user = _login(request, credentials)
    _start_cookie_session(request, response, user)
    return _account(user)


@app.post("/api/v1/auth/token", response_model=TokenResponse)
def login_for_token(credentials: LoginRequest, request: Request) -> dict:
    """Log in from the browser extension, which sends the token as a bearer header."""
    user = _login(request, credentials)
    return {"token": create_session(user["id"]), "account": _account(user)}


@app.post("/api/v1/auth/logout", status_code=204)
def logout(request: Request) -> Response:
    token = session_token(request)
    if token:
        delete_session(token)
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE)
    return response


@app.get("/api/v1/auth/me", response_model=AccountResponse)
def me(user: CurrentUser) -> dict:
    return _account(user)


def _workspace_detail(scope: Scope, user: dict[str, str]) -> dict[str, Any]:
    workspace = next(
        (item for item in list_workspaces(user["id"]) if item["id"] == scope.workspace_id), None
    )
    if workspace is None:
        raise HTTPException(status_code=403, detail="You do not have access to this workspace.")
    return {**workspace, "members": list_members(scope.workspace_id)}


def _require_owner(scope: Scope, user: dict[str, str]) -> None:
    if _workspace_detail(scope, user)["role"] != "owner":
        raise HTTPException(status_code=403, detail="Only the workspace owner can do this.")


@app.get("/api/v1/workspace", response_model=WorkspaceDetail)
def read_workspace(scope: CurrentScope, user: CurrentUser) -> dict:
    return _workspace_detail(scope, user)


@app.patch("/api/v1/workspace", response_model=WorkspaceDetail)
def edit_workspace(scope: CurrentScope, user: CurrentUser, request: WorkspaceUpdateRequest) -> dict:
    _require_owner(scope, user)
    name = request.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Workspace name cannot be empty.")
    rename_workspace(scope, name)
    return _workspace_detail(scope, user)


@app.post("/api/v1/workspace/members", response_model=WorkspaceDetail, status_code=201)
def add_workspace_member(scope: CurrentScope, user: CurrentUser, request: MemberAddRequest) -> dict:
    _require_owner(scope, user)
    try:
        add_member(scope, request.username.strip())
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _workspace_detail(scope, user)


@app.delete("/api/v1/workspace/members/{user_id}", status_code=204)
def remove_workspace_member(scope: CurrentScope, user: CurrentUser, user_id: str) -> Response:
    """Owners can remove anyone else; members can remove themselves to leave."""
    if user_id != user["id"]:
        _require_owner(scope, user)
    try:
        remove_member(scope, user_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return Response(status_code=204)


@app.get("/api/v1/overview", response_model=OverviewResponse)
def overview(scope: CurrentScope) -> dict:
    return get_overview(scope)


@app.get("/api/v1/profile", response_model=ProfileResponse)
def read_profile(scope: CurrentScope) -> dict:
    return get_profile(scope)


@app.put("/api/v1/profile", response_model=ProfileResponse)
def save_profile(scope: CurrentScope, request: ProfileUpdateRequest) -> dict:
    too_long = [key for key, value in request.values.items() if len(value) > 5000]
    if too_long:
        raise HTTPException(
            status_code=422,
            detail=f"Profile fields are limited to 5000 characters: {', '.join(too_long)}",
        )

    try:
        return update_profile(scope, request.values)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/profile/json", response_model=JsonDocument)
def read_profile_json(scope: CurrentScope) -> dict:
    return {"text": json_edit.export_profile(get_profile(scope)["fields"])}


@app.put("/api/v1/profile/json", response_model=JsonEditResponse)
def save_profile_json(scope: CurrentScope, request: JsonEditRequest) -> dict:
    current = get_profile(scope)["fields"]
    try:
        values = json_edit.read_profile(request.text, current)
    except json_edit.JsonProblems as exc:
        return {"valid": False, "errors": exc.errors}
    changes = json_edit.profile_changes(values, current)
    if not request.dry_run:
        update_profile(scope, values)
    return {"valid": True, "saved": not request.dry_run, "changes": changes}


@app.get("/api/v1/category-templates", response_model=CategoryTemplateListResponse)
def read_category_templates(_user: CurrentUser) -> dict:
    return {"items": TEMPLATES}


@app.get("/api/v1/categories/example-json", response_model=JsonDocument)
def read_example_category_json(_user: CurrentUser) -> dict:
    return {"text": json_edit.example_category()}


@app.post("/api/v1/categories/json", response_model=JsonEditResponse)
def create_category_from_json(scope: CurrentScope, request: JsonEditRequest) -> dict:
    try:
        document = json_edit.read_category(request.text)
    except json_edit.JsonProblems as exc:
        return {"valid": False, "errors": exc.errors}
    if _name_taken(scope, document["name"]):
        return _name_taken_result()
    changes = json_edit.category_changes(document)
    if request.dry_run:
        return {"valid": True, "changes": changes}
    try:
        category = create_category(scope, **document)
    except ValueError:
        return _name_taken_result()
    return {"valid": True, "saved": True, "changes": changes, "category_id": category["id"]}


def _name_taken(scope: Scope, name: str, category_id: str | None = None) -> bool:
    return any(
        item["name"].lower() == name.lower() and item["id"] != category_id
        for item in list_categories(scope)
    )


def _name_taken_result() -> dict:
    message = "A category with this name already exists. Choose another name."
    return {"valid": False, "errors": [{"path": "name", "message": message}]}


@app.get("/api/v1/categories/{category_id}/json", response_model=JsonDocument)
def read_category_json(scope: CurrentScope, category_id: str) -> dict:
    return {"text": json_edit.export_category(read_category(scope, category_id))}


@app.put("/api/v1/categories/{category_id}/json", response_model=JsonEditResponse)
def save_category_json(scope: CurrentScope, category_id: str, request: JsonEditRequest) -> dict:
    current = read_category(scope, category_id)
    try:
        document = json_edit.read_category(request.text, current)
    except json_edit.JsonProblems as exc:
        return {"valid": False, "errors": exc.errors}
    if _name_taken(scope, document["name"], category_id):
        return _name_taken_result()
    changes = json_edit.category_changes(document, current)
    if not request.dry_run and changes:
        try:
            replace_category(scope, category_id, **document)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError:
            return _name_taken_result()
    return {
        "valid": True,
        "saved": not request.dry_run,
        "changes": changes,
        "category_id": category_id,
    }


@app.get("/api/v1/categories", response_model=CategoryListResponse)
def read_categories(scope: CurrentScope) -> dict:
    items = list_categories(scope)
    return {"items": items, "total": len(items)}


@app.post("/api/v1/categories", response_model=CategoryDetail, status_code=201)
def add_category(scope: CurrentScope, request: CategoryCreateRequest) -> dict:
    name = request.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Category name cannot be empty.")

    template = get_template(request.template_id) if request.template_id else None
    if request.template_id and template is None:
        raise HTTPException(status_code=404, detail="Template not found.")

    try:
        return create_category(
            scope,
            name=name,
            description=request.description,
            fields=template["fields"] if template else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/categories/{category_id}", response_model=CategoryDetail)
def read_category(scope: CurrentScope, category_id: str) -> dict:
    category = get_category(scope, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found.")
    return category


@app.patch("/api/v1/categories/{category_id}", response_model=CategoryDetail)
def edit_category(scope: CurrentScope, category_id: str, request: CategoryUpdateRequest) -> dict:
    changes: dict[str, Any] = {}
    provided = request.model_fields_set

    if "name" in provided and request.name is not None:
        name = request.name.strip()
        if not name:
            raise HTTPException(status_code=422, detail="Category name cannot be empty.")
        changes["name"] = name
    if "description" in provided and request.description is not None:
        changes["description"] = request.description

    try:
        return update_category(scope, category_id, changes)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete("/api/v1/categories/{category_id}", status_code=204)
def remove_category(scope: CurrentScope, category_id: str) -> Response:
    deleted = delete_category(scope, category_id)
    if deleted is None:
        raise HTTPException(status_code=404, detail="Category not found.")
    return Response(status_code=204)


@app.post(
    "/api/v1/categories/{category_id}/fields",
    response_model=CategoryDetail,
    status_code=201,
)
def add_category_field(scope: CurrentScope, category_id: str, request: CategoryFieldCreateRequest) -> dict:
    label = request.label.strip()
    if not label:
        raise HTTPException(status_code=422, detail="Label cannot be empty.")

    try:
        return create_category_field(
            scope,
            category_id,
            label=label,
            value=request.value,
            field_type=request.type,
            source_id=request.source_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.patch(
    "/api/v1/categories/{category_id}/fields/{key}",
    response_model=CategoryDetail,
)
def edit_category_field(scope: CurrentScope, category_id: str, key: str, request: CategoryFieldUpdateRequest) -> dict:
    provided = request.model_fields_set
    changes: dict[str, Any] = {}

    if "label" in provided and request.label is not None:
        label = request.label.strip()
        if not label:
            raise HTTPException(status_code=422, detail="Label cannot be empty.")
        changes["label"] = label
    if "value" in provided and request.value is not None:
        changes["value"] = request.value
    if "type" in provided and request.type is not None:
        changes["type"] = request.type
    if "source_id" in provided:
        changes["source_id"] = request.source_id

    try:
        return update_category_field(scope, category_id, key, changes)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete(
    "/api/v1/categories/{category_id}/fields/{key}",
    response_model=CategoryDetail,
)
def remove_category_field(scope: CurrentScope, category_id: str, key: str) -> dict:
    try:
        return delete_category_field(scope, category_id, key)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/data-sources", response_model=DataSourceListResponse)
def read_data_sources(scope: CurrentScope) -> dict:
    items = list_data_sources(scope)
    return {"items": items, "total": len(items)}


@app.post("/api/v1/data-sources", response_model=DataSourceDetail, status_code=201)
async def upload_data_source(scope: CurrentScope, file: UploadFile = File(...),
    name: str | None = Form(default=None)) -> dict:
    filename = Path(file.filename or "upload").name
    extension = Path(filename).suffix.lower()

    if extension not in ACCEPTED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type. Accepted types: {accepted_extensions_label()}.",
        )

    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File is larger than 10 MB.")
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        # Images are read by Sarvam in the background; there is no local text to show.
        text = "" if extension in IMAGE_EXTENSIONS else extract_text(data, extension)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Could not extract text from this file. It may be corrupted or password-protected.",
        ) from exc

    preview_text, char_count = build_preview(text)
    display_name = ((name or "").strip() or default_name(filename))[:120]
    stored_filename = f"{uuid.uuid4().hex}{extension}"
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    destination = UPLOADS_DIR / stored_filename

    try:
        destination.write_bytes(data)
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Could not store the uploaded file.") from exc

    try:
        source = create_data_source(
            scope,
            name=display_name,
            original_filename=filename,
            stored_filename=stored_filename,
            extension=extension,
            kind=classify_kind(filename, extension),
            content_type=file.content_type or ACCEPTED_EXTENSIONS[extension],
            size_bytes=len(data),
            preview_text=preview_text,
            char_count=char_count,
        )
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    brain_jobs.enqueue(scope, source["id"])
    source = get_data_source(scope, source["id"]) or source
    log_activity(
        scope,
        "source.uploaded",
        "Data source uploaded",
        f"{source['name']} was added to your workspace.",
        {
            "source_id": source["id"],
            "kind": source["kind"],
            "extension": source["extension"],
            "size_bytes": source["size_bytes"],
        },
    )
    return source


@app.get("/api/v1/data-sources/{source_id}", response_model=DataSourceDetail)
def read_data_source(scope: CurrentScope, source_id: str) -> dict:
    source = get_data_source(scope, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Data source not found.")
    return source


@app.patch("/api/v1/data-sources/{source_id}", response_model=DataSourceDetail)
def change_data_source(scope: CurrentScope, source_id: str, payload: DataSourceUpdate) -> dict:
    source = set_data_source_kind(scope, source_id, payload.kind)
    if source is None:
        raise HTTPException(status_code=404, detail="Data source not found.")
    return source


@app.post("/api/v1/data-sources/{source_id}/read-again", response_model=DataSourceDetail)
def read_data_source_again(scope: CurrentScope, source_id: str) -> dict:
    if get_data_source(scope, source_id) is None:
        raise HTTPException(status_code=404, detail="Data source not found.")
    brain_jobs.enqueue(scope, source_id)
    source = get_data_source(scope, source_id)
    assert source is not None
    return source


@app.get("/api/v1/data-sources/{source_id}/download")
def download_data_source(scope: CurrentScope, source_id: str) -> FileResponse:
    source = get_data_source(scope, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Data source not found.")

    file_path = (UPLOADS_DIR / source["stored_filename"]).resolve()
    try:
        file_path.relative_to(UPLOADS_DIR.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="File not found.") from exc

    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found.")

    return FileResponse(
        file_path,
        media_type=source["content_type"] or "application/octet-stream",
        filename=source["original_filename"],
    )


@app.delete("/api/v1/data-sources/{source_id}", status_code=204)
def remove_data_source(scope: CurrentScope, source_id: str) -> Response:
    source = delete_data_source(scope, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Data source not found.")

    file_path = (UPLOADS_DIR / source["stored_filename"]).resolve()
    try:
        file_path.relative_to(UPLOADS_DIR.resolve())
    except ValueError:
        file_path = None
    if file_path is not None:
        file_path.unlink(missing_ok=True)

    unlinked = source.get("unlinked_fields", [])
    description = f"{source['name']} was removed from your workspace."
    if unlinked:
        description += f" Unlinked {len(unlinked)} field{'s' if len(unlinked) != 1 else ''}."

    log_activity(
        scope,
        "source.deleted",
        "Data source deleted",
        description,
        {
            "source_id": source["id"],
            "kind": source["kind"],
            "unlinked_fields": unlinked,
        },
    )
    return Response(status_code=204)


@app.get("/api/v1/activity", response_model=ActivityListResponse)
def read_activity(scope: CurrentScope, limit: int = Query(default=100, ge=1, le=200)) -> dict:
    return {"items": list_activity(scope, limit), "total": count_activity(scope)}


@app.post("/api/v1/fill", response_model=FillResponse, response_model_exclude_none=True)
def fill(scope: CurrentScope, user: CurrentUser, request: FillRequest) -> FillResponse:
    profile_fields = get_profile(scope)["fields"]
    category_fields: list[dict[str, Any]] = []
    category_name: str | None = None

    if request.category_id:
        category = get_category(scope, request.category_id)
        if category is None:
            raise HTTPException(status_code=404, detail="Category not found.")
        category_name = category["name"]
        category_fields = [
            {**field, "is_custom": True, "category": "Custom"} for field in category["fields"]
        ]

    typed = [a for a in brain_db.list_past_answers(scope, user["id"]) if a.get("source") == "typed"]
    candidates = brain_candidates(profile_fields, category_fields, brain_db.list_facts(scope), typed)
    response = ai_fill.hold_declarations(request, build_fill_response(request, candidates))
    client = get_client()
    if client is not None:
        try:
            response = ai_fill.run(client, scope, user["id"], request, response, candidates,
                                   deadline=time.monotonic() + ai_timeout_seconds())
        except Exception:  # noqa: BLE001 - the form still gets plain matching's values
            logger.exception("AI fill failed")
            response = response.model_copy(update={"ai_status": "unavailable",
                                                   "ai_message": "The AI step failed."})
    response = ai_fill.explain_declarations(request, response, typed)
    page_label = request.title.strip() or "a page"
    category_suffix = f' using "{category_name}"' if category_name else ""
    log_activity(
        scope,
        "fill.completed",
        "Form filled",
        f"{len(response.fills)} of {len(request.fields)} fields matched on {page_label}{category_suffix}.",
        {
            "url": request.url,
            "title": request.title,
            "matched": len(response.fills),
            "total": len(request.fields),
            "category_id": request.category_id,
            "category_name": category_name,
            "ai_status": response.ai_status,
            "needs_you": len(response.needs_you),
        },
    )
    return response


@app.post("/api/v1/fill/answers", response_model=AnswersResponse)
def save_fill_answers(scope: CurrentScope, user: CurrentUser, request: AnswersRequest) -> dict:
    """The final text of written answers, sent by the extension when a form is submitted."""
    saved = brain_db.add_past_answers(scope, user["id"], [
        {"company": request.company, "role": request.role, "question": item.question,
         "answer": item.answer, "edited_by_user": item.edited, "url": request.url, "source": item.source}
        for item in request.answers
    ])
    return {"saved": saved}


if WEB_DIST_DIR.is_dir():
    assets_dir = WEB_DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")

        if full_path:
            candidate = (WEB_DIST_DIR / full_path).resolve()
            try:
                candidate.relative_to(WEB_DIST_DIR.resolve())
            except ValueError as exc:
                raise HTTPException(status_code=404, detail="Not Found") from exc

            if candidate.is_file():
                return FileResponse(candidate)

        index_file = WEB_DIST_DIR / "index.html"
        if not index_file.is_file():
            raise HTTPException(status_code=404, detail="Frontend build not found")

        return FileResponse(index_file)

else:

    @app.get("/{full_path:path}", include_in_schema=False)
    def frontend_not_built(full_path: str) -> JSONResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")

        return JSONResponse(
            status_code=404,
            content={
                "detail": (
                    "Frontend build not found. Run `npm --prefix web run build`, "
                    "or use the Vite dev server at http://localhost:5173."
                )
            },
        )
