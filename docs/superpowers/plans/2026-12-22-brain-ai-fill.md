# Brain and AI Form Filling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn everything a workspace has saved (profile, categories, documents, facts, past answers) into a "brain", and use Sarvam's `sarvam-105b` to fill every field of a job form in one request: converting values, picking options and writing human-sounding answers fitted to a pasted job description.

**Architecture:**
- **Uploads.** Each upload is read into text: locally, or through Sarvam Document AI for scans and photos. The text is split into keyword-searchable "pieces" (SQLite FTS5), and a background job asks Sarvam to pull out editable "facts".
- **Fills.** `POST /api/v1/fill` runs plain matching, then a server-side loop with Sarvam (values call → writing call → one rewrite pass). It validates every value and returns one response. If AI fails, it falls back to plain matching.
- **Extension.** It reads richer field details (radio groups, checkboxes, limits, help text), sends the pasted "More context" text, waits, fills, marks what the AI did, and on submit sends back the final text of written answers.

**Tech Stack:** FastAPI, SQLite (FTS5), httpx, pypdf/python-docx; React 19, Vite, Tailwind v4; WXT MV3 extension; pytest, Playwright (Python) for the browser check.

**Spec:** `docs/superpowers/specs/2026-12-22-brain-ai-fill-design.md`

## Global Constraints

- **Sarvam chat endpoint:** `POST https://api.sarvam.ai/v2/chat/completions`
  - header `api-subscription-key: <SARVAM_API_KEY>`
  - model `sarvam-105b`
  - `response_format: {"type": "json_schema", "json_schema": {..., "strict": true}}`
  - always send `max_tokens` and `reasoning_effort`; reasoning tokens count against `max_tokens`
- **Sarvam Document AI parse:** `/doc-ai/v1/job/parse`, an async job. At most 20 pages per job, for PDF, JPEG, PNG, TIFF and DOCX. The exact create, upload, status and download steps are unconfirmed: read https://docs.sarvam.ai/doc-ai/api/document-intelligence/languages-formats-limits before Task 4.
- **Rate limit:** 60 requests per minute on pay-as-you-go. Handle 429 and 503 with one backoff retry. A 402 means "out of credits" and must never be retried.
- **API key:** read only from the server environment `SARVAM_API_KEY`. Never sent to the browser or extension. The web app only shows whether it is set.
- **One key for the whole app:** every account and workspace uses it, with no per-workspace gating. AI is on whenever a key is set.
- **Sensitive facts are never sent to Sarvam at fill time:** government IDs (PAN, Aadhaar, passport), bank account and IFSC, card numbers, date of birth. They are filled only by plain matching.
- **One request per fill** from extension to app. Nothing is filled before the full response. The server time limit is `AUTO_FORM_AI_TIMEOUT_SECONDS`, default `90`. On failure or timeout, return plain matching's values with `ai_status: "unavailable"`.
- **Never overwrite** a field that already had a value when scanned.
- **Declarations** (AI-use, "I confirm", criminal record, visa or sponsorship, relatives at the company, consent, notice-period promises) are filled only from the user's standing answers. Otherwise they're left empty and listed in "needs you".
- **Writing rules** for written answers:
  - first person, plain words, contractions, varied sentence length
  - at least one concrete detail from the brain and one from the context or company
  - none of the banned phrases: "I am thrilled", "I'm thrilled", "excited to", "I am writing to express", "passionate about", "leverage", "synergy", "delve", "in today's fast-paced world", "I believe I would be a great fit"
  - no em dashes; no closing summary sentence
  - fit `maxlength`; otherwise 60–120 words for "why" questions, one sentence for short text fields
  - never claim anything not in the brain
- **Who owns what:** facts, pieces, documents and standing answers are per workspace. Past answers and writing notes are per user within a workspace.
- **Pieces:** about 1,500 characters each, split on paragraph boundaries, keeping page numbers. At most 6 pieces or 8,000 characters added to a fill.
- **Scanned PDF threshold:** under 200 extracted characters per page on average.
- **Accepted uploads:** add `.jpg`, `.jpeg` and `.png` to the existing types. The 10 MB limit stays.
- **Data rules:** all data is scoped by `workspace_id` through `Scope`. New tables are created in `init_db()`, which backs up the database first, as today.
- **Version:** 0.3.0 in all the places 0.2.0 appears today (`app/auto_form/__init__.py`, `app/pyproject.toml`, `app/uv.lock`, both `package.json` and lock files, `tests/test_api.py` health check, docs).
- **Tests never call the real Sarvam API or the rate service.** Use the fakes from Task 1 and Task 7.
- **Commands:**
  - backend tests `cd app && uv run pytest -q`
  - contract `cd app && uv run python scripts/export_openapi.py`, then `npm --prefix extension run generate:api`
  - web `npm --prefix web run build`
  - extension `npm --prefix extension run compile && npm --prefix extension run build`
- **Frontend basics on every UI task:**
  - visible labels and focus states
  - keyboard reachable, pointer cursor on buttons
  - errors next to the field
  - loading, empty and error states
  - no overflow at 375px
  - text sizes from the existing `ui/` components
- **Work on branch `dev`.** Commit after each task, by path.

## Review Focus

1. **Sensitive text leaking through pieces.** Raw document text sent at fill time can contain a PAN or account number even though the fact is marked sensitive. Expect sensitive patterns to be masked in every piece sent to Sarvam (Task 3 test `test_redact_masks_ids`; Task 8 test `test_fill_prompt_never_contains_sensitive_values`).
2. **Empty or broken AI output.** With reasoning on, `max_tokens` can be used up, giving empty `content` or JSON that doesn't fit the schema. Expect one retry, then plain matching with `ai_status: "unavailable"`, not a 500 (Task 1 `test_chat_json_retries_once_on_bad_json`; Task 8 `test_fill_falls_back_when_ai_breaks`).
3. **Option values that differ only in case or spacing.** For example, "yes" vs "Yes", or "Immediate " vs "Immediate". Expect the value to be mapped to the exact option text, or dropped if nothing matches (Task 8 `test_option_values_normalised_to_exact_option`).
4. **A field the user typed in.** If the AI returns a value for it anyway, it must not be filled, on the server or at apply time if the user typed while waiting (Task 8 `test_fields_with_current_value_never_returned`; Task 10 browser check "typed while waiting").
5. **Long or deleted documents.** A 45-page scan must be parsed in 20-page parts. A document deleted while its job runs must end the job quietly, without leftover pieces or facts (Task 4 `test_scan_split_into_20_page_parts`, `test_job_stops_when_source_deleted`).

---

### Task 1: Sarvam client and AI settings

