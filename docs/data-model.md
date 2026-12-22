# Data model

Auto Form stores workspace state in SQLite and uploaded files on the local filesystem. The default data directory is `app/data/`; set `AUTO_FORM_DATA_DIR` to relocate it.

```
app/data/
├── auto_form.db      SQLite database
└── uploads/          uploaded files stored under generated names
```

SQLite tables: `users`, `sessions`, `workspaces`, `workspace_members`, `profile_fields`, `categories`, `category_fields`, `data_sources`, `activity_events`.

## Accounts and workspaces

- `users` holds a case-insensitively unique `username` and a salted scrypt `password_hash`.
- `sessions` holds a SHA-256 hash of each login token and its expiry (30 days). The web app sends the token as an HttpOnly, SameSite=Strict cookie; the extension sends it as a bearer header.
- `workspaces` holds an `id` and `name`. Signing up creates one.
- `workspace_members` links users to workspaces with a `role`. The `owner` can rename the workspace and add or remove people; a `member` can view and edit all its data, and can leave.

`profile_fields`, `categories`, `data_sources`, and `activity_events` each have a `workspace_id`. Category fields belong to a workspace through their category. Requests name the workspace with the `X-Workspace-Id` header (GET links may use `?workspace_id=` instead), and the server checks membership every time.

## Profile fields (common)

`profile_fields` holds the common fields used for every form. Built-in keys are fixed; users edit their values from the Profile page.

| Column | Meaning |
| --- | --- |
| `key` | Stable identifier used by matching and fill responses. |
| `label` | Human-readable label shown in the Profile UI. |
| `category` | Profile grouping shown in the UI: `Identity`, `Contact`, `Work`, `Address`. |
| `value` | String value filled into matching form fields. |
| `type` | Field type (see below). |
| `source_id` | Legacy optional link column; category fields hold document links. |
| `is_custom` | Legacy column kept for migration compatibility; common fields are `0`, and legacy custom rows are moved to a category on startup. |
| `sort_order` | Display order. |
| `updated_at` | Last update timestamp (UTC ISO-8601). |

### Field types

Types are explicit metadata on every profile and category field. They are returned in API responses and forwarded in fill suggestions so API clients and the extension do not have to treat every value as an untyped string.

| Type | Meaning | Suggested HTML input | Example value |
| --- | --- | --- | --- |
| `text` | Single-line text | `type="text"` | `Ada Lovelace` |
| `email` | Email address | `type="email"` | `ada@example.com` |
| `phone` | Phone number | `type="tel"` | `+44 20 7946 0958` |
| `url` | HTTP(S) URL | `type="url"` | `https://example.com/ada` |
| `long_text` | Multi-line text | `<textarea>` | Cover letter text |
| `number` | Numeric value stored as a string | `type="number"` | `42` |
| `date` | Calendar date, expected as `YYYY-MM-DD` | `type="date"` | `1990-05-12` |

Values are stored as strings for flexible display and form filling; the type describes how the value is meant to be used. Types are currently metadata for clients (the extension can read `fieldType` from each fill suggestion); server-side format validation is not enforced yet. The extension scans `text`, `email`, `tel`, `url`, `number`, and `date` inputs plus textareas and selects.

### Built-in common fields

Created empty with each workspace. Their value can be edited from the Profile page; labels, categories, and types are fixed.

| Key | Label | Category | Type |
| --- | --- | --- | --- |
| `full_name` | Full name | Identity | `text` |
| `first_name` | First name | Identity | `text` |
| `last_name` | Last name | Identity | `text` |
| `email` | Email | Contact | `email` |
| `phone` | Phone | Contact | `phone` |
| `website` | Website | Contact | `url` |
| `company` | Company | Work | `text` |
| `role` | Role | Work | `text` |
| `message` | Default message | Work | `long_text` |
| `address` | Street address | Address | `text` |
| `city` | City | Address | `text` |
| `postal_code` | Postal code | Address | `text` |
| `country` | Country | Address | `text` |

## Categories and category fields

Categories hold purpose-specific fields separate from the common profile. Examples: Job application, Visa application, Tax filing. Users can create any number of categories.

### `categories`

| Column | Meaning |
| --- | --- |
| `id` | Category identifier (UUID hex). |
| `name` | Display name, unique case-insensitively. |
| `description` | Optional description (max 240 characters). |
| `sort_order` | Display order. |
| `created_at`, `updated_at` | Timestamps. |

### `category_fields`

| Column | Meaning |
| --- | --- |
| `category_id` | Owning category id. |
| `key` | Field key within the category. Generated from the label as a slug (`Visa type` → `visa_type`), with a numeric suffix on collisions within the same category. |
| `label` | Human-readable label. Category fields match scanned form labels using this value. |
| `value` | String value filled into matching form fields. |
| `type` | Field type (`text`, `email`, `phone`, `url`, `long_text`, `number`, `date`). |
| `source_id` | Optional reference to `data_sources.id`. Cleared automatically when the source is deleted. |
| `sort_order` | Display order within the category. |
| `updated_at` | Last update timestamp. |

