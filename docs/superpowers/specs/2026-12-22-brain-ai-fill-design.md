# Brain and AI form filling: design

Date: 2026-12-22. Status: reviewed, awaiting approval.

## Intent

Auto Form fills web forms from what the user has saved. Today it only matches
field labels against profile and category fields by keyword, so anything it
has no keyword for stays empty, and values are copied as they are, never
converted.

The user wants the app to act like their "brain": everything they have
(profile fields, categories, uploaded documents such as resumes, offer
letters, bills and tax papers, and answers written before) is collected in
one place, and an AI uses it to fill **any** field on a form. That includes
fields nobody planned for, values that need converting (salary as CTC,
monthly or annual, lakhs per annum, another currency), and questions that
need a written answer ("Why do you want to join us?") fitted to the company
and job description.

**Main focus for this version: job application forms.** Tax and other forms
benefit from the same brain later, without special handling now.

AI provider: **Sarvam** (user's choice).

## Goals

1. Upload documents, including scanned PDFs and photos, and have the app pull
   out short, editable **facts**, each tied to its source.
2. Fill **every** field on a form, simple ones included, with values in the
   exact format each field asks for.
3. Write answers to open questions that sound like the user wrote them,
   specific to the pasted job description and company.
4. Let the user paste a job description, or any notes, into a **More context**
   box in the extension popup before filling.
5. Remember answers per company and question. When the user edits an AI
   answer before submitting, keep their edited version.
6. Keep working when the AI is off, unset or failing: plain matching fills
   what it can, as today.

## Non-goals (this version)

- Importing GitHub or portfolio links (next phase).
- Tax-form-specific logic.
- Embeddings or meaning-based search.
- Remembering a job description from a previous tab (the user pastes it).
- Auto-submitting a form, or clicking "Next" on multi-step forms.
- Custom-drawn dropdowns built from `div`s, such as Workday's. Native fields,
  radio buttons and checkboxes only.

## Anti-goals (a failure even if it technically works)

- **Answers that read as AI-written.** See "Writing rules".
- **Made-up facts.** The AI must never invent employers, numbers, dates,
  degrees or skills. A value it cannot support from the brain stays empty.
- **The AI answering declarations on the user's behalf.** For example,
  "Are you using AI to fill this form?", "I confirm the above is true", or
  criminal-record and visa questions. See "Declarations".
- **Whole documents sent to the AI on every fill.**
- **A fill that breaks when Sarvam is slow or down.**

## Constraints

- **Sarvam API.**
  - Chat: `POST https://api.sarvam.ai/v2/chat/completions`. It's
    OpenAI-compatible, uses an `api-subscription-key` header, and model
    `sarvam-105b` (128K context). It supports
    `response_format: {type: "json_schema", strict: true}`.
  - Reasoning is on by default and counts toward `max_tokens`, so always set
    `max_tokens` and `reasoning_effort` explicitly.
  - Rate limit on pay-as-you-go: 60 requests per minute.
  - Price: ₹10 per million input tokens, ₹25 per million output tokens.
  - Document AI parse (`/doc-ai/v1/job/parse`) is an async job, with up to 20
    pages per request and ₹0.50 a page. It handles PDF, JPEG, PNG, TIFF and
    DOCX in 22 Indian languages plus English. The exact job endpoints and
    file-size limits are still unconfirmed: read
    https://docs.sarvam.ai/doc-ai/api/document-intelligence/languages-formats-limits
    before building.
  - Sarvam offers no documented embeddings API.
- **Privacy.** By default, Sarvam may train on API inputs and keeps them for 30
  days. The app must:
  1. tell the user to opt out in their Sarvam account (Settings page);
  2. never send **sensitive facts** (see Facts) to the AI;
  3. at fill time, send only facts and matching snippets, never files.
- **API key.** Read from the server's environment (`SARVAM_API_KEY`), never
  stored in the extension or the browser. The web app only shows whether a
  key is set.
- **Existing app.**
  - FastAPI with SQLite (`app/auto_form`).
  - Every query is scoped to a workspace (`Scope`). The brain belongs to the
    workspace, like profile and categories today.
  - Data sources already upload and extract text for `.txt .md .csv .json
    .pdf .docx` (`documents.py`).
  - Fill is `POST /api/v1/fill` (`main.py`, `matching.py`).
  - The extension scans `input` (text, email, tel, url, number, date),
    `textarea` and `select` (`extension/entrypoints/content.ts`).
- **One request per fill (user's decision).** The extension sends one request
  and waits for the whole answer. Nothing is filled before the AI's result.
  Taking longer is fine; the popup shows progress while it waits. How the app
  talks to Sarvam behind that request (how many calls, retries, checks) is the
  builder's choice.

## Approaches considered

- **A. Facts plus keyword search (chosen).** Extract facts once per upload.
  Every fill sends all non-sensitive facts plus keyword-matched snippets of
  the original text.
  - Cheap and fast per fill, the user can see what the AI knows, and nothing
    is sent wholesale.
  - Costs one AI call per upload.
- **B. Send all document text on every fill.** Simplest, but cost and delay
  grow with every document. It breaks past about 128K tokens, and sends full
  tax papers each time.
- **C. Embeddings search.** Sarvam has none, so it needs a second provider or
  a heavy local model. Worth it only if keyword search proves too weak.

The user picked **A**, with job forms as the main focus.

## What the brain is

The brain is the workspace's whole store, made of five parts:

| Part | What it holds | Where it comes from | Sent to AI at fill time |
|---|---|---|---|
| Profile fields | name, email, phone, links… | exists today | yes |
| Category fields | role-specific values, e.g. "Fullstack Developer" | exists today, chosen in the popup | yes, for the chosen category |
| **Facts** | short labelled values with a source, e.g. "Annual CTC: ₹18,00,000 (offer_letter p2)" | extracted from documents by AI, or added by hand | yes, except sensitive ones |
| **Pieces** | the documents' text split into chunks with page numbers | made at upload | only the few that match the form's questions |
| **Past answers** | what was filled for open questions, by company and question | saved after each fill and on submit | the most similar few |

Plus two small user-set parts:

- **Standing answers**: the user's own fixed answers to declaration-type
  questions (see Declarations).
- **Writing notes**: a short free-text note on how the user writes, e.g.
  "short sentences, no buzzwords, mention I'm based in Pune".

### Facts

Each fact has:

- `label` (e.g. "Annual CTC")
- `value` ("1800000")
- `unit` (currency code or `none`)
- `period` (`year`, `month` or `none`)
- `kind`: `fact`, or `story` for a short achievement or project description
  usable in written answers
- `source_id`, `page`, `confidence` (0–1)
- `status`: `suggested`, `confirmed` or `rejected`
- `sensitive` (bool)

**Sensitive** means government IDs (PAN, Aadhaar, passport), bank account and
IFSC, card numbers, and dates of birth. It's set automatically from the label
and value pattern, and the user can change it.

Sensitive facts are never sent to the AI. They are filled only by plain
matching, when a field's label clearly asks for that fact.

The user reviews facts on the Brain page: confirm, edit, reject, add, and
mark sensitive. Suggested facts are usable before confirmation. The AI is
told they're unconfirmed.

### Pieces

- **Splitting:** about 1,500 characters each, on paragraph boundaries, keeping
  page numbers.
- **Search:** stored in an SQLite FTS5 table (built into SQLite, no new
  service).
- **At fill time:** the app takes the words from field labels the brain has
  no fact for, and from the pasted context. It searches the pieces with those
  words and adds the top few to the request, about 6 pieces or 8K characters
  in total.

## Uploading a document

1. The upload is accepted as today. Images (`.jpg .jpeg .png`) are added to
   the accepted types.
2. Text is read locally for text, DOCX and text PDFs. A PDF that yields almost
   no text (under about 200 characters per page) is treated as scanned, and
   it and all images go to Sarvam Document AI to become markdown.
3. The text is split into pieces and indexed.
4. One `sarvam-105b` request extracts facts as strict JSON. Long documents are
   sent in parts that fit the context.
5. Each document shows a status: `reading`, `ready` or `failed` (with reason
   and a **Retry** button).
   - Steps 2–4 run in the background in the app process. A simple job queue
     is enough. They must not block the upload response.
   - Unfinished jobs restart when the app restarts.
6. Re-uploading or deleting a document removes its old facts and pieces
   (facts the user edited or confirmed are kept, with the source marked
   "deleted").

Without a Sarvam key, documents are still stored and searchable as pieces.
Fact extraction and scanned-document reading wait until a key is set.

## Filling a form

### Extension: what it reads

Today it reads label, name, id, placeholder, aria-label, autocomplete,
required and options. It will also read:

- `maxlength`, `minlength`, `pattern`, `min`, `max`, `step`
- help or description text: `aria-describedby`, plus small text right
  next to the field
- **radio groups** (the group's question from the `fieldset` `legend`, or
  nearby text, and each option's label) and **checkboxes**, as new field
  kinds
- the page's main heading
- the pasted **More context** text

### Extension: popup

- **"More context" box** (multi-line), above the Fill button, with a hint:
  "Paste the job description or anything this form should know." It stays
  until **Clear** is clicked, so multi-page forms can be filled without
  pasting again.
- After a fill, each field is listed with a marker:
  - **Matched**: plain match
  - **AI**: an AI-filled value
  - **Written**: an AI-written answer
  - **Needs you**: a declaration with no standing answer, or a value the
    brain can't support
  - **Skipped**: the field already had a value the user typed
- While waiting, the popup shows progress ("Reading the form…", "Writing
  answers…") and stays usable to cancel. Closing the popup must not lose the
  result: the request runs in the background worker, which fills the page
  when the answer arrives.

### Server: the fill

`POST /api/v1/fill` accepts the new field details plus `context` (the pasted
text), and returns every field's value in one response. The extension fills
everything at once when it arrives.

Behind that one request the server runs its own loop with Sarvam. It may
split work into several calls, run them in parallel, retry, or rewrite
answers that fail the checks. A suggested shape:

- one call for values (facts, conversions, options, declarations)
- one for written answers
- a rewrite pass for anything failing validation

What goes into the calls:

1. Plain matching runs first, as today. Profile, category and **fact** labels
   all take part. Its results are passed to the AI as hints, and are the only
   way sensitive facts are filled.
2. The AI gets:
   - every field, with what plain matching suggested for it
   - profile and category values, non-sensitive facts, matched pieces
   - up to 5 most similar past answers
   - standing answers, writing notes, the pasted context, the page title
     and URL
3. For each field the AI returns:
   - `value`
   - `kind`: `fact`, `converted`, `written`, `declaration` or `unknown`
   - `used`: ids of the facts or pieces used
   - `confidence`
4. The server checks each value before returning it:
   - select, radio and checkbox values must be exactly one of the options
   - length within `maxlength` (trim at a sentence end if over)
   - numbers parse
   - email and URL fields look valid
   - `fact` and `converted` values must list at least one fact used

   Anything failing is retried once, then dropped in favour of plain
   matching's value.
5. **Time limit and failure:**
   - The whole fill may take up to about 90 seconds, set in configuration.
   - If Sarvam errors, has no key, or runs past the limit, the server returns
     plain matching's values, marked "AI unavailable", so the user still gets
     something.
   - The extension's request waits at least as long as the server limit.
6. **Fields that already have a value** (typed by the user) are sent as given
   and never overwritten.

### Conversions

- **Salary.** The model converts between annual and monthly, CTC and fixed
  pay (only if both are known facts), and lakhs per annum vs. full rupees.
  Each converted value says which facts it came from.
- **Currency.** The server gives the model today's rate. It fetches daily
  rates from a free source, e.g. the ECB rates served by frankfurter.app
  (builder may choose another), caches them for a day, and adds only the
  rates the form needs. The rate used is logged. If no rate is available, the
  field is left for the user.
- **Dates and phone numbers:** formatted to the field's pattern or
  placeholder.

### Declarations

Questions where the answer is a statement by the user, not a fact:

- "Are you using AI to complete this application?"
- consent and "I confirm" checkboxes
- criminal record, visa or sponsorship, relatives at the company
- notice-period promises

How they're handled:

- The model labels these `declaration`. It may suggest which **standing
  answer** applies, but never writes one itself.
- Standing answers are set by the user on the Brain page, as
  question-and-answer pairs, e.g. "Do you use AI tools to fill applications?
  → [the user's own answer]". The app never pre-fills a standing answer.
- With no standing answer that fits, the field is left empty and marked
  **Needs you**.

### Writing rules (human-sounding answers)

These go in the system prompt and are checked in code where possible:

- **First person, plain words.** Write the way the user would talk to a
  hiring manager. Use contractions. Vary sentence length.
- **Specific over general.** Use at least one concrete detail from the user's
  facts or stories, and at least one from the pasted job description or
  company. If there's no job description, use the company name and role from
  the page.
- **Banned openers and filler:** "I am thrilled / excited to", "I am writing
  to express", "passionate about", "leverage", "synergy", "delve", "in
  today's fast-paced world", "I believe I would be a great fit". Also no
  em dashes, no three-item lists used for rhythm, and no closing summary
  sentence.
  - A server-side check rejects answers containing the banned phrases and
    asks the model once to rewrite. If the second try still fails, it's kept
    but marked **Written – check**.
- **Length:** fit `maxlength`. Without one, 60–120 words for "why" questions
  and one sentence for short text fields.
- **Voice:** follow the writing notes, and match the tone of the user's
  edited past answers. These are the best guide to their voice.
- **Never claim anything not in the brain.**

### Learning from edits

- The extension remembers what it filled into **written** fields. When the
  form is submitted, it sends the final text of those fields to
  `POST /api/v1/fill/answers`, along with company, role, question, page URL
  and whether it was edited.
- Edited answers are marked as the user's own and weighted first when picking
  past answers.
- Company and role come from the AI's reading of the context and page.

## Who the brain belongs to (decided during review)

- **Workspace-wide:** facts, pieces, documents and standing answers belong to
  the workspace, like profile and categories today. Members of a shared
  workspace see them.
- **Per person:** writing notes and past answers belong to each user within
  the workspace, so two people's voices never mix.
- **One key for the whole app (user's decision).** The Sarvam key is set once
  on the server, and every account and workspace on that server uses it. All
  use is billed to the key's owner. There's no per-workspace gating. AI is on
  whenever a key is set.
- **Training opt-out:** it's a setting on the key owner's Sarvam account, so
  the Settings page reminds them once, with a link.
- **Existing documents:** when a key is first set, documents already stored
  are queued for reading from disk (the database keeps only a 4,000 character
  preview). A **Read again** button per document does the same on demand.

## Web app changes

- **Brain page** (replaces "Data sources" in the menu). Tabs:
  - **Documents**: upload, status, retry, delete
  - **Facts**: list grouped by document, filter suggested/confirmed,
    edit, confirm, reject, add, mark sensitive
  - **Standing answers**
  - **Past answers**: by company, editable, deletable
  - **Writing notes**
  - Facts, standing answers and past answers also get **Edit as JSON**, with
    instructions and validation, like profile and categories today.
- **Settings section**:
  - whether a Sarvam key is set
  - a reminder and link to opt out of Sarvam training
  - this month's AI use for the whole app (number of requests and an
    estimated cost from token counts in Sarvam's responses)
- The existing profile and category pages stay as they are.

## Data model additions

All tables carry `workspace_id`, like the rest:

- `brain_facts` (fields as in "Facts")
- `brain_pieces` plus an FTS5 table over its text (`source_id`, `page`,
  `ordinal`, `text`)
- `document_jobs` (`source_id`, `step`, `status`, `error`, `attempts`,
  timestamps)
- `standing_answers` (`question`, `answer`)
- `past_answers` (`user_id`, `company`, `role`, `question`, `answer`, `edited_by_user`,
  `url`, `created_at`)
- `ai_usage` (date, request kind, input and output tokens)
- `user_writing_notes` (`user_id`, `workspace_id`, `notes`)

Migrations follow the existing pattern in `db.py` (back up first, add
tables).

## Testing

- **Unit tests:**
  - splitting text into pieces
  - the sensitive-fact detector
  - output validation (options, length, numbers, banned phrases)
  - currency conversion with a fixed rate
  - declaration handling
  - fallback when the AI errors or times out
- **Sarvam client:** wrapped so tests use a fake that returns recorded JSON.
  No test calls the real API.
- **One manual check script** that calls the real API with a sample resume
  and a sample job form, run only when `SARVAM_API_KEY` is set.
- **Extension:** a demo page with:
  - radio groups, checkboxes and character limits
  - an "Are you using AI?" radio question
  - a salary field in LPA and one in USD
  - a "Why join us?" textarea

  A browser test checks markers, no overwriting, and that the submit capture
  sends edited text.

## Left to the builder

- Exact prompts and JSON schemas, within the rules above.
- How the background queue is built, if it survives restarts and doesn't
  block requests.
- Piece size and search ranking details.
- The currency rate source.
- Screen layouts, following the existing UI components and the standing
  frontend basics.

## Later phases

1. GitHub and portfolio links: import repos, READMEs and site text as
   documents.
2. Remembering the job page when "Apply" opens a new page.
3. Custom-drawn dropdowns on Workday or Greenhouse-style forms.
4. Embeddings, if keyword search proves too weak.