**Files:**
- Create: `app/auto_form/sarvam.py`
- Create: `app/tests/fakes.py`
- Modify: `app/pyproject.toml` (move `httpx>=0.27.0` from dev to main dependencies), `app/uv.lock`
- Modify: `app/tests/conftest.py` (set `AUTO_FORM_DISABLE_WORKER=1` and unset `SARVAM_API_KEY` before importing the app)
- Test: `app/tests/test_sarvam.py`

**Interfaces:**
- Produces:
  - `class AIUnavailable(Exception)`: no key, timeout, 402, 4xx/5xx after retry, or unparseable output. `str(exc)` is a short reason.
  - `class SarvamClient` with:
    - `chat_json(messages: list[dict], schema: dict, *, name: str, max_tokens: int, reasoning_effort: str | None = "low", timeout: float) -> dict`, which returns the parsed JSON object
    - `parse_document(data: bytes, filename: str, *, timeout: float) -> str`, which returns markdown. Task 4 implements it; here it raises `NotImplementedError`.
  - `get_client() -> SarvamClient | None`: `None` when `SARVAM_API_KEY` is empty.
  - `set_client(client: SarvamClient | None) -> None`, a test override. `get_client()` returns the override if one is set.
  - `ai_timeout_seconds() -> float`: from `AUTO_FORM_AI_TIMEOUT_SECONDS`, default `90.0`.
  - `MODEL = os.environ.get("AUTO_FORM_SARVAM_MODEL", "sarvam-105b")`
  - `record_usage` callback hook: `SarvamClient(api_key, on_usage: Callable[[str, int, int], None] | None)` calls `on_usage(name, prompt_tokens, completion_tokens)` after each successful call. Task 2 wires it to the `ai_usage` table.
  - `tests/fakes.py: class FakeSarvam(SarvamClient)` with:
    - `responses: list[dict | Exception]`, consumed in order
    - `calls: list[dict]`, each recording `name`, `messages`, `schema`
    - `parsed_documents: dict[str, str]`, filename → markdown for `parse_document`

- [ ] **Step 1: Write failing tests** in `app/tests/test_sarvam.py` using `httpx.MockTransport`. The client takes an optional `transport` argument for tests:

```python
def test_chat_json_sends_key_model_schema_and_limits(): ...
    # assert request.url == "https://api.sarvam.ai/v2/chat/completions"
    # assert request.headers["api-subscription-key"] == "k"
    # body["model"] == "sarvam-105b"; body["max_tokens"] == 500; body["reasoning_effort"] == "low"
    # body["response_format"]["type"] == "json_schema"; body["response_format"]["json_schema"]["strict"] is True
    # returns {"a": 1} when message.content == '{"a": 1}'
def test_chat_json_retries_once_on_bad_json():   # first content "", second '{"a":1}' -> {"a":1}; 2 requests
def test_chat_json_raises_after_second_bad_json(): # both "" -> AIUnavailable
def test_429_retried_once_then_ok(): ...
def test_402_not_retried():                      # AIUnavailable("Sarvam credits are used up."), 1 request
def test_timeout_raises_ai_unavailable(): ...
def test_usage_callback_receives_token_counts(): # usage {"prompt_tokens": 10, "completion_tokens": 4} -> on_usage("x", 10, 4)
def test_get_client_none_without_key(monkeypatch): ...
```

- [ ] **Step 2: Run** `cd app && uv run pytest tests/test_sarvam.py -v`. Expected: FAIL, module not found.
- [ ] **Step 3: Implement `sarvam.py`.**
  - Use synchronous `httpx.Client`, because FastAPI runs the sync `fill` route in a thread.
  - Strip a leading `json` code fence from `content` before `json.loads`.
  - On 429 or 503, back off once (1 second) and retry.
- [ ] **Step 4: Run** the tests again. Expected: PASS. Then run `uv run pytest -q`. Expected: all 58 earlier tests still pass.
- [ ] **Step 5: Commit** `git add -- app/auto_form/sarvam.py app/tests/fakes.py app/tests/test_sarvam.py app/tests/conftest.py app/pyproject.toml app/uv.lock && git commit -m "Add Sarvam client with JSON-schema calls, retries and usage hook"`

### Task 2: Brain tables and storage functions

**Files:**
- Create: `app/auto_form/brain_db.py`: all brain queries. It uses `db._connect`, `db.now_iso` and `Scope`.
- Modify: `app/auto_form/db.py`: add the new `CREATE TABLE` statements to `_SCHEMA`. On `delete_data_source`, also delete that source's pieces and jobs, and its unedited, unconfirmed facts. Edited or confirmed facts keep `source_id` and gain `source_deleted = 1`.
- Test: `app/tests/test_brain_db.py`

**Interfaces:**
- Produces these tables, all with `workspace_id TEXT NOT NULL`:
  - **`brain_facts`**
    - `id TEXT PK`, `label`, `value`
    - `unit TEXT DEFAULT 'none'`, `period TEXT DEFAULT 'none'`
    - `kind TEXT CHECK(kind IN ('fact','story'))`
    - `source_id TEXT NULL`, `page INTEGER NULL`, `confidence REAL`
    - `status TEXT CHECK(status IN ('suggested','confirmed','rejected'))`
    - `sensitive INTEGER`, `edited INTEGER DEFAULT 0`, `source_deleted INTEGER DEFAULT 0`
    - `created_at`, `updated_at`
  - **`brain_pieces`**: `id TEXT PK`, `source_id`, `page INTEGER NULL`, `ordinal INTEGER`, `text`. Plus `brain_pieces_fts`, an FTS5 virtual table with `content='brain_pieces'`, `content_rowid='rowid'`, columns `text`, kept in sync by triggers.
  - **`document_jobs`**:
    - `source_id TEXT PK`
    - `step TEXT CHECK(step IN ('read','facts','done'))`
    - `status TEXT CHECK(status IN ('queued','running','ready','failed','waiting_for_key'))`
    - `error TEXT NULL`, `attempts INTEGER`, `updated_at`
  - **`standing_answers`**: `id`, `question`, `answer`, `updated_at`
  - **`past_answers`**: `id`, `user_id`, `company`, `role`, `question`, `answer`, `edited_by_user INTEGER`, `url`, `created_at`
  - **`user_writing_notes`**: `user_id`, `workspace_id`, `notes`, `updated_at`, with PK `(workspace_id, user_id)`
  - **`ai_usage`**: no workspace, app-wide. `day TEXT`, `name TEXT`, `requests INTEGER`, `prompt_tokens INTEGER`, `completion_tokens INTEGER`, with PK `(day, name)`