The primary key is the composite `(category_id, key)`.

### Category API operations

- `GET /api/v1/categories` lists category summaries with `field_count`.
- `POST /api/v1/categories` creates a category with `name` and optional `description`.
- `GET /api/v1/categories/{id}` returns the category with its ordered `fields`.
- `PATCH /api/v1/categories/{id}` updates `name` and/or `description`.
- `DELETE /api/v1/categories/{id}` deletes the category and all its fields (activity metadata records `field_count`).
- `POST /api/v1/categories/{id}/fields` creates a field with `label`, `value`, `type`, and optional `source_id`.
- `PATCH /api/v1/categories/{id}/fields/{key}` updates `label`, `value`, `type`, and/or `source_id` (send `"source_id": null` to clear the link).
- `DELETE /api/v1/categories/{id}/fields/{key}` removes a field and returns the updated category.

### Templates

`app/auto_form/category_templates.py` defines the templates. `POST /api/v1/categories` with a `template_id` copies the template's fields, with empty values, into a new category; later template changes do not affect it.

### Editing as JSON

`GET .../json` returns the text to edit and `PUT .../json` accepts `{ "text": "...", "dry_run": true }` for the profile and for each category. `POST /api/v1/categories/json` creates a category. The rules live in `app/auto_form/json_edit.py`:

- The response has `valid`, `errors` (each with a `path` or `line`), and `changes`. Nothing is saved when `dry_run` is true or anything is invalid.
- Names starting with `_`, such as `_instructions`, are ignored. A surrounding Markdown code fence is accepted.
- Unknown and duplicate names are errors. Emails, URLs, phones, numbers, and dates are checked when not empty.
- Category JSON replaces the field list: fields are paired by `key`, then by label, and existing fields left out are deleted. Paired fields keep their linked data source.
- Profile JSON only changes the fields it includes.

## Data sources and links

`data_sources` records uploaded files. Files are stored under `app/data/uploads/<uuid><extension>`; only metadata and an extracted preview live in SQLite.

| Column | Meaning |
| --- | --- |
| `id` | Source identifier |
| `name` | Display name (optional upload field or derived from filename) |
| `original_filename` | Original filename for download and display |
| `stored_filename` | Generated filename inside `uploads/` |
| `extension` | Lowercase extension such as `.pdf` |
| `kind` | Classified as `resume`, `document`, `dataset`, or `note` |
| `content_type` | MIME type |
| `size_bytes` | File size |
| `status` | `ready` for successfully stored sources |
| `preview_text` | First 4,000 characters of extracted text |
| `char_count` | Full extracted character count |
| `created_at`, `updated_at` | Timestamps |

Accepted extensions: `.txt`, `.md`, `.csv`, `.json`, `.pdf`, `.docx`, `.jpg`, `.jpeg`, `.png`. Maximum size is 10 MB. Images have no local text; they are read through Sarvam Document AI. Kinds are inferred: filenames containing `resume`, `cv`, or `curriculum vitae` become `resume`; PDF/DOCX are `document`; CSV/JSON are `dataset`; TXT/MD are `note`.

### Linking a category field to a document

`category_fields.source_id` is a nullable reference to `data_sources.id`.

- `GET /api/v1/categories/{id}` returns each field with `source_id`, `source_name`, and `source_kind` (joined from the linked source).
- `GET /api/v1/data-sources/{id}` includes `linked_fields` with the labels of category fields pointing at that source.
- `DELETE /api/v1/data-sources/{id}` clears `source_id` on linked category fields before removing the source and records how many fields were unlinked in activity metadata.
- The link is a reference: it does not copy or inject the document's text into the field value. The field's own `value` is what gets filled.

## The brain

Everything a workspace has saved is its brain: profile fields, categories, documents, and the tables below. Facts, pieces, jobs and standing answers belong to the workspace. Past answers and writing notes belong to one person within a workspace.

### Reading documents: `document_jobs` and `brain_pieces`

Each upload gets a reading job (`document_jobs`, one row per source: `step` read → facts → done; `status` queued, running, ready, failed or waiting_for_key; `error`; `attempts`). A background worker in the backend runs queued jobs:

1. **Read.** Text comes from the file locally. Images, and PDFs with under 200 extracted characters per page on average, go through Sarvam Document AI in parts of at most 20 pages.
2. **Pieces.** The text is split on paragraph boundaries into pieces of about 1,500 characters (at most 1,800), keeping page numbers, and stored in `brain_pieces` (`source_id`, `page`, `ordinal`, `text`). `brain_pieces_fts` is an FTS5 index over them, kept in step by triggers. A fill searches it by the words of unmatched questions and the pasted context, adding at most 6 pieces or 8,000 characters.
3. **Facts.** Sarvam is asked to list facts from the text. Without a key the job stops at `waiting_for_key` after the pieces are made.

