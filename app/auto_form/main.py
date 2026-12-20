from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .db import (
    UPLOADS_DIR,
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
    log_activity,
    update_category,
    update_category_field,
    update_profile,
)
from .documents import (
    ACCEPTED_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    accepted_extensions_label,
    build_preview,
    classify_kind,
    default_name,
    extract_text,
)
from .matching import build_fill_response
from .models import (
    ActivityListResponse,
    CategoryCreateRequest,
    CategoryDetail,
    CategoryFieldCreateRequest,
    CategoryFieldUpdateRequest,
    CategoryListResponse,
    CategoryUpdateRequest,
    DataSourceDetail,
    DataSourceListResponse,
    FillRequest,
    FillResponse,
    HealthResponse,
    OverviewResponse,
    ProfileResponse,
    ProfileUpdateRequest,
)

BASE_DIR = Path(__file__).resolve().parent
WEB_DIST_DIR = BASE_DIR.parents[1] / "web" / "dist"

init_db()

app = FastAPI(
    title="Auto Form",
    version=__version__,
    description="Companion web app for the Auto Form browser extension.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(version=__version__)


@app.get("/api/v1/overview", response_model=OverviewResponse)
def overview() -> dict:
    return get_overview()


@app.get("/api/v1/profile", response_model=ProfileResponse)
def read_profile() -> dict:
    return get_profile()


@app.put("/api/v1/profile", response_model=ProfileResponse)
def save_profile(request: ProfileUpdateRequest) -> dict:
    too_long = [key for key, value in request.values.items() if len(value) > 5000]
    if too_long:
        raise HTTPException(
            status_code=422,
            detail=f"Profile fields are limited to 5000 characters: {', '.join(too_long)}",
        )

    try:
        return update_profile(request.values)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/categories", response_model=CategoryListResponse)
def read_categories() -> dict:
    items = list_categories()
    return {"items": items, "total": len(items)}


@app.post("/api/v1/categories", response_model=CategoryDetail, status_code=201)
def add_category(request: CategoryCreateRequest) -> dict:
    name = request.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Category name cannot be empty.")

    try:
        return create_category(name=name, description=request.description)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/categories/{category_id}", response_model=CategoryDetail)
def read_category(category_id: str) -> dict:
    category = get_category(category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found.")
    return category


@app.patch("/api/v1/categories/{category_id}", response_model=CategoryDetail)
def edit_category(category_id: str, request: CategoryUpdateRequest) -> dict:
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
        return update_category(category_id, changes)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete("/api/v1/categories/{category_id}", status_code=204)
def remove_category(category_id: str) -> Response:
    deleted = delete_category(category_id)
    if deleted is None:
        raise HTTPException(status_code=404, detail="Category not found.")
    return Response(status_code=204)


@app.post(
    "/api/v1/categories/{category_id}/fields",
    response_model=CategoryDetail,
    status_code=201,
)
def add_category_field(category_id: str, request: CategoryFieldCreateRequest) -> dict:
    label = request.label.strip()
    if not label:
        raise HTTPException(status_code=422, detail="Label cannot be empty.")

    try:
        return create_category_field(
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
def edit_category_field(
    category_id: str, key: str, request: CategoryFieldUpdateRequest
) -> dict:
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
        return update_category_field(category_id, key, changes)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete(
    "/api/v1/categories/{category_id}/fields/{key}",
    response_model=CategoryDetail,
)
def remove_category_field(category_id: str, key: str) -> dict:
    try:
        return delete_category_field(category_id, key)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/data-sources", response_model=DataSourceListResponse)
def read_data_sources() -> dict:
    items = list_data_sources()
    return {"items": items, "total": len(items)}


@app.post("/api/v1/data-sources", response_model=DataSourceDetail, status_code=201)
async def upload_data_source(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
) -> dict:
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
        text = extract_text(data, extension)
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

    log_activity(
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
def read_data_source(source_id: str) -> dict:
    source = get_data_source(source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Data source not found.")
    return source


@app.get("/api/v1/data-sources/{source_id}/download")
def download_data_source(source_id: str) -> FileResponse:
    source = get_data_source(source_id)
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
def remove_data_source(source_id: str) -> Response:
    source = delete_data_source(source_id)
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
def read_activity(limit: int = Query(default=100, ge=1, le=200)) -> dict:
    return {"items": list_activity(limit), "total": count_activity()}


@app.post("/api/v1/fill", response_model=FillResponse, response_model_exclude_none=True)
def fill(request: FillRequest) -> FillResponse:
    profile_fields = get_profile()["fields"]
    category_fields: list[dict[str, Any]] = []
    category_name: str | None = None

    if request.category_id:
        category = get_category(request.category_id)
        if category is None:
            raise HTTPException(status_code=404, detail="Category not found.")
        category_name = category["name"]
        category_fields = [
            {**field, "is_custom": True, "category": "Custom"} for field in category["fields"]
        ]

    response = build_fill_response(request, [*profile_fields, *category_fields])
    page_label = request.title.strip() or "a page"
    category_suffix = f' using "{category_name}"' if category_name else ""
    log_activity(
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
        },
    )
    return response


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
