from __future__ import annotations

from typing import Any, Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field

FieldType = Literal["text", "email", "phone", "url", "long_text", "number", "date"]


class FieldDescriptor(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    tag: Literal["input", "textarea", "select"]
    type: str | None = None
    name: str | None = None
    input_id: str | None = Field(default=None, alias="inputId")
    label: str | None = None
    placeholder: str | None = None
    aria_label: str | None = Field(default=None, alias="ariaLabel")
    autocomplete: str | None = None
    required: bool = False
    options: list[str] = Field(default_factory=list)


class FillRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    url: str = ""
    title: str = ""
    category_id: str | None = Field(default=None, alias="categoryId")
    fields: list[FieldDescriptor] = Field(default_factory=list)


class FillSuggestion(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    value: str
    matched_key: str | None = Field(default=None, alias="matchedKey")
    label: str | None = None
    field_type: FieldType = Field(default="text", alias="fieldType")
    source_id: str | None = Field(default=None, alias="sourceId")


class FillResponse(BaseModel):
    fills: list[FillSuggestion] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str = "auto-form-app"
    version: str


class ProfileField(BaseModel):
    key: str
    label: str
    category: str
    value: str
    type: FieldType = "text"
    source_id: str | None = None
    source_name: str | None = None
    source_kind: str | None = None


class ProfileResponse(BaseModel):
    fields: list[ProfileField]
    updated_at: str | None = None


class ProfileUpdateRequest(BaseModel):
    values: dict[str, str] = Field(default_factory=dict)


class CategoryField(BaseModel):
    key: str
    label: str
    value: str
    type: FieldType = "text"
    source_id: str | None = None
    source_name: str | None = None
    source_kind: str | None = None


class CategorySummary(BaseModel):
    id: str
    name: str
    description: str
    field_count: int
    created_at: str
    updated_at: str


class CategoryDetail(CategorySummary):
    fields: list[CategoryField] = Field(default_factory=list)


class CategoryListResponse(BaseModel):
    items: list[CategorySummary]
    total: int


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=240)
    template_id: str | None = None


class TemplateField(BaseModel):
    label: str
    type: FieldType
    value: str = ""


class CategoryTemplate(BaseModel):
    id: str
    group: str
    name: str
    description: str
    fields: list[TemplateField]


class CategoryTemplateListResponse(BaseModel):
    items: list[CategoryTemplate]


class JsonDocument(BaseModel):
    text: str


class JsonEditRequest(BaseModel):
    text: str
    dry_run: bool = Field(default=False, description="Check the text and list changes without saving.")


class JsonProblem(BaseModel):
    path: str = Field(description="Where the problem is, such as fields[2].value. Empty for syntax errors.")
    message: str
    line: int | None = None


class JsonChange(BaseModel):
    kind: Literal["added", "updated", "removed"]
    label: str


class JsonEditResponse(BaseModel):
    valid: bool
    saved: bool = False
    errors: list[JsonProblem] = Field(default_factory=list)
    changes: list[JsonChange] = Field(default_factory=list)
    category_id: str | None = None


class CategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    description: str | None = Field(default=None, max_length=240)


class CategoryFieldCreateRequest(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    value: str = Field(default="", max_length=5000)
    type: FieldType = "text"
    source_id: str | None = None


class CategoryFieldUpdateRequest(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=80)
    value: str | None = Field(default=None, max_length=5000)
    type: FieldType | None = None
    source_id: str | None = None


class DocumentJob(BaseModel):
    step: Literal["read", "facts", "done"]
    status: Literal["queued", "running", "ready", "failed", "waiting_for_key"]
    error: str | None = None


class DataSourceSummary(BaseModel):
    id: str
    name: str
    original_filename: str
    extension: str
    kind: str
    content_type: str | None = None
    size_bytes: int
    status: str
    char_count: int
    created_at: str
    job: DocumentJob | None = None


class DataSourceDetail(DataSourceSummary):
    preview_text: str = ""
    linked_fields: list[str] = Field(default_factory=list)


class DataSourceListResponse(BaseModel):
    items: list[DataSourceSummary]
    total: int


class ActivityEvent(BaseModel):
    id: str
    username: str | None = None
    event_type: str
    title: str
    description: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str


class ActivityListResponse(BaseModel):
    items: list[ActivityEvent]
    total: int


class OverviewStats(BaseModel):
    data_sources: int
    categories: int
    profile_filled: int
    profile_total: int
    fill_requests: int
    activity_events: int


class OverviewResponse(BaseModel):
    stats: OverviewStats
    recent_sources: list[DataSourceSummary]
    recent_activity: list[ActivityEvent]


class SignupRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(max_length=32)
    password: str = Field(max_length=128)


class Workspace(BaseModel):
    id: str
    name: str
    role: Literal["owner", "member"]
    member_count: int


class AccountResponse(BaseModel):
    id: str
    username: str
    workspaces: list[Workspace]


class TokenResponse(BaseModel):
    token: str
    account: AccountResponse


class WorkspaceMember(BaseModel):
    user_id: str
    username: str
    role: Literal["owner", "member"]
    joined_at: str


class WorkspaceDetail(BaseModel):
    id: str
    name: str
    role: Literal["owner", "member"]
    members: list[WorkspaceMember]


class WorkspaceUpdateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class MemberAddRequest(BaseModel):
    username: str = Field(min_length=1, max_length=32)