`POST /api/v1/data-sources/{id}/read-again` queues the job again. New facts replace the old *suggested* facts from that document; facts you edited, confirmed or rejected are kept. Deleting a document removes its pieces and job; its facts are removed too, except ones you confirmed or edited, which stay with `source_deleted = 1`.

### `brain_facts`

| Column | Meaning |
| --- | --- |
| `label`, `value` | The fact, such as `Notice period` / `30 days` |
| `unit`, `period` | Optional unit (`INR`, `USD`, `LPA`, …) and `year` / `month` / `none` |
| `kind` | `fact`, or `story` for a project or moment the AI can use in written answers |
| `source_id`, `page` | Where it was found; empty for facts you added |
| `confidence` | How sure the reader was (0–1) |
| `status` | `suggested` (shown as *To check*), `confirmed` or `rejected` |
| `sensitive` | `1` for values never sent to the AI (detected automatically for PAN, Aadhaar, passport, bank account, IFSC, card numbers and date of birth, or set by you) |
| `edited` | `1` once you changed the label or value |
| `source_deleted` | `1` when the document was deleted but the confirmed or edited fact kept |

### `standing_answers`, `past_answers`, `user_writing_notes`

- `standing_answers` (`question`, `answer`): your own answers to declaration questions. Declarations are only ever filled from these.
- `past_answers` (`user_id`, `company`, `role`, `question`, `answer`, `edited_by_user`, `url`): the final text of written answers on forms you submitted, saved by the extension through `POST /api/v1/fill/answers`. `edited_by_user` is `1` when you changed the AI's text before submitting.
- `user_writing_notes` (`user_id`, `notes`, up to 2,000 characters): how your written answers should sound.

Facts, standing answers and past answers can each be edited as JSON. Removing an item from the JSON deletes it.

### `ai_usage`

Requests and prompt/completion tokens per day and call name (`facts`, `fill_values`, `fill_writing`, `fill_rewrite`). `GET /api/v1/ai/status` adds up the current month and estimates the cost at ₹10 per million input tokens and ₹25 per million output tokens.

## Fill matching

`POST /api/v1/fill` receives field descriptors scanned by the extension, plus an optional `categoryId` (JSON alias `categoryId`, also accepted as `category_id`).

Matching order for each scanned field:

1. Normalize the scanned field's label, name, id, placeholder, aria-label, autocomplete, type, and select options into a lowercase, punctuation-free search string.
2. **Category fields first (when a category is selected):** match the longest normalized category field label as a whole phrase in that search string. Only fields with a non-empty value are considered. Category fields therefore override common profile fields when labels collide (for example a category field labeled `Company` overrides the common `company` value).
3. **Facts:** fact labels match like category field labels. Rejected facts and stories are skipped.
4. **Built-in rules for common fields:** apply the keyword table in `app/auto_form/matching.py` (email, phone, company, first/last name, postal code, address, city, country, website, role, message, full name). Empty values are skipped.
5. Unmatched fields return no suggestion and remain untouched in the page.

A field the extension saw with a value already in it (`currentValue`) is never filled.

### AI filling

When the server has `SARVAM_API_KEY`, `POST /api/v1/fill` continues after plain matching, all within one request and `AUTO_FORM_AI_TIMEOUT_SECONDS` (default 90):

