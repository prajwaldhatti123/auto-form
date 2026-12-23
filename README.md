# Auto Form

Auto Form is an open-source Chrome extension and companion workspace app for filling web forms from a profile you control.

The extension scans a page, sends field metadata to the FastAPI backend, and applies the values returned by the API. Everything the app knows about you is your **brain**: profile, categories, uploaded documents, facts found in them, your own answers to declaration questions, and answers you sent before. Simple fields are matched directly; with a Sarvam AI key set, the rest of the form is filled too, including converted salaries, dropdowns and written answers like "Why do you want to join us?", fitted to a job description you paste.

## What the workspace does

- **App shell** — fixed left sidebar (brand, grouped navigation, API status, API docs, workspace card) with a fixed top bar showing the breadcrumb and dark/light toggle. Below it, a fixed page header shows the page title, description, page-specific actions (upload document, new category, add field, save changes, refresh, etc.), and page-level filters (brain tabs, activity filter tabs). Only the content below the page header scrolls.
- **Overview** — workspace stats (documents, categories, profile readiness, form fills, activity), recent documents, and recent activity.
- **Accounts and workspaces** — sign up with a username and password. You get your own workspace, can add people to it by username, and choose which workspace to enter if you are in several.
- **Brain** — one page with five tabs:
  - **Documents**: upload resumes, payslips, offer letters, notes and datasets (TXT, MD, CSV, JSON, PDF, DOCX, JPG, PNG, up to 10 MB). Each one is read in the background (scans and photos through Sarvam Document AI) and shows its status: Reading, Ready, Needs AI key or Failed, with Read again.
  - **Facts**: short facts and stories found in your documents, grouped by document. Check them (they start as *To check*), confirm, edit, reject, mark sensitive, add your own, or edit as JSON.
  - **Standing answers**: your answers to declaration questions such as "Are you using AI tools to fill this application?". The AI never answers these for you.
  - **Past answers**: what you sent on forms you submitted, saved by the extension, including your edits. Only you see yours.
  - **Writing notes**: how your written answers should sound.
- **Settings** — whether AI is on, the model, this month's requests and estimated cost, and the Sarvam training opt-out notice.
- **Profile** — edit the common fields (identity, contact, work, address) used for every form.
- **Category templates** — start from ready-made fields for job roles, VC applications, tax filing, visas, and more.
- **Edit as JSON** — copy a profile or category as JSON with instructions included, change it anywhere (for example with an AI assistant), and paste it back. It is checked, and the changes are listed, before saving.
- **Categories** — create purpose-specific sets like Job application, Visa application, Tax filing, or anything you need. Each category holds its own fields with a label, value, type, and optional linked document. Category fields match before common profile fields when that category is selected.
- **Typed matching** — every field has an explicit type (`text`, `email`, `phone`, `url`, `long_text`, `number`, `date`); fill suggestions return `label`, `fieldType`, and `sourceId` when linked.
- **Activity** — timeline of data-source uploads and deletions, profile edits, category and category-field changes, and form-fill requests (including the category used), with category filters.
- **Test form** — a form wired to the extension flow, with a job application section (AI-use radio, confirm checkbox, expected CTC in LPA, salary in USD, notice period, "Why do you want to join us?"), so you can verify fills end to end and see them logged in Activity.

The UI is dark-first with a persisted light-mode toggle. Styling uses Tailwind CSS v4 with shadcn-style primitives (CVA variants, Radix Slot, `tailwind-merge`), and fonts are bundled locally.

## Architecture

```
extension popup (choose category) --> background service worker
                                        --POST /api/v1/fill {fields, categoryId}--> FastAPI app
      |                                                                                  |
      +<------------------------------ fills --------------------------------------------+
      |                                                                                  |
      v                                                                                  |
content script (scan fields, apply fills)                          SQLite (app/data/auto_form.db)
                                                                   uploaded files (app/data/uploads/)

React workspace (Vite + Tailwind) --> FastAPI API (dev proxy: /api -> :8000)
```