- Produces these functions:
  - **Facts:**
    - `list_facts(scope, *, include_rejected=False) -> list[dict]`
    - `create_fact(scope, **fields) -> dict`
    - `update_fact(scope, fact_id, changes: dict) -> dict | None`, which sets `edited=1` when `label` or `value` changes
    - `delete_fact(scope, fact_id) -> bool`
    - `replace_source_facts(scope, source_id, facts: list[dict]) -> int`: removes that source's unedited, unconfirmed facts, then inserts. Returns the count inserted.
  - **Pieces:**
    - `replace_source_pieces(scope, source_id, pieces: list[Piece]) -> None`
    - `search_pieces(scope, terms: list[str], *, limit: int = 6, max_chars: int = 8000) -> list[dict]`, returning `{id, source_id, source_name, page, text}`
  - **Jobs:**
    - `upsert_job(scope, source_id, step, status, error=None) -> None`
    - `get_job(scope, source_id) -> dict | None`
    - `pending_jobs() -> list[tuple[Scope, str]]`: all workspaces, status in `queued`/`running`, plus `waiting_for_key` when a key is set
  - **Standing answers:** `list_standing_answers(scope)`, `create_standing_answer(scope, question, answer)`, `update_standing_answer(scope, id, question, answer)`, `delete_standing_answer(scope, id)`
  - **Past answers:**
    - `list_past_answers(scope, user_id)`
    - `add_past_answers(scope, user_id, items: list[dict]) -> int`
    - `update_past_answer(scope, user_id, id, answer)`, `delete_past_answer(scope, user_id, id)`
    - `similar_past_answers(scope, user_id, question: str, company: str | None, limit=5) -> list[dict]`: rank by shared words with the question; same company first; `edited_by_user` first on ties
  - **Writing notes:** `get_writing_notes(scope, user_id) -> str`, `set_writing_notes(scope, user_id, notes) -> str`
  - **Usage:** `record_usage(name, prompt_tokens, completion_tokens) -> None`, `usage_this_month() -> dict` with `{requests, prompt_tokens, completion_tokens, estimated_inr}`. Estimate at ₹10 per 1M prompt tokens and ₹25 per 1M completion tokens.
- `Piece` is defined in Task 3. Here, accept any objects with `.page`, `.ordinal` and `.text`.

- [ ] **Step 1: Write failing tests.**

```python
def test_facts_are_scoped_to_workspace(): ...      # fact created in A not listed in B
def test_update_fact_marks_edited(): ...
def test_replace_source_facts_keeps_edited_and_confirmed(): ...
def test_delete_source_keeps_edited_fact_marked_deleted(): ...  # source_deleted == 1, pieces gone
def test_search_pieces_ranks_and_caps_chars(): ...  # 10 matching pieces of 1500 chars -> <= 6 and sum(len) <= 8000
def test_search_pieces_empty_terms_returns_empty(): ...
def test_past_answers_are_per_user(): ...           # user 1 answers not in user 2's list, same workspace
def test_similar_past_answers_prefers_same_company_and_edited(): ...
def test_usage_this_month_estimates_cost(): ...     # 1_000_000 prompt + 1_000_000 completion -> estimated_inr == 35.0
def test_init_db_adds_tables_to_existing_db(): ...  # open a copy of a 0.2.0-shaped db (from test_migration fixtures), init_db, tables exist
```

- [ ] **Step 2: Run** `uv run pytest tests/test_brain_db.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.**
  - FTS5 query: quote each term, join them with `OR`, and order by `bm25`.
  - Wire `sarvam.get_client()` so it constructs `SarvamClient(key, on_usage=brain_db.record_usage)`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: PASS.
- [ ] **Step 5: Commit** these files: "Add brain tables: facts, pieces, jobs, standing and past answers, usage".

### Task 3: Pieces, redaction and the sensitive detector

**Files:**
- Create: `app/auto_form/pieces.py`
- Create: `app/auto_form/sensitive.py`
- Test: `app/tests/test_pieces.py`, `app/tests/test_sensitive.py`

**Interfaces:**
- Produces:
  - `@dataclass Piece(page: int | None, ordinal: int, text: str)`
  - `split_pieces(pages: list[str], *, target: int = 1500) -> list[Piece]`: one entry per page, in page order. Pages are 1-based. For non-paged text, pass a one-item list and `page` becomes `None`.
  - `search_terms(texts: list[str], *, limit: int = 24) -> list[str]`: lowercased words of 3+ letters, stop words removed, de-duplicated, in order.
  - `is_sensitive(label: str, value: str) -> bool`
  - `redact(text: str) -> str`: replaces sensitive patterns with `[hidden]`.

- [ ] **Step 1: Write failing tests.**

```python
def test_split_keeps_paragraphs_and_pages():  # 2 pages, 4000 chars each -> every piece <= 1800, pages preserved, ordinal increasing
def test_split_never_cuts_mid_word(): ...
def test_split_single_huge_paragraph_hard_wraps_at_whitespace(): ...
def test_search_terms_drop_stop_words(): assert search_terms(["What is your notice period?"]) == ["notice", "period"]
@pytest.mark.parametrize("label,value", [("PAN", "ABCDE1234F"), ("Aadhaar number", "1234 5678 9012"),
    ("Passport", "K1234567"), ("Bank account", "123456789012"), ("IFSC", "HDFC0001234"),
    ("Card", "4111 1111 1111 1111"), ("Date of birth", "1998-04-02")])
def test_sensitive_detected(label, value): assert is_sensitive(label, value)
@pytest.mark.parametrize("label,value", [("Annual CTC", "1800000"), ("Phone", "+91 98765 43210"), ("City", "Pune")])
def test_not_sensitive(label, value): assert not is_sensitive(label, value)
def test_redact_masks_ids():
    out = redact("PAN: ABCDE1234F, Aadhaar 1234 5678 9012, A/c 123456789012, IFSC HDFC0001234")
    assert "ABCDE1234F" not in out and "1234 5678 9012" not in out and "123456789012" not in out and "HDFC0001234" not in out
    assert out.count("[hidden]") == 4
def test_redact_keeps_salary_and_phone():
    assert redact("CTC 18,00,000; call +91 98765 43210") == "CTC 18,00,000; call +91 98765 43210"