1. **Values call** (`fill_values`). The model gets the fields (with limits, options, help text and plain matching's value as a hint), the page, the pasted `context`, non-sensitive known values with their status, document pieces (with sensitive patterns masked), currency rates when a currency is mentioned, and standing answers. For each field it returns `kind` `fact`, `converted`, `written`, `declaration` or `unknown`, a value and the ids it used.
2. **Checks.** Values must name a known source; options must match an option exactly (case and spacing are forgiven); numbers must be within `min`/`max`; emails and URLs must look right; text is trimmed to `maxlength` at a sentence end. A value that fails falls back to plain matching's value.
3. **Declarations** (AI use, confirmations, criminal record, visa or sponsorship, relatives, consent) are filled only from a standing answer, whatever the model says. Otherwise they go to `needsYou`.
4. **Writing call** (`fill_writing`) for `written` fields, with your writing notes and up to three similar past answers each (same company first).
5. **Rewrite pass** (`fill_rewrite`), once, for answers with banned phrases, em dashes or too much length. Answers still failing are returned with `needsReview: true`.

`aiStatus` is `off` (no key), `ok`, `partial` (the writing step failed; values from step 1 are kept) or `unavailable` (the AI failed; plain matching's values are returned with `aiMessage`). Activity metadata for `fill.completed` includes `ai_status` and `needs_you`.

When `categoryId` is omitted or `null`, only common profile fields are used. An unknown `categoryId` returns HTTP 404 and the fill is not performed.

Each returned suggestion contains:

| Field | Meaning |
| --- | --- |
| `id` | Scanned field id from the request |
| `value` | Field value to write |
| `matchedKey` | Matched field key (category field key or common profile key) |
| `label` | Matched field label |
| `fieldType` | Field type (`text`, `email`, `phone`, `url`, `long_text`, `number`, `date`) |
| `sourceId` | Linked data source id, present only when the matched field is linked |
| `kind` | `matched`, `fact`, `converted`, `written` or `declaration` |
| `confidence` | The AI's confidence (0–1), for AI values |
| `needsReview` | `true` when a written answer still broke a writing rule after the rewrite pass |

The response also has `aiStatus`, `aiMessage`, `needsYou` (`id` and `reason` per field left for you), `company` and `role`.

Example request with a category:

```json
{
  "url": "https://example.com/apply",
  "title": "Apply",
  "categoryId": "b2dd659775ef4057be430679b2bca92b",
  "fields": [
    {
      "id": "af-0",
      "tag": "input",
      "type": "text",
      "label": "Company"
    },
    {
      "id": "af-1",
      "tag": "input",
      "type": "text",
      "label": "GitHub handle"
    }
  ]
}
```

Example response for a linked category field:

```json
{
  "fills": [
    {
      "id": "af-0",
      "value": "Category Co",
      "matchedKey": "company",
      "label": "Company",
      "fieldType": "text"
    },
    {
      "id": "af-1",
      "value": "ada",
      "matchedKey": "github_handle",
      "label": "GitHub handle",
      "fieldType": "text",
      "sourceId": "f18a04fba92949509f179fac6e224917"
    }
  ]
}
```

`sourceId` is omitted when the matched field has no linked document.

## Activity events

`activity_events` stores the workspace timeline. Metadata is a JSON object.

| Column | Meaning |
| --- | --- |
| `id` | Event identifier |
| `username` | Who did it (empty for events from before accounts existed) |
| `event_type` | Machine-readable type |
| `title` | Display title |
| `description` | Human-readable detail |
| `metadata` | JSON object with event-specific fields |
| `created_at` | Timestamp (UTC ISO-8601) |

Event types:

| Event type | Category filter | Logged when |
| --- | --- | --- |
| `workspace.initialized` | Workspace | An account and its workspace are created |
| `workspace.renamed` | Workspace | The owner renames the workspace |
| `workspace.member.added` | Workspace | The owner adds someone |
| `workspace.member.removed` | Workspace | Someone leaves or is removed |
| `source.uploaded` | Data sources | A file is uploaded and stored |
| `source.deleted` | Data sources | A source is deleted (metadata includes `unlinked_fields`) |
| `profile.updated` | Profile | Common profile values are saved through `PUT /api/v1/profile` |
| `category.created` | Categories | A category is created |
| `category.updated` | Categories | A category is renamed or its description changes |
| `category.deleted` | Categories | A category is deleted (metadata includes `field_count`) |
| `category.field.created` | Categories | A category field is created |
| `category.field.updated` | Categories | A category field is updated |
| `category.field.deleted` | Categories | A category field is deleted |
| `fill.completed` | Form fills | A request is processed by `POST /api/v1/fill` (metadata includes `matched`, `total`, `category_id`, `category_name`, `ai_status`, `needs_you`) |

`GET /api/v1/overview` stats include `data_sources`, `categories`, `profile_filled`, `profile_total`, `fill_requests`, and `activity_events`.

## Schema migrations

`init_db()` runs on backend startup and is idempotent.

- New databases are created with all tables and no data. Signing up creates the workspace, its empty profile fields, and an initial activity event.
- Databases from before accounts existed are copied to `auto_form.before-accounts.db`, then gain the workspace columns. Their data stays unclaimed until the first account signs up and takes it over.
- Workspaces created before typed fields existed get missing `type`, `source_id`, and `is_custom` columns added to `profile_fields`, with built-in types backfilled.
- Workspaces that still have legacy custom rows in `profile_fields` (`is_custom = 1`) are migrated on startup: a `General` category is created if needed and those fields are moved into `category_fields` with their values, types, ordering, and source links preserved before the legacy rows are removed.
- `categories` and `category_fields` are created automatically on existing databases.
- The brain tables (`brain_facts`, `brain_pieces`, `brain_pieces_fts`, `document_jobs`, `standing_answers`, `past_answers`, `user_writing_notes`, `ai_usage`) are created on existing databases at startup. Documents uploaded before 0.3.0 get a reading job queued.
