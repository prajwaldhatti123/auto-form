# Auto Form documentation

Current version: **0.3.0** (see [CHANGELOG.md](../CHANGELOG.md)).

## Documentation map

| Document | Covers |
| --- | --- |
| [README.md](../README.md) | Project overview, quick start, running the extension, API summary |
| [Data model](data-model.md) | SQLite tables, accounts, workspaces, templates, JSON editing, field types, common profile fields, categories, category fields, document links, the brain (facts, pieces, jobs, standing and past answers, writing notes), matching and AI filling, activity events, migrations |
| [Changelog](../CHANGELOG.md) | Version history in Keep a Changelog format |
| [Research report](../reports/Chrome%20form%20autofill%20extension.md) | Background research and landscape notes |
| Live OpenAPI docs | `http://localhost:5173/docs` in dev, or `http://127.0.0.1:8000/docs` when running the backend alone |
| API contract | [`contracts/openapi.json`](../contracts/openapi.json) generated from Pydantic models |

## Documentation and versioning rules

Every version change updates documentation in the same change set:

1. **Bump the version everywhere it is declared:**
   - `app/auto_form/__init__.py` (`__version__`)
   - `app/pyproject.toml` (`project.version`)
   - `web/package.json` (`version`)
   - `extension/package.json` (`version`)
2. **Add a changelog entry** in [CHANGELOG.md](../CHANGELOG.md) under a new version heading with the release date, grouped as Added / Changed / Deprecated / Removed / Fixed / Security where relevant.
3. **Update the current version** line at the top of this file.
4. **Regenerate the API contract and generated types** if any Pydantic request/response models changed:
   ```bash
   cd app && ./setup.sh
   cd ../extension && npm run generate:api
   ```
5. **Update [data-model.md](data-model.md)** when tables, columns, field types, matching rules, or activity event types change. Note any migration behaviour in `app/auto_form/db.py`.
6. **Update the [README](../README.md)** when setup commands, endpoints, features, or limitations change.
7. Keep docs written in the present tense for the current version; history belongs in the changelog.

## Versioning

This project follows [Semantic Versioning](https://semver.org/):

- **MAJOR** — breaking changes to public APIs, data formats, or extension contracts.
- **MINOR** — backwards-compatible features (for example new endpoints, field types, or workspace pages).
- **PATCH** — backwards-compatible fixes and documentation-only updates.