```

- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement** with regexes. Patterns:
  - PAN `[A-Z]{5}\d{4}[A-Z]`
  - Aadhaar `\b\d{4}\s?\d{4}\s?\d{4}\b`
  - IFSC `[A-Z]{4}0[A-Z0-9]{6}`
  - cards: 13–19 digits passing a Luhn check
  - bank accounts: 9–18 digits next to "a/c", "account" or "acct"
  - passport `[A-Z]\d{7}` near "passport"
  - date of birth: a date near "birth" or "DOB"

  Label keywords alone also make a fact sensitive. Phone numbers like `+91 98765 43210` must not match: require the account-number context, and treat a leading `+` country code as a phone.
- [ ] **Step 4: Run** the tests. Expected: PASS.
- [ ] **Step 5: Commit**: "Add piece splitting, search terms, sensitive detection and redaction".

### Task 4: Reading documents and the background job

**Files:**
- Modify: `app/auto_form/documents.py`: accept `.jpg .jpeg .png`. Add `extract_pages(data, extension) -> list[str]`, which returns per-page text for PDF and a single item otherwise. Add `looks_scanned(pages: list[str]) -> bool`, true when the average is under 200 characters per page.
- Modify: `app/auto_form/sarvam.py`: implement `parse_document`, following the Document AI page read first. Split PDFs over 20 pages into 20-page parts with `pypdf.PdfWriter`, and join the results in order.
- Create: `app/auto_form/fact_extraction.py`
- Create: `app/auto_form/brain_jobs.py`
- Modify: `app/auto_form/main.py`:
  - After `create_data_source` in the upload route, call `brain_jobs.enqueue(scope, source_id)`. Image files skip local text extraction: set `preview_text=""` and let the job fill pieces.
  - On startup, unless `AUTO_FORM_DISABLE_WORKER=1`, call `brain_jobs.start_worker()`. Use FastAPI lifespan.
- Modify: `app/auto_form/models.py`: `DataSourceSummary`/`DataSourceDetail` gain `job: DocumentJob | None` (`step`, `status`, `error`).
- Modify: `app/auto_form/db.py`: data source rows include their job.
- Test: `app/tests/test_brain_jobs.py`

**Interfaces:**
- Consumes: Task 1 `get_client`, `AIUnavailable`; Task 2 job, piece and fact functions; Task 3 `split_pieces`, `is_sensitive`.
- Produces:
  - `fact_extraction.extract_facts(client, *, document_name: str, pages: list[str]) -> list[dict]`
    - Each dict has the `brain_facts` fields except ids and timestamps, with `status="suggested"` and `sensitive=is_sensitive(label, value)`.
    - Long documents are sent in parts of up to 60,000 characters, and the results are de-duplicated by `(label.lower(), value)`.
    - Schema `{"facts": [{"label": str, "value": str, "unit": str, "period": "year"|"month"|"none", "kind": "fact"|"story", "page": int|null, "confidence": number}]}`
    - Call with `name="facts"`, `max_tokens=4000`, `reasoning_effort="low"`.
  - The prompt says to extract only what the document states, and never infer.
    - **Stories:** 1–2 sentence achievement or project lines, in the user's own words where possible.
    - **Salary:** keep the numbers exactly as written, with `unit` set to a currency code and `period` set.
  - `brain_jobs.enqueue(scope, source_id) -> None`
  - `brain_jobs.process(scope, source_id) -> None`, which runs one job to the end:
    1. **read:** local text, or `parse_document` if scanned or an image
    2. **pieces:** `split_pieces` then `replace_source_pieces`
    3. **facts:** `extract_facts` then `replace_source_facts`
    4. **done**
  - Errors and missing keys:
    - With no key, keep the pieces from local text and set status `waiting_for_key`.
    - On `AIUnavailable`, set `failed` with the reason. A **Retry** re-enqueues.
    - If the source is gone at any step, delete its job and return.
  - `brain_jobs.run_pending() -> int`: processes all pending jobs and returns the count. Tests use this.
  - `brain_jobs.queue_missing() -> int`: enqueues every data source in every workspace that has no job yet (documents uploaded before 0.3.0), and returns the count.
  - `brain_jobs.start_worker() -> None`: calls `queue_missing()` first, then starts a daemon thread that runs `run_pending` whenever `enqueue` signals, and every 30 seconds.
  - `POST /api/v1/data-sources/{source_id}/read-again` → `DataSourceDetail`. It re-enqueues the job and reads the stored file from `UPLOADS_DIR`.

- [ ] **Step 1: Write failing tests**, all using `FakeSarvam` through `set_client`.

```python
def test_text_pdf_makes_pieces_and_suggested_facts(): # upload small PDF; run_pending(); job.status == "ready"; facts have status "suggested", source_id set
def test_scanned_pdf_goes_to_document_ai(): ...       # pdf with blank pages -> FakeSarvam.parse_document called
def test_scan_split_into_20_page_parts(): ...         # 45-page blank pdf -> parse_document called 3 times, results joined in order
def test_image_upload_accepted_and_parsed(): ...      # .png -> 201, then parsed via parse_document
def test_no_key_keeps_pieces_and_waits(): ...         # set_client(None); status "waiting_for_key"; pieces exist; no facts
def test_ai_failure_marks_failed_and_retry_works(): ... # FakeSarvam raises AIUnavailable("x") -> "failed", error "x"; read-again with good fake -> "ready"
def test_job_stops_when_source_deleted(): ...         # delete during facts step (fake hook deletes) -> no job, no pieces, no facts
def test_sensitive_fact_flagged(): ...                # fake returns PAN fact -> sensitive is True
def test_read_again_rejects_other_workspace(): ...    # 404
def test_existing_sources_without_job_are_queued(): ... # source row inserted with no job -> queue_missing() == 1, then run_pending() reads it from UPLOADS_DIR
```

- [ ] **Step 2: Run** `uv run pytest tests/test_brain_jobs.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** as specified in Interfaces above.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: PASS.
- [ ] **Step 5: Commit**: "Read uploads into pieces and facts in a background job, with Sarvam Document AI for scans".

### Task 5: Brain API (facts, standing answers, past answers, writing notes, AI status)

**Files:**
- Create: `app/auto_form/brain_api.py`, a FastAPI `APIRouter` with prefix `/api/v1/brain`, included in `main.py`
- Modify: `app/auto_form/models.py`: request and response models below
- Modify: `app/auto_form/json_edit.py`:
  - `export_facts(facts)`, `read_facts(text, current) -> list[dict]`
  - `export_standing_answers(items)`, `read_standing_answers(text) -> list[dict]`
  - `export_past_answers(items)`, `read_past_answers(text) -> list[dict]`
  - Each export carries an `_instructions` block, and each reader reports line-numbered problems, as `read_category` does.
- Test: `app/tests/test_brain_api.py`