1. The content script scans visible `input` (`text`, `email`, `tel`, `url`, `number`, `date`), `textarea`, `select`, radio groups and checkboxes (up to 100). It collects labels, names, placeholders, autocomplete hints, options, length and number limits, patterns, help text and any value already there.
2. In the popup you choose a category (or **Profile only**) and can paste a job description into **More context**. The background service worker scans the active tab and sends one `POST /api/v1/fill` with the fields, `categoryId` and the context, then waits (up to two minutes).
3. The backend matches fields against the profile, category fields and facts (rejected facts are left out). With a Sarvam key it then runs its own loop: a values call (facts, conversions, options, declarations), a writing call for open questions, and one rewrite pass for answers that sound machine-written. Every value is checked before it is returned; if the AI fails, plain matching's values are returned.
4. The content script fills each value (skipping any field you typed in while waiting) and outlines what the AI did: blue for AI values, purple for written answers, amber for "check this", dashed red for fields that need you. When you submit the form, the final text of written answers is saved as past answers.

The popup's app URL and selected category are stored in `chrome.storage.local` (default URL: `http://127.0.0.1:8000`).

## Repository layout

```
auto-form/
├── dev.sh                    Start API + React web + extension dev servers together
├── app/                      FastAPI backend
│   ├── auto_form/
│   │   ├── main.py           API routes + built SPA serving
│   │   ├── db.py             SQLite schema, migrations, categories, profile, activity
│   │   ├── profile_fields.py built-in profile schema, field types, default values
│   │   ├── documents.py      file classification and text extraction
│   │   ├── matching.py       category-field label, fact and built-in keyword matching
│   │   ├── brain_db.py       facts, document pieces, jobs, standing/past answers, notes, usage
│   │   ├── brain_jobs.py     background reading of documents into pieces and facts
│   │   ├── brain_api.py      /api/v1/brain/* and /api/v1/ai/status routes
│   │   ├── ai_fill.py        the AI fill loop (values, writing, rewrite)
│   │   ├── fill_checks.py    checks every AI value must pass; declaration and AI-tell rules
│   │   ├── sarvam.py         Sarvam chat and Document AI client
│   │   ├── sensitive.py      sensitive value detection and masking
│   │   ├── rates.py          currency rates for conversions
│   │   └── models.py         Pydantic request/response models
│   ├── scripts/              export_openapi.py, live_ai_check.py (+ samples/), reset_password.py
│   ├── tests/
│   ├── setup.sh              install deps, regenerate contracts/openapi.json
│   └── run.sh                start the backend
├── web/                      React workspace (Vite + Tailwind + shadcn-style UI)
│   └── src/
│       ├── components/       app shell, page header, dialogs, brain tabs, ui primitives
│       ├── hooks/            API health hook
│       ├── lib/              API client, theme provider, formatters
│       └── pages/            overview, brain, categories, profile, activity, settings, test form
├── extension/                WXT + React Manifest V3 extension
│   ├── entrypoints/          background.ts, content.ts, popup/
│   ├── lib/                  contracts, constants, generated api-types.ts
│   └── wxt.config.ts
├── contracts/openapi.json    API contract shared between backend and extension
├── docs/                     Documentation index, data model, versioning rules
├── reports/                  research report
├── research_notes/           research notes
├── CHANGELOG.md              Version history
├── LICENSE
└── README.md
```

## Requirements

