# Changelog

All notable changes to Auto Form are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to [Semantic Versioning](https://semver.org/).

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