**Interfaces:**
- Consumes: Task 2 storage functions. `CurrentUser["id"]` gives the user id for per-user parts.
- Produces endpoints (all need `CurrentScope`; responses camelCase like the rest):
  - **Facts**
    - `GET /facts` → `{items: BrainFact[]}`, where `BrainFact` has `id, label, value, unit, period, kind, sourceId, sourceName, page, confidence, status, sensitive, edited, sourceDeleted`
    - `POST /facts` (manual facts get `status="confirmed"`)
    - `PATCH /facts/{id}` with any of `label, value, unit, period, kind, status, sensitive`
    - `DELETE /facts/{id}`
    - `GET /facts/json`, `PUT /facts/json` (`JsonEditRequest` with `dry_run`, returns `JsonEditResponse`)
  - **Standing answers:** `GET/POST /standing-answers`, `PUT/DELETE /standing-answers/{id}`, plus `GET/PUT /standing-answers/json`
  - **Past answers (current user only):** `GET /past-answers`, `PUT/DELETE /past-answers/{id}`, plus `GET/PUT /past-answers/json`
  - **Writing notes:** `GET /writing-notes` → `{notes}`, `PUT /writing-notes` with `{notes}` (max 2,000 characters)
  - **AI status:** `GET /api/v1/ai/status` → `{keySet: bool, model: str, usageThisMonth: {requests, promptTokens, completionTokens, estimatedInr}}`. It needs a logged-in user, but no workspace.

- [ ] **Step 1: Write failing tests.**

```python
def test_manual_fact_is_confirmed(): ...
def test_patch_fact_value_sets_edited(): ...
def test_facts_json_round_trip_and_dry_run(): ...      # dry_run returns changes, saves nothing
def test_facts_json_reports_line_of_bad_kind(): ...    # kind "opinion" -> problem with line number
def test_standing_answers_crud_and_json(): ...
def test_past_answers_hidden_from_other_member(): ...  # add member to workspace; member sees none of owner's past answers
def test_writing_notes_too_long_rejected(): ...        # 2001 chars -> 422
def test_ai_status_reports_key_and_never_the_key_itself(monkeypatch): # SARVAM_API_KEY="secret-123" -> keySet True and "secret-123" not in response.text
def test_brain_routes_require_workspace(): ...         # no X-Workspace-Id -> 400
```

- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: PASS.
- [ ] **Step 5: Commit**: "Add brain API for facts, standing answers, past answers, writing notes and AI status".

### Task 6: Richer fill request and plain matching over facts

**Files:**
- Modify: `app/auto_form/models.py`
- Modify: `app/auto_form/matching.py`: facts take part as candidates, including sensitive ones (plain matching is the only way those are filled). Fields with `current_value` are never matched.
- Test: `app/tests/test_matching_facts.py`; update `app/tests/test_api.py` only where field shapes changed

**Interfaces:**
- Produces model changes (aliases camelCase, all new fields optional with defaults, so old extensions keep working):
  - **`FieldDescriptor`**:
    - `tag` becomes `Literal["input","textarea","select","radio_group","checkbox"]`
    - new: `max_length: int | None` (`maxLength`), `min_length`, `pattern`, `min`, `max`, `step`, `help_text` (`helpText`), `current_value: str | None` (`currentValue`)
    - for `radio_group`, `options` holds each radio's label; for `checkbox`, `options` is `[]` and values are `"checked"`/`"unchecked"`
  - **`FillRequest`**: new `context: str = ""` (max 20,000 characters, longer is cut) and `page_heading: str | None` (`pageHeading`)
  - **`FillSuggestion`**: new `kind: Literal["matched","fact","converted","written","declaration"] = "matched"`, `confidence: float | None`, `needs_review: bool = False` (`needsReview`)
  - **`FillResponse`**: new
    - `ai_status: Literal["ok","partial","unavailable","off"] = "off"` (`aiStatus`)
    - `ai_message: str | None` (`aiMessage`)
    - `needs_you: list[NeedsYou] = []` (`needsYou`), where `NeedsYou` has `id: str, reason: str`
    - `company: str | None`, `role: str | None`
- Produces a function: `matching.brain_candidates(profile_fields, category_fields, facts) -> list[dict]`, the candidate list in `_profile_fields` shape. Facts become `is_custom=True` candidates with `key="fact:<id>"`, `source_id`, and `sensitive` carried through. Rejected facts are excluded.

- [ ] **Step 1: Write failing tests.**

```python
def test_fact_label_matches_field(): ...            # fact "Notice period" = "30 days" fills label "Notice period"
def test_sensitive_fact_filled_by_plain_match(): ... # fact "PAN" fills label "PAN number"
def test_rejected_fact_ignored(): ...
def test_field_with_current_value_not_matched(): ...
def test_old_field_shape_still_accepted(): ...      # request without new keys -> 200
def test_radio_group_and_checkbox_tags_accepted(): ...
```

- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement.** In `main.fill`, pass the workspace's facts to `build_fill_response`. AI is not added yet.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: PASS.
- [ ] **Step 5: Commit**: "Let facts take part in plain matching and accept richer field details".

### Task 7: Currency rates

**Files:**
- Create: `app/auto_form/rates.py`
- Test: `app/tests/test_rates.py`

**Interfaces:**
- Produces:
  - `currencies_in(text: str) -> set[str]`: ISO codes found from codes and symbols. `$`→USD, `€`→EUR, `£`→GBP, `₹`/"INR"/"lakh"/"LPA"→INR, plus `AED`, `SGD`, `CAD`, `AUD` and `JPY` by code.
  - `rates_from_inr(codes: set[str]) -> dict[str, float]`: units of each currency per 1 INR, from `https://api.frankfurter.app/latest?from=INR&to=...`. Cached in memory for 24 hours. Returns `{}` on any error, with a 5-second timeout.
  - `set_rate_fetcher(fn: Callable[[set[str]], dict[str, float]] | None)`, a test override. conftest sets a fetcher returning `{}` so tests never go online.

- [ ] **Step 1: Write failing tests.**

```python
def test_currencies_in_symbols_and_codes(): assert currencies_in("Expected salary ($/year) or AED") == {"USD", "AED"}
def test_inr_alone_needs_no_rates(): assert rates_from_inr({"INR"}) == {}
def test_rates_cached_for_a_day(): ...   # fetcher called once for two lookups
def test_fetch_error_returns_empty(): ...
```

- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the tests. Expected: PASS.
- [ ] **Step 5: Commit**: "Add daily currency rates for conversions".

### Task 8: The AI fill loop

**Files:**
- Create: `app/auto_form/ai_fill.py`, the loop and the prompt builders
- Create: `app/auto_form/fill_checks.py`, value validation and writing checks
- Modify: `app/auto_form/main.py`: `fill` takes `CurrentUser` too. After plain matching it calls `ai_fill.run(...)` when `get_client()` is set, and logs `ai_status` in the activity details.
- Test: `app/tests/test_fill_checks.py`, `app/tests/test_ai_fill.py`