- Python 3.10+ and [uv](https://docs.astral.sh/uv/)
- Node.js 20+ with npm
- Chromium or Chrome

## Quick start

One script starts all three dev servers:

```bash
./dev.sh
```

It starts:

- FastAPI backend at http://127.0.0.1:8000 (auto-reload)
- React workspace at http://localhost:5173 (Vite dev server; `/api`, `/docs`, and `/openapi.json` are proxied to the backend)
- WXT dev server at http://localhost:3010 (rebuilds `extension/.output/chrome-mv3-dev`; browser launch is disabled with `WXT_NO_BROWSER=1`)

Open http://localhost:5173:

- `/` — Overview
- `/brain` — documents, facts, standing answers, past answers and writing notes (`/data-sources` redirects here)
- `/settings` — AI status, usage and the training opt-out notice
- `/categories` — create categories and manage purpose-specific fields
- `/profile` — edit common profile fields
- `/activity` — tracked workspace events
- `/demo` — test form for the extension flow
- `/docs` — interactive API docs

Logs are written to `.dev-logs/` (`backend.log`, `web.log`, `extension.log`). Press `Ctrl+C` to stop all three processes.

Optional environment variables: `API_PORT`, `WEB_PORT`, `EXT_PORT`, `HOST`, `RELOAD` (`RELOAD=0` turns off backend auto-reload), `AUTO_FORM_DATA_DIR` (where SQLite and uploads live; default `app/data`). The first run installs missing dependencies automatically.

### AI form filling (Sarvam)

AI filling is on whenever the server has a Sarvam key. One key serves every account and workspace on the app.

```bash
cp .env.example .env    # .env is git-ignored
# put your key (from https://dashboard.sarvam.ai) after SARVAM_API_KEY= in .env
./dev.sh                # loads .env; restart it after changing the key
```

An exported `SARVAM_API_KEY` works too; a value in `.env` takes its place when `./dev.sh` starts.

| Variable | Default | Meaning |
| --- | --- | --- |
| `SARVAM_API_KEY` | not set | Turns AI on. Never sent to the browser or extension. |
| `AUTO_FORM_AI_TIMEOUT_SECONDS` | `90` | How long one fill may wait for the AI before plain matching's values are returned. |
| `AUTO_FORM_SARVAM_MODEL` | `sarvam-105b` | Chat model. |
| `AUTO_FORM_DOC_LANGUAGE` | `en-IN` | Language passed to Document AI for scans and photos. |

**Turn off training.** By default Sarvam may use what is sent to it to train its models and keeps it for 30 days. Whoever owns the key should turn training off in the Sarvam dashboard.

**What is sent to Sarvam:** the form's field labels and options, the page title and URL, the pasted context, your non-sensitive profile, category and fact values, up to six short excerpts from your documents (at most 8,000 characters), your standing answers, writing notes and a few similar past answers. Text documents are sent when they are read for facts, with ID numbers masked first, so add PAN, Aadhaar or account numbers yourself as facts. Scans and photos read through Document AI are sent as images and cannot be masked, so don't upload scans of ID cards.

**What is never sent at fill time:** facts, profile and category values marked or detected as sensitive (government IDs such as PAN, Aadhaar and passport numbers, bank account and IFSC, card numbers, date of birth). They are detected automatically when found, you can mark any fact sensitive, and the same patterns are masked in document excerpts and pasted context. Sensitive values are still filled by plain matching where a form asks for exactly that field.

**Declarations** (AI use, "I confirm…", criminal record, visa or sponsorship, relatives at the company, consent) are only ever filled from your **standing answers**. Without one, the field is left empty and listed under *needs you* in the popup.

To try the whole flow end to end without a key, start the backend with `AUTO_FORM_FAKE_SARVAM=1`: a simple rule-based stand-in answers instead of Sarvam. It is for local checks only.

To check the real AI with sample documents (it spends a little credit):

```bash
set -a && . ./.env && set +a && cd app && uv run python scripts/live_ai_check.py
```

### Local data

On first start the backend creates:

- `app/data/auto_form.db` — SQLite database containing the common profile fields, categories, category fields, data-source records, the brain (facts, document pieces, reading jobs, standing and past answers, writing notes), AI usage counts, and activity events.
- `app/data/uploads/` — uploaded files, stored under generated filenames.

The database starts empty: open the app and create an account. Data from version 0.1.0 goes to the first account created, and a copy of the old database is kept as `auto_form.before-accounts.db`. Deleting `app/data/` while the backend is stopped deletes every account and all data.

To reset a forgotten password (this logs the account out everywhere):

```bash
cd app && uv run python scripts/reset_password.py <username>
```

### Load the extension

```bash
cd extension
npm run compile
npm run build
```

In Chromium:

1. Go to `chrome://extensions` and enable **Developer mode**.
2. Choose **Load unpacked** and select `extension/.output/chrome-mv3` (use `extension/.output/chrome-mv3-dev` if you want hot reload while `./dev.sh` is running). Reload it after rebuilding; if you changed `wxt.config.ts`, reload the extension so Chrome picks up updated permissions.
3. Open http://localhost:5173/demo (or any regular `http://`/`https://` form page, such as a LinkedIn Easy Apply form). Tabs that were already open before the extension was installed or reloaded are handled by on-demand content-script injection; reload the tab only if Chrome reports the extension was re-enabled.
4. Click the **Auto Form** icon in the toolbar (it may be under the puzzle-piece Extensions menu), log in with your account, pick a category under **Fill with category**, and press **Scan & fill this page**.
5. Once your profile is filled in, the seven fields fill from it (with category fields overriding matching common fields when a category is chosen), the progress indicator reaches `7/7`, and the popup reports `7 fields / 7 suggestions / 7 filled`.
6. Open **Activity** in the workspace: the fill request is listed under **Form fills** with the category used.

Chrome blocks extensions on browser pages, PDF viewers, the Chrome Web Store, and some embedded frames; open the actual form page in its own tab. Off-site "Apply" links that open a company's application site are regular pages and work there.

### Resumes and cover letters

Upload your resumes and cover letters in **Brain, Documents**. Files named like "resume", "CV" or "cover letter" get that type automatically; change any document's type with the picker on its row. The extension popup has **Files to attach**: pick which resume (and cover letter) to use. The choice is remembered per site. On **Scan & fill**, upload fields labelled resume/CV or cover letter get that file attached; other upload fields (transcripts, ID proof…), fields that only take another file type, and sites that refuse the attached file are listed under *needs you*. The file goes only to the page you are filling, never to the AI.

### Share on your wifi

With `./dev.sh` running, run:

```bash
./share.sh
```

It rebuilds the web app and the extension from the current code and serves them at `http://<your wifi address>:8080` (set `SHARE_HOST` or `SHARE_PORT` to change them). Send people `http://<address>:8080/install.html`: it has a one-line Terminal command that installs the extension into `~/auto-form-extension`, and the one-time Chrome steps. Run `./share.sh` again after any change; it replaces the previous copy. Their popup then says a new version is ready, with the same command and a **Reload extension** button. Each person logs in with their own account and has their own Brain; AI filling uses the server's Sarvam key for everyone. Built files live in `.share/` (git-ignored).

## Run pieces manually

Backend:

```bash
cd app
./setup.sh
./run.sh
```

Web app:

```bash
cd web
npm install
npm run dev
```

Extension:

```bash
cd extension
npm install
npm run dev
```

Production single-origin mode — FastAPI serves the built React app alongside the API:

```bash
cd web && npm run build
cd ../app && ./run.sh
```

Then open http://127.0.0.1:8000/. Without `web/dist`, FastAPI only serves the API, and the Vite dev server handles the UI.

## Development

### Backend

```bash
cd app
uv run pytest -q
```

- `app/auto_form/db.py` — SQLite schema, migrations, and queries for profile fields, categories, category fields, data sources, activity events, and overview stats.
- `app/auto_form/profile_fields.py` — built-in field definitions, field types, default values, and type labels.
- `app/auto_form/documents.py` — accepted file types, kind classification, text extraction for text/PDF/DOCX files.
- `app/auto_form/matching.py` — category/custom-field and fact label matching plus deterministic built-in keyword rules against the stored profile.
- `app/auto_form/ai_fill.py`, `fill_checks.py`, `sarvam.py` — the AI fill loop, its value checks, and the Sarvam client. Tests use `tests/fakes.py` and never call Sarvam or the rate service.
- `app/auto_form/main.py` — FastAPI routes and SPA fallback from `web/dist`.

Tests use a temporary `AUTO_FORM_DATA_DIR` so they never touch your local workspace data.

### Web app

```bash
cd web
npm run compile   # tsc --noEmit
npm run build     # production build in web/dist
npm run dev       # Vite dev server on port 5173
```

- App shell, fixed top bar, and navigation: `web/src/components/app-shell.tsx`.
- Page header (fixed title, description, and actions): `web/src/components/page-header.tsx`, rendered into the slot provided by `web/src/components/page-header-slot.tsx`; the top bar carries only the breadcrumb and theme toggle.
- Pages: `web/src/pages/` (including `categories.tsx` and `category-detail.tsx`).
- Theme tokens live in `web/src/index.css`; dark mode is the default and toggles from the top bar (persisted in `localStorage` under `auto-form-theme`).
- API types and fetch helpers: `web/src/lib/api.ts`.

### API contract

`app/auto_form/models.py` is the source of truth. After changing the models:

```bash
cd app
./setup.sh                             # or: uv run python scripts/export_openapi.py
cd ../extension
npm run generate:api                   # rewrites lib/api-types.ts
```

### Extension

```bash
cd extension
npm run dev                            # dev server + opens browser; build in .output/chrome-mv3-dev
WXT_NO_BROWSER=1 npm run dev           # dev server / watcher only
npm run compile                        # tsc --noEmit
npm run build                          # production build in .output/chrome-mv3
npm run zip                            # packaged zip
```

- Popup UI and category picker: `extension/entrypoints/popup/App.tsx`
- Background orchestration and fill request (`categoryId`): `extension/entrypoints/background.ts`
- Scanning and applying fills: `extension/entrypoints/content.ts`

## API

The OpenAPI contract is `contracts/openapi.json`; the extension's TypeScript types are generated from it.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/auth/signup`, `/auth/login`, `/auth/logout` | Accounts for the web app (session cookie) |
| POST | `/api/v1/auth/token` | Log in and get a bearer token, for the extension and scripts |
| GET | `/api/v1/auth/me` | The logged-in account and its workspaces |
| GET, PATCH | `/api/v1/workspace` | The current workspace and its members; rename it |
| POST, DELETE | `/api/v1/workspace/members` | Add by `username`; remove with `/{user_id}` |
| GET | `/api/v1/category-templates` | Category templates |
| GET, PUT | `/api/v1/profile/json`, `/api/v1/categories/{id}/json` | Edit as JSON (`text`, optional `dry_run`) |
| POST | `/api/v1/categories/json` | Create a category from JSON |
| GET | `/api/v1/overview` | Stats (including categories), recent sources, recent activity |
| GET | `/api/v1/profile` | Common profile fields with types and last update time |
| PUT | `/api/v1/profile` | Update common profile field values |
| GET | `/api/v1/categories` | List categories with field counts |
| POST | `/api/v1/categories` | Create a category (`name`, optional `description` and `template_id`) |
| GET | `/api/v1/categories/{id}` | Category details with its fields |
| PATCH | `/api/v1/categories/{id}` | Rename or update a category |
| DELETE | `/api/v1/categories/{id}` | Delete a category and its fields |
| POST | `/api/v1/categories/{id}/fields` | Add a field (`label`, `value`, `type`, optional `source_id`) |
| PATCH | `/api/v1/categories/{id}/fields/{key}` | Update a category field; send `source_id: null` to clear its link |
| DELETE | `/api/v1/categories/{id}/fields/{key}` | Delete a category field |
| GET | `/api/v1/data-sources` | List stored data sources |
| POST | `/api/v1/data-sources` | Upload a file (`multipart/form-data`: `file`, optional `name`) |
| GET | `/api/v1/data-sources/{id}` | Source metadata, extracted-text preview, and `linked_fields` |
| GET | `/api/v1/data-sources/{id}/download` | Download the original stored file |
| POST | `/api/v1/data-sources/{id}/read-again` | Read a document again (new facts; facts you edited are kept) |
| GET, POST | `/api/v1/brain/facts` | List facts; add one (`label`, `value`, optional `unit`, `period`, `kind`, `sensitive`) |
| PATCH, DELETE | `/api/v1/brain/facts/{id}` | Edit, confirm (`status`), reject, mark sensitive; delete |
| GET, POST | `/api/v1/brain/standing-answers` | Standing answers to declaration questions |
| PUT, DELETE | `/api/v1/brain/standing-answers/{id}` | Edit or delete one |
| GET | `/api/v1/brain/past-answers` | Your past answers in this workspace |
| PUT, DELETE | `/api/v1/brain/past-answers/{id}` | Edit or delete one |
| GET, PUT | `/api/v1/brain/{facts,standing-answers,past-answers}/json` | Edit as JSON (`text`, optional `dry_run`) |
| GET, PUT | `/api/v1/brain/writing-notes` | Your writing notes (up to 2,000 characters) |
| GET | `/api/v1/ai/status` | Whether AI is on, the model and this month's usage (never the key) |
| DELETE | `/api/v1/data-sources/{id}` | Delete the source record and stored file; unlink category fields |
| GET | `/api/v1/activity` | Activity timeline (`limit` 1–200, default 100) |
| POST | `/api/v1/fill` | Fill fields from the brain, with AI when a key is set (optional `categoryId`, `context`, `pageHeading`) |
| POST | `/api/v1/fill/answers` | Save the final text of written answers after a form is submitted (up to 30) |

Everything below `/auth/me` in the table needs a login and an `X-Workspace-Id` header. For scripts, get a token first and add these headers to the examples that follow:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/token \
  -H 'Content-Type: application/json' \
  -d '{"username": "<username>", "password": "<password>"}'

# -H 'Authorization: Bearer <token>' -H 'X-Workspace-Id: <workspace-id>'
```

Example fill request (`categoryId` is optional; omit or send `null` for profile only):

```bash
curl -X POST http://127.0.0.1:8000/api/v1/fill \
  -H 'Content-Type: application/json' \
  -d '{
    "url": "http://localhost:5173/demo",
    "title": "Test form",
    "categoryId": "<category-id>",
    "fields": [
      {
        "id": "af-0",
        "tag": "input",
        "type": "email",
        "name": "email",
        "label": "Email",
        "autocomplete": "email"
      }
    ]
  }'
