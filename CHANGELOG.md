# Changelog

All notable changes to Auto Form are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Resumes and cover letters are attached to upload fields.** Documents have a type you can change in Brain, Documents (new type: Cover letter; files named like "cover letter" get it automatically). The popup has **Files to attach** with a resume and cover letter picker, remembered per site. Upload fields asking for a resume/CV or cover letter get the chosen file; other uploads, fields that take another file type and sites that refuse the file are listed under *needs you*. Files go only to the page, never to the AI.
- `PATCH /api/v1/data-sources/{id}` changes a document's type.
- **`./share.sh`** rebuilds and serves the app and extension to your wifi in one command, with an install page and a one-line install/update command. Shared extensions show **A new version of Auto Form is ready** in the popup, with a **Reload extension** button.

## [0.3.0] - 2026-12-22

### Added

- **Brain.** Everything a workspace has saved is used for filling: profile, categories, documents, and facts found in them. Uploads are read in the background into keyword-searchable pieces and editable facts; scans and photos (new: JPG and PNG uploads) are read through Sarvam Document AI.
- **AI form filling with Sarvam** (`sarvam-105b`), on whenever the server has `SARVAM_API_KEY`. One request from the extension; the server converts values (salary to LPA, currencies with today's rates), picks exact options, and writes answers to open questions fitted to the job description you paste, following plain writing rules (no stock phrases, no em dashes), with one rewrite pass. Falls back to plain matching if the AI fails or takes longer than `AUTO_FORM_AI_TIMEOUT_SECONDS` (default 90).
- **Brain page** with Documents (reading status, Read again), Facts (To check / Confirmed, edit, reject, sensitive, Edit as JSON), Standing answers, Past answers and Writing notes. **Settings** page with AI status, monthly usage and estimated cost, and the training opt-out notice.
- **Declarations** such as AI use, visa sponsorship and "I confirm…" are filled only from your standing answers, otherwise listed under *needs you*.
- **Extension:** radio groups and checkboxes; reads length and number limits, patterns, help text and existing values; **More context** box (kept until cleared); waits up to two minutes; outlines AI values, written answers, answers to check and fields that need you; never overwrites a field you typed in while waiting; shows the last result when the popup is reopened; saves the final text of written answers when a form is submitted.
- Test form: a job application section (AI-use radio, confirm checkbox, expected CTC in LPA, salary in USD, notice period, "Why do you want to join us?").
- API: `/api/v1/brain/*` (facts, standing answers, past answers, writing notes, each with JSON editing), `/api/v1/ai/status`, `POST /api/v1/data-sources/{id}/read-again`, `POST /api/v1/fill/answers`. Fill requests take `context` and `pageHeading`; responses add `kind`, `confidence`, `needsReview`, `aiStatus`, `aiMessage`, `needsYou`, `company` and `role`.
- `app/scripts/live_ai_check.py` runs the whole flow against Sarvam with sample documents.

### Changed

- **Data sources** became the Documents tab of the Brain page; `/data-sources` redirects there.
- Plain matching also uses facts (rejected facts and stories are skipped), and never fills a field that already had a value. Your profile and category values come before facts read from documents, and confirmed facts before ones still to check.
- Declarations are never filled by plain matching, with or without AI. Their value always comes from your own standing answer; the AI only says which one applies.
- Values too long for a field: written answers are shortened at a sentence end, phone numbers lose spaces or the country code, and anything else (emails, IDs) is left for you instead of being cut.
- Reading a document again keeps the facts you confirmed, rejected or marked sensitive.
- **Custom dropdowns** (Greenhouse, Ashby, Lever, Workday and other sites that build their own lists) are opened while scanning so their real options are read; values must be one of those options and are picked by clicking the option. Search-as-you-type lists (such as a city) pick the option that matches. Before, these looked like text boxes and could get text that was not an option.
- **Learning from your answers.** When you submit a form Auto Form worked on, every field you answered or corrected yourself is saved in Brain, Past answers ("You answered"). The same question on a later form is filled with it, and the AI may use it for the same question asked in other words. Declarations are still never filled on their own; Past answers has **Always answer this way** to turn one into a standing answer, and the needs-you reason says what you answered before. ID-like values are not kept, and long free text is kept only as a writing example.
- Extension: placeholder options such as "Select country" count as empty; written answers are saved only from the form that is submitted, also when the apply button sends it from script, and one past answer is kept per page and question. The popup has a Cancel button and follows a fill still running when reopened.

### Security

- Facts, profile and category values marked or detected as sensitive (PAN, Aadhaar, passport, bank account, IFSC, card numbers and date of birth) are never sent to Sarvam at fill time, and fields filled from them are not shown to the AI at all. The same patterns are masked in document excerpts, pasted context and text documents read for facts. Scans and photos are sent as images and cannot be masked. The key stays on the server.

## [0.2.0] - 2026-12-21

### Added

- Accounts with a username and password: sign up, log in, and log out in the web app, and a login in the extension popup. Repeated wrong passwords are slowed down. `app/scripts/reset_password.py` sets a new password.
- Workspaces: every account gets its own, and all profile, category, data source, and activity data belongs to one. Owners add people by username on the **Members** page; anyone in more than one workspace chooses which to enter after logging in, and can switch later.
- Category templates: a searchable gallery covering job roles, internships, VC, accelerator and grant applications, tax filing, visas, university, scholarships, rentals, and more.
- **Edit as JSON** for the profile and for categories, and **Paste JSON** to create a category. The copied text includes instructions, pasted text is checked with every problem located, and changes are listed before saving.
- Activity events record who made them.
- Show/hide button on password fields in the web app and extension popup.

### Changed

- Every API endpoint except health, signup, login, and logout needs a login, and workspace data needs an `X-Workspace-Id` header.
- New workspaces start with an empty profile instead of the demo one.
- Existing 0.1.0 data is kept and goes to the first account that signs up. A copy of the old database is saved as `auto_form.before-accounts.db`.

### Fixed

- Buttons and form fields use their intended text sizes and a pointer cursor; a base style was overriding them.
- Dialogs keep keyboard focus inside while open and return it when closed.

### Security

- Removed permissive CORS, which let any website open in the browser read the local API.

## [0.1.0] - 2026-12-21

### Added

- React workspace app (Vite, React 19, Tailwind CSS v4, shadcn-style primitives) replacing the initial static pages.
- Dark-first app shell with a fixed sidebar (brand, grouped navigation, API status, API docs), a fixed top bar containing only the breadcrumb and theme toggle, and a fixed page header (title, description, page-specific actions, and page-level filters such as data source search/type dropdown and activity filter tabs) rendered through a portal; only the content below the page header scrolls.
- **Overview** page with workspace stats (data sources, categories, profile fields, form fills, activity), recent data sources, and recent activity.
- **Data sources** page with drag-and-drop upload for TXT, MD, CSV, JSON, PDF, and DOCX files (10 MB limit), text extraction preview, search, type filter, download, delete confirmation, linked-field display on the source detail dialog, and deep links from category fields.
- **Profile** page for editing common profile fields grouped by Identity, Contact, Work, and Address.
- **Categories** workspace with create, rename, edit description, and delete flows. Categories group purpose-specific fields; examples include Job application, Visa application, and Tax filing.
- Category fields with user-defined label, value, and type, including create, edit, and delete flows, plus optional document links to uploaded data sources. Deleting a source automatically unlinks its category fields and records the change in activity.
- Category selection in the extension popup (`Fill with category`, persisted in `chrome.storage.local`); requests include `categoryId`, and category fields override common profile fields when labels match.
- **Activity** page tracking data-source uploads and deletions, profile edits, category and category-field changes, and form-fill requests (including the category used), with category filters.
- **Test form** page inside the workspace shell, showing the common profile values used for filling and guidance on selecting a category in the popup.
- SQLite persistence in `app/data/auto_form.db` plus uploaded files in `app/data/uploads/`, configurable with `AUTO_FORM_DATA_DIR`.
- Typed profile and category fields: `text`, `email`, `phone`, `url`, `long_text`, `number`, `date`.
- Fill suggestions include `label`, `fieldType`, and `sourceId` (when linked) in addition to `id`, `value`, and `matchedKey`.
- Category API: list, create, read, update, and delete categories plus create, update, and delete category fields.
- Extension content script accepts `number` and `date` input types in addition to `text`, `email`, `tel`, and `url`.
- Extension injects its content script on demand when a tab was opened before the extension was installed or reloaded, and reports a clear message for browser-restricted pages instead of the generic "not available" error.
- Single `dev.sh` script to start the FastAPI backend, React workspace, and WXT dev server together, with clean shutdown and `.dev-logs/` output.
- Production mode where FastAPI serves the built React app from `web/dist` alongside the API.
- Documentation set: `docs/README.md` index and sync policy, `docs/data-model.md`, and this changelog.
- Backend test coverage for workspace APIs, uploads, text/DOCX extraction, profile persistence, category and category-field CRUD, source linking/unlinking, category-aware fills, typed fill responses, and activity tracking.

### Changed

- FastAPI no longer renders the landing page or demo form from templates; it serves the JSON API and the built React app.
- The form-fill API reads profile data from SQLite instead of the previous in-memory hardcoded dictionary (defaults are seeded into SQLite on first run).
- Purpose-specific fields live in categories instead of the common profile; the fill API combines common profile fields with the selected category's fields.
- The extension popup and fill flow remain compatible with the stored profile; the demo form is now controlled React state.
- Existing workspaces with legacy custom profile fields are migrated into a `General` category on startup.
- Repository docs and README now point to `docs/` and this changelog.
- Removed the separator line under the fixed page header so the header flows directly into the scrolling page content.