**Interfaces:**
- Consumes:
  - Task 1 client
  - Task 2 `list_facts`, `search_pieces`, `similar_past_answers`, `list_standing_answers`, `get_writing_notes`
  - Task 3 `search_terms`, `redact`
  - Task 6 models and `brain_candidates`
  - Task 7 `currencies_in`, `rates_from_inr`
- Produces in `fill_checks.py`:
  - `exact_option(value: str, options: list[str]) -> str | None`: case- and whitespace-insensitive match, returning the option's exact text
  - `check_value(field: FieldDescriptor, value: str, kind: str, used: list[str]) -> tuple[str | None, str | None]`, returning `(clean_value, problem)`:
    - options → `exact_option`
    - checkbox → only `checked`/`unchecked`
    - `type=number` or a numeric `min`/`max` → must parse and be within range
    - email and url → simple shape check
    - `max_length` → trim to the last sentence end at or before the limit, else the last word boundary
    - `fact`/`converted` → `used` must contain an id starting with `profile:`, `cat:`, `fact:` or `piece:`
  - `ai_tells(text: str) -> list[str]`: banned phrases found (case-insensitive), plus `"em dash"` if `—` is present
  - `DECLARATION_PATTERN`, a compiled regex over label, help text and options: `\b(ai|artificial intelligence|chatgpt|gpt)\b`, `i (confirm|certify|declare|agree|consent|acknowledge)`, `criminal|convicted|offen[cs]e`, `sponsor`, `visa`, `relative|related to`, `notice period.*(serve|commit)`
- Produces in `ai_fill.py`: `run(client, scope, user_id: str, request: FillRequest, plain: FillResponse, candidates: list[dict], *, deadline: float) -> FillResponse`. The loop:
  1. **Given fields.** Fields with `current_value` are given: never sent back as fills.
  2. **Brain bundle.**
     - Candidates with `sensitive` false, ids `profile:<key>`, `cat:<key>`, `fact:<id>`. Each fact carries its `status`, and the prompt says suggested facts are unconfirmed and should be trusted less.
     - Pieces from `search_terms` over the labels of fields with no plain match, plus `context`. Each piece text goes through `redact`, with ids `piece:<id>`.
     - Rates for `currencies_in(labels + context)`
     - Standing answers with ids `standing:<id>`, and writing notes
  3. **Values call** (`name="fill_values"`, `max_tokens=6000`, `reasoning_effort="low"`). Input: every non-given field, plain-match hints and the bundle. Schema:

     ```
     {"company": str|null, "role": str|null,
      "fields": [{"id": str, "kind": "fact"|"converted"|"written"|"declaration"|"unknown",
                  "value": str|null, "used": [str], "confidence": number,
                  "standing_answer_id": str|null}]}
     ```
  4. **Declarations.** A field is a declaration if the model says so **or** `DECLARATION_PATTERN` matches.
     - Its value comes only from the referenced standing answer's `answer`, mapped with `exact_option` for options and radios.
     - If none fits, it goes in `needs_you` with reason "Answer this yourself, or save a standing answer for it."
  5. **Writing call** (`name="fill_writing"`, `max_tokens=8000`, `reasoning_effort="low"`). Only for `kind == "written"` fields, with:
     - stories and facts, the context, company and role from step 3
     - `similar_past_answers` for each question
     - writing notes and the writing rules
     - per-field length targets

     Schema: `{"answers": [{"id": str, "text": str, "used": [str]}]}`
  6. **Rewrite pass.** Each answer with `ai_tells` or a length problem gets one rewrite call (`name="fill_rewrite"`), batched in one request. If it still fails, keep it with `needs_review=True`.
  7. **Validate** every value with `check_value`.
     - On failure, keep plain matching's value for that field if there was one, else drop it.
     - `unknown` kind or null value: keep plain's value, else add to `needs_you` with reason "Not in your brain."
  8. **Deadline.** Before each call, check the remaining time against `deadline` (`time.monotonic()` based) and pass it as `timeout`.
     - On `AIUnavailable` in the values call, return `plain` with `ai_status="unavailable"` and `ai_message`.
     - In the writing or rewrite calls, return what's done with `ai_status="partial"`.
  9. **Result.** `ai_status="ok"` when all calls succeed. Fills keep plain-match entries with `kind="matched"` unless the AI replaced them.
- The prompts live in `ai_fill.py` as module constants: `VALUES_SYSTEM`, `WRITING_SYSTEM`, `REWRITE_SYSTEM`.
  - `WRITING_SYSTEM` contains the writing rules from Global Constraints word for word.
  - `VALUES_SYSTEM` says to:
    - never invent facts; use `unknown`
    - convert using only the given facts and rates, and say which ids were used
    - pick option text exactly
    - mark anything that is the applicant's own statement or consent as `declaration`
    - read the form's expected unit from label, placeholder, help text and pattern, e.g. LPA, monthly, ₹ or USD

- [ ] **Step 1: Write failing tests** for `fill_checks`.

```python
def test_option_values_normalised_to_exact_option():
    assert exact_option(" yes", ["Yes", "No"]) == "Yes"; assert exact_option("Maybe", ["Yes", "No"]) is None
def test_max_length_trims_at_sentence_end(): ...   # "One. Two three." with max 8 -> "One."
def test_number_out_of_range_rejected(): ...
def test_fact_without_source_rejected(): ...       # kind "fact", used ["context"] -> problem
def test_ai_tells_found():
    assert set(ai_tells("I'm thrilled to apply — I am passionate about it")) == {"I'm thrilled", "passionate about", "em dash"}
def test_declaration_pattern_matches_ai_question():
    assert DECLARATION_PATTERN.search("Did you use AI tools such as ChatGPT to complete this application?")
```

- [ ] **Step 2: Write failing tests** for `ai_fill`, through `POST /api/v1/fill` with `FakeSarvam`.