```

Response (field metadata is included; `sourceId` is added when the matched field is linked to a data source). `kind` is `matched`, `fact`, `converted`, `written` or `declaration`; `aiStatus` is `off`, `ok`, `partial` or `unavailable`; `needsYou` lists fields left for you, with a reason:

```json
{
  "fills": [
    {
      "id": "af-0",
      "value": "ada@example.com",
      "matchedKey": "email",
      "label": "Email",
      "fieldType": "email",
      "kind": "matched",
      "needsReview": false
    }
  ],
  "aiStatus": "off",
  "needsYou": []
}
```

Create a category and add a field linked to an uploaded source:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/categories \
  -H 'Content-Type: application/json' \
  -d '{"name": "Visa application", "description": "Fields for visa forms"}'

curl -X POST http://127.0.0.1:8000/api/v1/categories/<category-id>/fields \
  -H 'Content-Type: application/json' \
  -d '{
    "label": "Visa type",
    "value": "Tourist",
    "type": "text",
    "source_id": "<data-source-id>"
  }'
```

Example upload:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/data-sources \
  -F 'file=@resume.pdf' \
  -F 'name=My resume'
```

See [`docs/data-model.md`](docs/data-model.md) for field types, category matching order, activity event types, source-linking behaviour, and schema migrations.

## Security and current limitations

- Passwords are hashed, but profile and category values (including any tax or passport details) are not encrypted. Anyone who can reach the app can sign up, and there is no HTTPS built in, so do not expose it publicly as is. Uploaded files and extracted text are stored unencrypted in `app/data/`.
- Facts found in documents start as *To check*, and are used for filling straight away; the AI is told which facts are not checked yet and prefers confirmed ones. Reject wrong facts, and read what was filled, especially written answers, before submitting.
- With a key set, field labels, pasted context and non-sensitive brain data are sent to Sarvam (see **AI form filling** above). Detection of sensitive values is pattern-based; mark anything else private as sensitive yourself.
- Field types are metadata returned in API and fill responses; values are still stored as strings and type format validation is not enforced yet.
- Visible text-like inputs, textareas, selects, radio groups, checkboxes and custom dropdowns (a typing box or button with an ARIA list of options) are scanned. File inputs get your chosen resume or cover letter (see **Resumes and cover letters**); iframes and shadow DOM fields are not supported yet. A custom dropdown whose options only load as you type is filled only when one option matches the value.
- Without a key, matching is category-field labels first (when a category is selected), then your profile, then facts (confirmed first), then answers you typed for the very same question on an earlier form. Unmatched fields are left untouched.
- Extension site access (`host_permissions: <all_urls>`) lets the content script scan/fill forms on any `http://`/`https://` page and inject on demand into tabs opened before the extension was loaded or reloaded. The extension code only sends scanned field metadata to the configured app URL (defaults to `http://127.0.0.1:8000`; change it in the popup or in `extension/wxt.config.ts`).
- Browser-restricted pages (`chrome://`, the Chrome Web Store, PDF viewers, and some embedded frames) cannot be filled; the popup reports the restriction instead of injecting.

## Documentation

- [`docs/README.md`](docs/README.md) — documentation index and versioning/documentation sync rules.
- [`docs/data-model.md`](docs/data-model.md) — database tables, field types, categories, source links, matching, activity events, and migrations.
- [`CHANGELOG.md`](CHANGELOG.md) — version history (current: `0.3.0`).

## Research

- `reports/Chrome form autofill extension.md` — landscape and design research report.
- `research_notes/Chrome form autofill extension/` — source notes.

## License

MIT — see [LICENSE](LICENSE).