```python
def test_salary_converted_to_lpa(): ...            # fact CTC 1800000 INR/year; field "Expected CTC (LPA)"; fake returns "18" kind converted used ["fact:<id>"] -> fill value "18", kind "converted"
def test_plain_value_replaced_by_ai_conversion(): ... # plain would give "1800000"; AI "18" wins
def test_written_answer_returned_and_uses_context(): ... # values call says written; writing call text; assert writing call messages include pasted context
def test_ai_tells_trigger_one_rewrite(): ...        # writing text has "passionate about"; rewrite clean -> clean text; 3 calls total
def test_rewrite_still_bad_marks_needs_review(): ...
def test_declaration_without_standing_answer_needs_you(): ... # even if model returns value "No" kind "fact" for the AI question
def test_declaration_uses_standing_answer_option(): ...       # standing "Do you use AI tools?" -> "Yes, for grammar checks"; radio options ["Yes","No"]; model references it -> exact option chosen
def test_fields_with_current_value_never_returned(): ...      # model returns a value for it anyway -> not in fills
def test_fill_falls_back_when_ai_breaks(): ...      # fake raises AIUnavailable -> fills == plain fills, aiStatus "unavailable", 200
def test_writing_failure_gives_partial(): ...
def test_no_key_gives_off_and_plain_only(): ...
def test_fill_prompt_never_contains_sensitive_values(): ... # fact PAN + piece text containing PAN -> "ABCDE1234F" absent from every fake call's messages
def test_rates_given_to_model_for_usd_field(): ...  # set_rate_fetcher -> {"USD": 0.012}; values call messages contain "USD" and "0.012"
def test_past_answers_offered_to_writing_call(): ...
def test_deadline_respected(): ...                  # AUTO_FORM_AI_TIMEOUT_SECONDS=1, fake sleeps past it -> unavailable within 3 s
```

- [ ] **Step 3: Run** `uv run pytest tests/test_fill_checks.py tests/test_ai_fill.py -v`. Expected: FAIL.
- [ ] **Step 4: Implement** `fill_checks.py`, then `ai_fill.py`.
- [ ] **Step 5: Run** `uv run pytest -q`. Expected: PASS.
- [ ] **Step 6: Commit**: "Fill every field with Sarvam: conversions, declarations, human-sounding answers and safe fallback".

### Task 9: Saving final answers, and the API contract

**Files:**
- Modify: `app/auto_form/main.py`: `POST /api/v1/fill/answers`
- Modify: `app/auto_form/models.py`: `AnswersRequest` and `AnswerItem`
- Regenerate: `contracts/openapi.json`, `extension/lib/api-types.ts`
- Modify: `extension/lib/contracts.ts`: export `NeedsYou` and `AnswersRequest` types
- Test: `app/tests/test_answers.py`; the existing contract sync check (or run the export and `git diff --exit-code contracts/openapi.json` after regenerating)

**Interfaces:**
- Produces:
  - `POST /api/v1/fill/answers`, body `{url: str, company: str|null, role: str|null, answers: [{question: str, answer: str, edited: bool}]}`. Saves to `past_answers` for the current user and returns `{saved: int}`. Empty answers are ignored. At most 30 items.

- [ ] **Step 1: Write failing tests.**

```python
def test_answers_saved_for_current_user(): ...
def test_edited_flag_stored(): ...
def test_empty_answers_ignored(): ...
def test_too_many_answers_rejected(): ...   # 31 -> 422
```

- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement.** Then regenerate the contract and the extension types.
- [ ] **Step 4: Run** `uv run pytest -q && npm --prefix extension run compile`. Expected: PASS and 0 errors.
- [ ] **Step 5: Commit**: "Save final answers from submitted forms; regenerate API contract".

### Task 10: Extension: richer scan, More context, wait, markers, submit capture

**Files:**
- Modify: `extension/entrypoints/content.ts`
- Modify: `extension/entrypoints/background.ts`
- Modify: `extension/entrypoints/popup/App.tsx`, `extension/entrypoints/popup/style.css`
- Modify: `extension/lib/contracts.ts`, `extension/lib/constants.ts` (`CONTEXT_STORAGE_KEY = 'fillContext'`, `FILL_TIMEOUT_MS = 120_000`)

**Interfaces:**
- Consumes: Task 6 and Task 9 types.
- Produces:
  - **New runtime messages:**
    - `{type: 'AUTO_FORM_SCAN_AND_FILL', categoryId, context}`
    - `{type: 'AUTO_FORM_LAST_RESULT'}`, which returns the last `ScanAndFillResult` for the active tab, kept in `browser.storage.session` keyed by tab id
    - `{type: 'AUTO_FORM_SAVE_ANSWERS', payload: AnswersRequest}`, sent from content script to background
  - `ApplyResult` results gain `status: 'skipped_has_value'`.
- **Content script, scan:**
  - Groups `input[type=radio]` by `name` into one `radio_group` field. Its question comes from `fieldset > legend`, then `aria-labelledby` on a `role=radiogroup` ancestor, then the nearest preceding heading or label text within the same form section. Options are each radio's label.
  - Adds `input[type=checkbox]` as `checkbox` with its label.
  - Reads `maxLength` (ignore -1), `minLength`, `pattern`, `min`, `max`, `step`, and help text from `aria-describedby`.
  - Reads `currentValue`: the trimmed value, the checked radio's label, or `"checked"` for a checked checkbox.
  - Sends `pageHeading` from the first visible `h1`.
- **Content script, apply:**
  - Re-checks each element just before filling. If its value differs from the scanned `currentValue`, it returns `skipped_has_value` and doesn't fill. This covers the user typing while waiting.
  - Radios: clicks the option whose label is the exact value.
  - Checkboxes: sets `checked` and dispatches `click`/`change` events, as frameworks expect.
  - Marks filled elements with a 2px outline using `outline` and `outline-offset`, never changing layout:
    - `kind` `fact`/`converted`: blue
    - `written`: violet
    - `needsReview`: amber
    - `needsYou`: red, dashed
  - The marker is cleared on the element's first `input` event.
- **Content script, submit capture:** it remembers each `written` fill (`id`, question label, filled text). On the first `submit` event of the form containing them (capture phase on `document`), it sends the current text of each one with `edited = current !== filled`, plus `company`, `role` and `url` from the last fill response.
- **Background:**
  - Runs the fill with `AbortSignal.timeout(FILL_TIMEOUT_MS)`.
  - Keeps the service worker alive while waiting by calling `browser.runtime.getPlatformInfo()` every 20 seconds until the request settles.
  - Stores the result in `storage.session` before replying, so a closed popup loses nothing.
  - Posts `AUTO_FORM_SAVE_ANSWERS` to `/api/v1/fill/answers`, ignoring failures.
- **Popup:**
  - **"More context"** textarea, labelled, 6 rows, above the fill button. Hint: "Paste the job description or anything this form should know." Persisted in `storage.local` on change, with a **Clear** button.
  - **While waiting:** the button text is "Filling… this can take up to a minute", with a progress line. On open, it asks `AUTO_FORM_LAST_RESULT` and shows that result if the tab matches.
  - **Results list markers:** Matched, AI, Written, Written – check, Needs you (with reason), Skipped (already had a value), each with text and colour. When `aiStatus` is `unavailable` or `partial`, a notice shows `aiMessage` above the list.

- [ ] **Step 1: Add the new demo form sections** (Task 11 Step 1) first. The browser check in Step 4 uses them.
- [ ] **Step 2: Implement** the content script, background and popup as specified.
- [ ] **Step 3: Run** `npm --prefix extension run compile && npm --prefix extension run build`. Expected: 0 errors.
- [ ] **Step 4: Browser check.** Write a scratch script based on the earlier `ext_e2e.py` pattern: Playwright plus the unpacked build, with a scratch `AUTO_FORM_DATA_DIR` and the server started with a fake client via `AUTO_FORM_FAKE_SARVAM=<path to JSON responses>`.
  - Add that hook in `sarvam.get_client()`, active only when the variable is set. It loads `FakeSarvam` with the listed responses.
  - Check that:
    1. the radio "Are you using AI?" stays empty and shows Needs you
    2. the LPA field gets "18"
    3. the "Why join us?" textarea gets the written text, within its `maxlength`
    4. a field typed into while the request is pending keeps the typed value ("typed while waiting")
    5. closing and reopening the popup shows the result
    6. submitting after editing the textarea posts `edited: true`
    7. there are no console errors
    8. the popup has no overflow at 380px width
- [ ] **Step 5: Commit**: "Extension: radios, checkboxes, limits, More context, long wait, AI markers and answer capture".

### Task 11: Web app: Brain page, AI settings, demo form

**Files:**
- Create:
  - `web/src/pages/brain.tsx`: tabs Documents, Facts, Standing answers, Past answers, Writing notes, driven by `?tab=`
  - `web/src/components/brain/documents-tab.tsx`: the current Data sources content moves here, plus a job status badge per document ("Reading", "Ready", "Needs AI key", "Failed: reason") with **Retry**/**Read again**, polling every 3 seconds while any job is queued or running
  - `web/src/components/brain/facts-tab.tsx`: grouped by document, with filter All/Suggested/Confirmed, and inline edit, confirm, reject, delete, add, sensitive toggle and Edit as JSON
  - `web/src/components/brain/standing-answers-tab.tsx`: list, add, edit, delete, Edit as JSON. Empty-state text explains declarations with the AI-use example. No pre-filled answers.
  - `web/src/components/brain/past-answers-tab.tsx`: by company, with edit, delete, Edit as JSON, and an "Edited by you" badge
  - `web/src/components/brain/writing-notes-tab.tsx`: a textarea with a 2,000-character counter and Save
  - `web/src/pages/settings.tsx`: AI section showing the key status ("Sarvam key is set" / "No key: AI filling is off. Set SARVAM_API_KEY on the server and restart."), the model, this month's requests and estimated cost, and the training opt-out notice with a link to Sarvam's dashboard
- Modify:
  - `web/src/App.tsx`: routes `brain`, `settings`; `data-sources` redirects to `brain?tab=documents`
  - `web/src/components/app-shell.tsx`: nav "Brain" replaces "Data sources"; add "Settings"
  - `web/src/lib/api.ts`: client functions for every Task 4, 5 and 9 endpoint
  - `web/src/pages/demo.tsx`
  - `web/src/pages/overview.tsx`: links to the Brain page instead of Data sources
- Delete: `web/src/pages/data-sources.tsx`, after its content has moved

**Interfaces:**
- Consumes: Task 4 job fields on data sources; Task 5 endpoints; the existing `JsonDialog`, `ConfirmDialog`, `Modal`, `ui/*`.

- [ ] **Step 1: Extend the demo form** (`demo.tsx`) with a "Job application" section:
  - radio "Are you using AI tools to fill this application?" (Yes/No) inside a `fieldset` with a `legend`
  - checkbox "I confirm the information above is accurate"
  - text "Expected CTC (LPA)" with `inputMode="decimal"`
  - text "Expected salary (USD per year)"
  - select "Notice period" (Immediate, 15 days, 30 days, 60 days, 90 days)
  - textarea "Why do you want to join us?" with `maxLength={600}` and help text via `aria-describedby`
- [ ] **Step 2: Implement** the pages and components above.
- [ ] **Step 3: Run** `npm --prefix web run build`. Expected: OK, 0 type errors.
- [ ] **Step 4: Browser check** against a build and preview on scratch ports, with scratch data and the fake client. Do not start a second Vite dev server; the user's `./dev.sh` may be running.
  - Upload a PDF; status moves Reading → Ready; facts appear.
  - Edit a fact; mark one sensitive; confirm one.
  - Facts JSON with a bad `kind` shows the line error.
  - Add and edit a standing answer.
  - Writing notes counter and save.
  - Settings shows "No key" text when unset, and never the key when set.
  - `/data-sources` redirects.
  - Keyboard-only pass through the tabs.
  - No overflow at 375px; no console errors other than expected 401s while logged out.
- [ ] **Step 5: Commit**: "Web: Brain page with documents, facts, standing and past answers, writing notes; AI settings; job demo form".

### Task 12: Docs, version 0.3.0 and a live check script

**Files:**
- Modify: `README.md`, `docs/README.md`, `docs/data-model.md`, `CHANGELOG.md` (0.3.0 entry)
- Modify: the version files listed in Global Constraints
- Create: `app/scripts/live_ai_check.py`
  - Exits with a message when `SARVAM_API_KEY` is unset.
  - Otherwise, against a scratch data dir, uploads `app/scripts/samples/resume.md` and `app/scripts/samples/offer_letter.md` (made-up people). It runs the job, then a fill for the demo job fields with a sample job description, and prints each field's value, kind, `ai_tells` and timing.
- Create: `app/scripts/samples/resume.md`, `app/scripts/samples/offer_letter.md`, `app/scripts/samples/job_description.md`

- [ ] **Step 1: Document** setup (`SARVAM_API_KEY`, `AUTO_FORM_AI_TIMEOUT_SECONDS`, `AUTO_FORM_SARVAM_MODEL`), the training opt-out, what is and isn't sent to Sarvam, declarations and standing answers, and the new tables.
- [ ] **Step 2: Bump** the version to 0.3.0 and update the health test.
- [ ] **Step 3: Run everything:**
  - `cd app && uv run pytest -q`
  - contract export and `git diff --exit-code contracts/openapi.json`
  - `npm --prefix web run build`
  - `npm --prefix extension run compile && npm --prefix extension run build`

  Expected: all pass, and the contract is unchanged.
- [ ] **Step 4: If the user has set a key,** run `uv run python app/scripts/live_ai_check.py` and read the written answers against the writing rules. Otherwise tell the user it's ready to run.
- [ ] **Step 5: Commit**: "Docs, 0.3.0 and a live Sarvam check script".
