# Data Models and Architecture for a Cross-Domain User Context Store (Form Autofill)

Scope: schema and abstraction options for a user-owned context store that powers a Chrome/Chromium form-filling extension plus companion app. Covers jobs today, admissions next, and arbitrary forms later. Research date: December 2026.

## 1. Existing Schemas: JSON Resume, HR Open Standards, schema.org Person, Europass, Reactive Resume, LinkedIn Export

### Takeaway
Every existing schema is a document- or exchange-format, not a personal context store: they describe one resume or one credential, not a person's reusable facts, answer bank, provenance, or sensitive-data classes. Use JSON Resume as the lowest-common-denominator import/export format, HR Open LER-RS/TCP as the verified-credential target, schema.org Person for identity/entity linking, and Europass ELM only for EU learning credentials. Reactive Resume is the best reference for schema tooling (Zod as source of truth compiled to JSON Schema).

### Cited Findings

**JSON Resume**
- The canonical schema is a JSON Schema draft-07 document with top-level sections `basics`, `work`, `volunteer`, `education`, `awards`, `certificates`, `publications`, `skills`, `languages`, `interests`, `references`, `projects`, and `meta`; every object sets `additionalProperties: true`, so arbitrary extension fields are tolerated — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json)
- Dates use a custom `iso8601` pattern that allows `YYYY`, `YYYY-MM`, or `YYYY-MM-DD`, explicitly to express partial/uncertain dates (e.g., "2023-04") — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json)
- Work, volunteer, and project entries carry a `summary` plus a `highlights` string array for achievement bullets; education carries `institution`, `area`, `studyType`, dates, `score`, and `courses` — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json)
- `meta` holds `canonical` (URL), semver `version`, and `lastModified` — document-level versioning only — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json)
- There are no fields for work authorization, sponsorship, salary expectations, EEO/demographic data, answer banks, document variants, or provenance; items have no stable IDs — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json)

**HR Open Standards (LER-RS / Trusted Career Profile)**
- HR Open Standards 4.5 Final released 5 Feb 2026; 4.6 Candidate (updated 9 Oct 2026) is the first release with a JSON-LD context and VC 2.0 support — [HR Open Standards](https://www.hropenstandards.org/standards); [OPDM standards landscape](https://docs.opdm.org/model/standards/)
- Version 4.5 evolves the Learning and Employment Record Resume Standard (LER-RS) into the Trusted Career Profile (TCP), combining LERs and verifiable credentials (Open Badges, Comprehensive Learner Records) with self-attested information, targeting ATS/talent systems — [HR Open Standards](https://www.hropenstandards.org/standards)
- The recruiting specification defines `PositionOpening`, `Candidate`, `SearchDocument`, `ApplicationForm`, `EmploymentEligibility-I-9`, and `WorkerOnBoarding`; `Candidate` explicitly may include data not typical on a resume, "such as remuneration requirements and various position preferences" — [HR Open Standards](https://www.hropenstandards.org/standards)
- Schemas are published as JSON Schema and XML, with strongly typed entities and extensible `UserArea` fields — [schema.hropenstandards.org](https://schema.hropenstandards.org/)
- LER-RS V2 goals include machine-readable/verifiable data, an open API for wallets/HRIS plug-ins, composite resume building from selectable JSON objects transformed into JSON-LD LER verifiable credentials, narrative inclusion as a credential, and self-sovereign selective disclosure — [LER-RS](https://www.hropenstandards.org/ler-rs)
- The OPDM project, which exports to TCP 4.6, deliberately never writes TCP fields for birth date, gender, ethnicity, citizenship, and military status — evidence that sensitive fields exist in the schema but should be excluded from portable exports — [OPDM standards landscape](https://docs.opdm.org/model/standards/)

**schema.org Person**
- `Person` is a Thing subtype with ~100 properties including `givenName`, `additionalName`, `familyName`, `honorificPrefix/Suffix`, `email`, `telephone`, `address` (PostalAddress), `birthDate`, `gender`, `nationality`, `jobTitle`, `worksFor`, `alumniOf`, `knowsAbout`, `skills`, `hasCredential`, `hasOccupation`, `knowsLanguage`, `sameAs`, and `pronouns`; equivalent class `foaf:Person` — [schema.org/Person](https://schema.org/Person)
- schema.org reports usage on 10M+ domains (Google index, Nov 2026), making it the broadest person-identity vocabulary — [schema.org/Person](https://schema.org/Person)
- `sameAs` is defined as a URL that "unambiguously indicates the item's identity" (e.g., Wikipedia, Wikidata), useful for linking source profiles — [schema.org/Person](https://schema.org/Person)
- It has no work-history-with-bullets structure, no application-answer semantics, no provenance/confidence, and no notion of document variants — [schema.org/Person](https://schema.org/Person)

**Europass / European Learning Model (ELM)**
- ELM is a multilingual (30 languages) learning data model with over 500 properties, built on the W3C Verifiable Credential data model, covering formal, non-formal, and informal learning; it defines Application Profiles for credentials (EDC generic/full), learning opportunities/qualifications (LOQ), and accreditation (AMS) — [Europass ELM Browser](https://europa.eu/europass/elm-browser/index.html)
- ELM is available as JSON Schema via the EU Publications Office, alongside RDF SHACL; the EDC application profile is the JSON implementation currently published — [Europass ELM Browser](https://europa.eu/europass/elm-browser/index.html)
- The model has four levels: a European information model, the ELM ontology, application profiles, and national/regional/sectoral extensions — a useful precedent for "core + profile + extension" layering — [Europass ELM Browser](https://europa.eu/europass/elm-browser/index.html)

**Reactive Resume**
- Reactive Resume stores each resume as one JSON object validated by a public JSON Schema (draft 2020-12) served at `/schema.json`; the schema is generated from Zod definitions (`packages/schema/src/resume/data.ts`) — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema); [DeepWiki schema architecture](https://deepwiki.com/reactive-resume/reactive-resume/5.1-resume-schema-and-data-contracts)
- Six required top-level properties: `picture`, `basics`, `summary`, `sections`, `customSections`, `metadata`; built-in sections include profiles, experience, education, projects, skills, languages, interests, awards, certifications, publications, volunteer, and references — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema)
- Custom sections have an `id` and a `type` that selects the item shape, with renderer-safe validation of item schemas — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema); [DeepWiki schema architecture](https://deepwiki.com/reactive-resume/reactive-resume/5.1-resume-schema-and-data-contracts)
- Dated items use a `dates` object with `start`, `end`, and `present`, while `description`/`summary.content` are HTML strings — rich text and presentation are stored in the same document — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema)
- The format has no top-level `version` or `$schema` field and is explicitly "Reactive Resume's own format, not the community JSON Resume format"; it can import JSON Resume files — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema)
- Cover letters are their own documents; legacy `cover-letter` custom sections are migrated out on save/import — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema)

**LinkedIn data export**
- LinkedIn delivers a ZIP of CSVs (plus a Rich Media directory); observed files include `Profile.csv`, `Email Addresses.csv`, `PhoneNumbers.csv`, `Positions.csv`, `Education.csv`, `Skills.csv`, `Certifications.csv`, `Projects.csv`, `Languages.csv`, `Volunteering.csv`, `Recommendations_Received.csv` — [IndieWeb LinkedIn](https://indieweb.org/LinkedIn); [linkedinto parser](https://github.com/bfcarpio/linkedinto/blob/89885632/src/linkedinto/parser.py)
- Observed columns: `Positions.csv` = Company Name, Description, Location, Start Date, End Date, Title; `Skills.csv` = Skill Name; `Profile.csv` includes First Name, Last Name, Headline, Summary, Geo Location, Websites — [IndieWeb LinkedIn](https://indieweb.org/LinkedIn); [job-application-agent archive reader](https://github.com/jbaptisteall/job-application-agent/blob/main/src/job_application_agent/archive.py)
- LinkedIn does not publish file names, column names, column order, or encoding; parsers must tolerate aliases (`Started On` vs `Start Date`, `Finished On` vs `End Date`) and note lines above headers — [Tap for Network field reference](https://tapfornetwork.com/linkedin-data-export/field-by-field); [job-application-agent archive reader](https://github.com/jbaptisteall/job-application-agent/blob/main/src/job_application_agent/archive.py)
- The export has no stable record IDs, no EEO/answer data, and no schema guarantee — it is a connector input, not a data model — [IndieWeb LinkedIn](https://indieweb.org/LinkedIn); [Tap for Network field reference](https://tapfornetwork.com/linkedin-data-export/field-by-field)

### Inferences
- Use JSON Resume as the import/export baseline because it is permissive, widely understood, and already has achievement bullets and partial dates; extend it through a sidecar canonical model rather than by mutating the schema.
- Use HR Open LER-RS/TCP as the long-term target for verified credentials and selective disclosure, but not as the internal store: it is exchange-oriented, heavy, and its V2 was still a release candidate in 2026.
- Use schema.org Person only for identity/entity fields and `sameAs` links; do not try to express work history or application answers in it.
- Reactive Resume validates the "Zod -> JSON Schema 2020-12" tooling pattern, but its presentation-coupled document (templates, typography, HTML) should not be the context store's canonical shape.
- A canonical internal model should be person-centric and fact-based; resumes, cover letters, and credentials are projections/exports of it.

### Gaps
- I did not verify the exact HR Open `Candidate` JSON Schema field-by-field (the schema site and standards pages were reviewed, not the full candidate schema artifact).
- LER-RS V2 / TCP 4.6 was still a candidate release as of October 2026; final field names may change.
- No official LinkedIn export schema exists; all column knowledge above comes from third-party parsers and observed files.
- No public admissions-domain schema was found (see Section 2).

## 2. Application Data Specifics: Job Applications, EEO, Admissions, Documents

### Takeaway
Contact/identity fields already have a browser-standard vocabulary (HTML autocomplete tokens), but job-specific intents (authorization, sponsorship, salary, availability, EEO, veteran, disability, referral) and admissions intents (tests, activities, essays, recommenders) have no machine-readable standard. EEO/veteran/disability questions come from regulated forms with fixed option sets and confidentiality rules, which should drive a versioned, sensitivity-classed answer bank.

### Cited Findings

**Browser-native field vocabulary**
- The HTML `autocomplete` attribute defines the canonical token list for person/contact/payment fields: `name`, `honorific-prefix`, `given-name`, `additional-name`, `family-name`, `honorific-suffix`, `nickname`, `username`, `organization-title`, `organization`, `street-address`, `address-line1..3`, `address-level1..4`, `country`, `country-name`, `postal-code`, `tel` and component tokens, `email`, `impp`, `bday` and components, `sex`, `url`, `photo`, `language`, plus `section-*`, `shipping`, and `billing` grouping tokens — [MDN autocomplete](https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/autocomplete)
- `sex` is defined as gender identity "as freeform text without newlines," with examples including Female, Male, Nonbinary — it is not an EEO taxonomy — [MDN autocomplete](https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/autocomplete)
- Providing valid autocomplete tokens satisfies WCAG 2.2 SC 1.3.5 "Identify Input Purpose" (Level AA) — a standards-based reason for sites to expose machine-readable field intent — [MDN autocomplete](https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/autocomplete); [WCAG 2.2 SC 1.3.5](https://www.w3.org/WAI/WCAG22/Understanding/identify-input-purpose.html)

**Job application fields**
- HR Open's recruiting suite covers the application lifecycle including `ApplicationForm` and `EmploymentEligibility-I-9`, and its `Candidate` object carries remuneration requirements and position preferences beyond resume content — [HR Open Standards](https://www.hropenstandards.org/standards)
- EEO-1 race/ethnicity categories (adopted 2005, implemented 2007) are seven: Hispanic or Latino; White (Not Hispanic or Latino); Black or African American (Not Hispanic or Latino); Native Hawaiian or Other Pacific Islander (Not Hispanic or Latino); Asian (Not Hispanic or Latino); American Indian or Alaska Native (Not Hispanic or Latino); Two or More Races (Not Hispanic or Latino) — [2024 EEO-1 Component 1 Instruction Booklet (EEOC)](https://www.reginfo.gov/public/do/DownloadDocument?objectID=156685301)
- Voluntary self-identification is the EEOC's preferred method, and where records are kept they "should be kept separately from the employee's basic personnel file or other records available to those responsible for personnel decisions" — [2024 EEO-1 Component 1 Instruction Booklet (EEOC)](https://www.reginfo.gov/public/do/DownloadDocument?objectID=156685301)
- OMB's 2024 revision of SPD 15 changes federal race/ethnicity minimum categories to a combined question with a new Middle Eastern or North African category; the 2024 EEO-1 materials still used the older seven categories, and the EEO-1 was reported in December 2026 to be rescinded effective February 2027 — treat as a taxonomy-versioning signal; this comes from a secondary legal-analysis source, not a primary EEOC/OMB document — [LegalClarity EEOC race categories](https://legalclarity.org/eeoc-race-categories-and-ethnicity-definitions/)
- OFCCP Form CC-305 (expires 04/30/2026) asks disability status with three response options: "Yes, I have a disability, or have had one in the past"; "No, I do not have a disability and have not had one in the past"; "I do not want to answer"; it states the answer is confidential and "No one who makes hiring decisions will see it" — [OFCCP CC-305 form](https://www.dol.gov/sites/dolgov/files/ofccp/regs/compliance/sec503/self_id_forms/503self-idform-04262023.pdf)
- CC-305's disability examples were revised in 2023 (e.g., mental health conditions, neurodivergence, mobility impairment, traumatic brain injury), illustrating that option text changes over time — [Fisher Phillips summary](https://www.fisherphillips.com/en/insights/insights/attention-federal-contractors-revision-of-disability-self-id-form)
- VEVRAA protected-veteran self-ID has four categories — disabled veteran, recently separated veteran, active duty wartime or campaign badge veteran, Armed Forces service medal veteran — with responses including "I identify as one or more of the classifications," "I am not a protected veteran," and "I do not wish to answer" — [DOL OFCCP VEVRAA self-ID form](https://www.dol.gov/agencies/ofccp/vevraa/self-id-form)
- Common ATS questions such as legal work authorization, future sponsorship, salary expectations, start availability, and referral source are not covered by a single public field standard; the closest domain anchors are HR Open's I-9 eligibility object and Candidate remuneration/preferences fields — [HR Open Standards](https://www.hropenstandards.org/standards)

**Admissions data (Common App as reference)**
- Common App's first-year flow asks for high school transcript/grades and current courses, activities/work/responsibilities, SAT/ACT and other test scores with dates, parent/guardian occupation, employment status, and education, and academic honors — [Common App first-year guide](https://www.commonapp.org/apply/first-year-students/)
- The Testing section self-reports ACT, SAT, SAT Subject Tests, AP, IB, Cambridge, and English-proficiency tests (Cambridge English, Duolingo, IELTS, PTE Academic, TOEFL); colleges set policies (always required, sometimes required, never required, flexible, ignored) and official scores still go through the testing agency — [Common App Testing guide (PDF)](https://www.commonapp.org/static/d5fca99aebaebd5bee20bb26d2edc802/Resource_FY_Testing_ENG_2025.06.25_0.pdf)
- The application has a common part ("My Common Application": Profile, Family, Education, Testing, Activities, Writing) plus per-college questions, essays, and recommendation rules under "My Colleges" — [Angela Media Common App guide](https://angelamedia.com/en/education/college-admissions/common-app-how-to/) (secondary)
- Activities are capped at 10, with position (50 chars), organization (100 chars), and description (150 chars), plus years of participation, hours/week, and weeks/year; a "Responsibilities and circumstances" checklist was added — [Angela Media Common App guide](https://angelamedia.com/en/education/college-admissions/common-app-how-to/) (secondary; character limits should be re-verified against the live form)
- Recommender types are counselor, teacher, other recommender (arts teacher, clergy, coach, college access counselor, employer, family member, peer, other), and advisor; counselors submit the School Report and transcript, teachers submit letters, and FERPA release/waiver choices lock after the first submission — [Common App first-year guide](https://www.commonapp.org/apply/first-year-students/)
- Students can list up to 20 colleges, each with its own questions and writing supplement — [Angela Media Common App guide](https://angelamedia.com/en/education/college-admissions/common-app-how-to/) (secondary)

**Document types**
- Resume variants and cover letters: Reactive Resume models cover letters as separate documents and supports multiple resume documents — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema)
- Transcripts: Common App distinguishes counselor-submitted School Report/transcript from self-reported grades/courses — [Common App first-year guide](https://www.commonapp.org/apply/first-year-students/)
- Portfolios/links: JSON Resume `basics.url` and `profiles[]`, and project `url` fields; schema.org `url`, `sameAs`, and `image` provide identity/profile links — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json); [schema.org/Person](https://schema.org/Person)
- Writing samples/essays: Common App personal essay and college-specific short answers/writing supplements are free-text documents, not structured facts — [Angela Media Common App guide](https://angelamedia.com/en/education/college-admissions/common-app-how-to/) (secondary)

### Inferences
- Model job-application questions as canonical "question intents" (e.g., `job.work_authorization`, `job.sponsorship.required`, `job.comp.expectation`, `job.start_availability`, `eeo.race`, `eeo.gender`, `eeo.veteran_status`, `eeo.disability_status`, `job.referral_source`) with per-ATS phrasing variants, rather than as one flat field per label.
- Store EEO/veteran/disability answers with the taxonomy version and jurisdiction; option text changes (CC-305 2023, SPD 15 2024) make unversioned enums unsafe.
- Distinguish "unknown" from "prefer not to answer" for every voluntary question; never infer a demographic answer.
- For admissions, model test scores as structured records (test type, date, subscores, self-reported vs official) and recommenders as person records with relationship type and per-college assignments; essays are documents with metadata, not facts.
- Referral source, sponsorship, and salary wording are ATS-specific; keep them as answer-bank variants, not canonical person facts.

### Gaps
- No public machine-readable schema exists for Common App or major ATS application forms; character limits above come from a secondary guide and may drift.
- No authoritative public field dictionary was found for work authorization, sponsorship, salary expectation, availability, or referral-source questions.
- EEO-1's 2026 rescission and SPD 15 adoption timelines were only available via a secondary legal source; verify with EEOC/OMB before encoding.
- Graduate admissions (SOP, GRE/GMAT, letters) were not researched separately; patterns are inferred from undergraduate admissions.

## 3. Context Store Design: Taxonomy, Documents vs Facts, Answer Bank, Preferences, Provenance, Versioning, Conflicts, Sensitive Data

### Takeaway
Separate the store into (a) typed, provenance-bearing canonical facts, (b) opaque documents with extracted text, and (c) an answer bank keyed by question intent with variants and taxonomy versions. Treat preferences as typed constraints, keep sensitive classes in a separately encrypted partition, and make every assertion auditable rather than overwriting silently.

### Cited Findings

**Memory/fact modeling precedents**
- Mem0 extracts durable facts from unstructured input, deduplicates them, and stores them across a SQL source-of-truth store, a vector store, and an entity store; its automatic path is additive — when a fact changes, both versions are kept with temporal context, and explicit update/delete is required to correct or remove — [Mem0: How it works](https://docs.mem0.ai/core-concepts/how-it-works)
- Mem0's research pipeline selects ADD, UPDATE, DELETE, or NOOP per candidate fact by comparing against existing memories, and its graph variant stores entities as nodes and relationships as labeled triplets — [Mem0 paper (arXiv 2504.19413)](https://arxiv.org/html/2504.19413)
- Mem0 retrieval fuses semantic (vector), keyword (BM25), entity, and temporal signals, scoped by `user_id`/`agent_id`/`run_id` — a useful reference for hybrid retrieval over a career corpus — [Mem0: How it works](https://docs.mem0.ai/core-concepts/how-it-works)

**Provenance**
- W3C PROV-O defines the interoperable provenance vocabulary: `Entity`, `Activity`, `Agent`, with relations such as `wasDerivedFrom`, `wasGeneratedBy`, `wasAttributedTo`, and `used` — suitable for modeling fact sources and derivation chains — [W3C PROV-O](https://www.w3.org/TR/prov-o/)

**Versioning and dates**
- JSON Resume has document-level `meta.version` (semver) and `lastModified`, and supports partial dates (`YYYY`, `YYYY-MM`) — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json)
- Reactive Resume has no top-level version field and relies on schema-URL validation plus normalization of legacy documents — a cautionary example for long-lived user data — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema)
- LER-RS/TCP uses verifiable credentials (VC 2.0 in 4.6) for tamper-evident, selectively disclosable snapshots — [HR Open Standards](https://www.hropenstandards.org/standards); [OPDM standards landscape](https://docs.opdm.org/model/standards/)

**Sensitive-data handling**
- EEO-1 guidance requires race/ethnicity records to be kept separately from basic personnel files and away from personnel decision-makers — [2024 EEO-1 Instruction Booklet](https://www.reginfo.gov/public/do/DownloadDocument?objectID=156685301)
- CC-305 states disability responses are confidential and "No one who makes hiring decisions will see it" — [OFCCP CC-305](https://www.dol.gov/sites/dolgov/files/ofccp/regs/compliance/sec503/self_id_forms/503self-idform-04262023.pdf)
- OPDM's TCP export intentionally never writes birth date, gender, ethnicity, citizenship, or military status — [OPDM standards landscape](https://docs.opdm.org/model/standards/)
- SQLCipher provides page-level AES-256 encryption of SQLite databases, with key derivation and tamper detection — usable for at-rest encryption of a local store — [SQLCipher design](https://www.zetetic.net/sqlcipher/design/)
- Jazz v2 supports encrypted columns so sensitive fields can be hidden from the sync server — [Syncular: durable offline writes](https://syncular.dev/blog/offline-first-writes/)

**Conflict resolution precedents**
- PowerSync's documented default is per-field last-write-wins by server arrival order, customizable in the backend, with causal+ consistency via checkpoints — [MechCrate sync-engine survey](https://mechcrate.dev/docs/corpus/architecture/local-first-sync-engines-crdts-in-practice/); [Syncular](https://syncular.dev/blog/offline-first-writes/)
- Mem0 keeps contradictory facts as versions rather than silently rewriting, enabling temporal reasoning — [Mem0: How it works](https://docs.mem0.ai/core-concepts/how-it-works)

### Inferences
- Recommended taxonomy (six partitions):
  1. **Person core** — names (legal/preferred), contact points, addresses, languages, citizenship/work authorization, optional demographics. Maps to schema.org Person + autocomplete tokens.
  2. **Career facts** — work history, education, skills, certifications, projects, awards, publications, volunteer. Maps to JSON Resume/HR Open.
  3. **Domain answers** — job-application intents, admissions intents, future domain packs.
  4. **Preferences/constraints** — location allow/deny lists, remote/hybrid policy, compensation floor and currency, excluded companies/roles, availability, relocation.
  5. **Documents** — resume variants, cover letters, transcripts, essays, writing samples, portfolio artifacts; each with type, target role/domain, version, source, format, extracted text, and linked facts.
  6. **Provenance/sources** — connector, import batch, user edit, extraction method, timestamps, confidence.
- Model facts as append-only assertions: `(entity_id, field_id, value, source_id, method, confidence, valid_from, superseded_by, sensitivity_class)`, with a materialized current-value view. This gives auditability, undo, and conflict evidence without requiring full event sourcing on day one.
- Keep documents immutable and content-addressed; extract facts from them into assertions with `wasDerivedFrom` links. Never make a resume document the sole source of truth for a fact.
- Answer bank record shape: `intent_id`, `question_variants[]` (label regexes, name/id patterns, autocomplete tokens, option signatures), `value_type` (scalar/enum/date/money-range/document-ref), `answer`, `option_mapping`, `taxonomy_version`, `jurisdiction`, `sensitivity_class`, `confidence`, `last_confirmed_at`, `expires_at`, `allowed_domains[]`.
- For selects/radios, store the canonical value separately from the site-specific option label; otherwise an ATS wording change breaks the answer.
- Preferences should be constraints, not prose: `locations.allow[]`, `work_mode`, `comp.min {amount, currency, period}`, `companies.exclude[]`, `roles.exclude[]`, `start_date`. Use them to filter and to derive answers (e.g., salary expectation), with per-application overrides.
- Conflict policy: user-confirmed edit > newer official document > parsed import > LLM inference; within equal trust, most recent confirmation wins. When two high-trust sources disagree (e.g., two addresses), keep both and require user resolution rather than LWW.
- Sensitivity classes (minimum): `public_profile`, `contact`, `career`, `compensation`, `work_authorization`, `demographic_eeo`, `disability`, `veteran`, `government_id`, `date_of_birth`. EEO/disability/veteran get their own encryption keys and are excluded from embeddings, logs, and default LLM prompts.
- Never auto-fill demographic/disability/veteran answers without an explicit per-application confirmation; default the answer to "prefer not to answer" when unset.

### Gaps
- No standard schema exists for an answer bank, question-intent taxonomy, or confidence values; PROV-O is generic provenance, not form-answer provenance.
- No research found on how users expect "prefer not to answer" vs "unknown" to behave across ATS forms.
- Conflict-resolution policy for multi-source personal data is a design choice, not an established standard.

## 4. Extensibility: Domain Packs, Canonical Vocabulary, Connectors, Retrieval, Profile Graph

### Takeaway
Use JSON Schema 2020-12 domain packs with Zod/TypeBox as the TypeScript runtime layer, a namespaced canonical field vocabulary with per-domain mappings, and a connector plugin contract that emits observations rather than mutating facts. Prefer deterministic structured retrieval for facts/answers; use hybrid RAG only for narrative selection and semantic search over the career corpus.

### Cited Findings

**Schema tooling**
- JSON Schema 2020-12 is the current specification dialect; it supports `$defs`, `unevaluatedProperties`, and vocabularies for extensible validation — [JSON Schema 2020-12](https://json-schema.org/draft/2020-12)
- Zod is a TypeScript-first schema declaration library with static type inference; TypeBox builds JSON Schema-compatible types — [Zod](https://zod.dev); [TypeBox](https://github.com/sinclairzx81/typebox)
- Reactive Resume compiles Zod schemas into a draft 2020-12 JSON Schema published at `/schema.json`, and uses the same schema for API validation, import/export, and external integrations — a working precedent for one source of truth generating both runtime and interchange schemas — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema); [DeepWiki schema architecture](https://deepwiki.com/reactive-resume/reactive-resume/5.1-resume-schema-and-data-contracts)
- HR Open schemas provide extensible `UserArea` fields for vendor-specific extensions while keeping strongly typed core entities — a precedent for core-plus-extension design — [schema.hropenstandards.org](https://schema.hropenstandards.org/)
- Europass ELM layers ontology -> application profiles -> national/sectoral extensions, another core-plus-profile precedent — [Europass ELM Browser](https://europa.eu/europass/elm-browser/index.html)

**Canonical vocabulary and mappings**
- The HTML autocomplete token list is the only browser-standard field vocabulary and is explicitly grouped (`section-*`, `shipping`/`billing`) — use it as the mapping target for contact/identity fields — [MDN autocomplete](https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/autocomplete)
- JSON Resume, schema.org, and HR Open each use different paths/properties for the same concepts (e.g., `basics.email` vs `email` vs `communication.email`), so a canonical ID layer plus per-schema JSON Pointer mappings is required — [JSON Resume schema.json](https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json); [schema.org/Person](https://schema.org/Person); [schema.hropenstandards.org](https://schema.hropenstandards.org/)

**Connectors and source ingestion**
- LinkedIn export parsing requires tolerating undocumented file names, column aliases, preamble rows, BOMs, and optional files — a realistic template for connector robustness — [job-application-agent archive reader](https://github.com/jbaptisteall/job-application-agent/blob/main/src/job_application_agent/archive.py); [Tap for Network field reference](https://tapfornetwork.com/linkedin-data-export/field-by-field)
- Mem0's ingestion pipeline (extract facts, deduplicate by hash/semantics, embed, extract entities) is a reference for turning connector output into memory candidates — [Mem0: How it works](https://docs.mem0.ai/core-concepts/how-it-works)
- Mem0's graph memory links memories through shared extracted entities (people, places, organizations, concepts) and boosts retrieval by entity match; it deliberately does not assign typed relationship labels — [Mem0 Graph Memory](https://docs.mem0.ai/platform/features/graph-memory)
- Mem0's research graph variant does use typed triplets `(subject, relation, object)` with entity types and temporal metadata, showing both schema-free and typed graph options — [Mem0 paper](https://arxiv.org/html/2504.19413)

**Retrieval**
- Mem0 fuses semantic, keyword, entity, and temporal signals at search time and scopes results by user/agent/run IDs — [Mem0: How it works](https://docs.mem0.ai/core-concepts/how-it-works)
- Reactive Resume's schema distinguishes structured sections/items from HTML rich-text fields, reinforcing the split between structured retrieval and narrative retrieval — [Reactive Resume schema guide](https://docs.rxresu.me/guides/json-resume-schema)

### Inferences
- Domain pack manifest: `{ domain_id, version, json_schema, field_mappings[], question_intents[], option_taxonomies[], validators, sensitivity_map, ui_hints, migrations[] }`. Jobs and admissions are packs; future form types (rental, visa, benefits, medical intake) reuse the same contract.
- Canonical field IDs should be namespaced and stable: `person.name.given`, `person.contact.email`, `job.work_authorization`, `job.comp.expectation`, `admissions.test.sat.total`, `admissions.activity[].description`. Each mapping row: canonical ID -> external schema + JSON Pointer + autocomplete token (if any) + transform.
- Use RFC 6901 JSON Pointer for paths inside JSON documents and JSON-LD/`sameAs` for graph identity links — [RFC 6901](https://www.rfc-editor.org/rfc/rfc6901)
- Connector contract: `authenticate()`, `listSources()`, `fetch(cursor)`, `normalize(raw) -> Observation[]`, `provenance()`, `rateLimit()`. Observations are immutable inputs; a reconciliation layer merges them into facts. Connectors never write canonical facts directly.
- Source connectors to plan: Google Drive (files), LinkedIn CSV ZIP, Notion API, email (Gmail/IMAP attachments), local files (PDF/DOCX), ATS exports. Each needs a trust level and a scope/permission model.
- Retrieval ladder for a form field:
  1. Exact canonical intent match via autocomplete token/name/label patterns -> answer bank/fact lookup.
  2. Enum/option matching for selects (normalize labels, map to canonical options).
  3. Fuzzy/embedding match over question variants -> candidate intents, then answer lookup.
  4. LLM extraction/synthesis constrained to canonical IDs for free-text questions (cover letter, "why this role"), grounded in documents with citations.
- RAG/embeddings are for narrative selection (which achievement bullet, which resume variant, which essay paragraph) and semantic search; facts and EEO answers must come from structured lookup, not generation.
- Profile graph: keep it derived and rebuildable. Nodes: Person, Organization, Role, Institution, Credential, Skill, Document, Fact. Typed edges (`worked_at`, `studied_at`, `has_skill`, `derived_from`) enable multi-hop retrieval and provenance chains; Mem0's co-occurrence graph is the lightweight alternative if typed edges are too costly.
- Memory-product relevance: Mem0's extraction/dedupe/hybrid-retrieval patterns are directly applicable; recording-first products (Rewind/Limitless) are not, because form filling needs typed facts and answers, not raw recall. (Not researched in depth.)

### Gaps
- No standard domain-pack format or connector interface exists; the manifest above is a design proposal.
- No public benchmark or dataset of form-field descriptors/labels was found for evaluating field classification.
- Typed vs co-occurrence profile graphs: no comparative evidence found for form-filling workloads.

## 5. Storage, Sync, Encryption, Migrations, and Extension Query APIs

### Takeaway
A local-first SQLite store with server-authoritative sync is the pragmatic fit: full read-write sync with per-field conflict handling (PowerSync-style) for multi-device offline use, or read-path replication (Electric-style) if the companion app owns all writes. Encrypt sensitive classes client-side before sync, use forward-only schema migrations plus versioned domain packs, and expose a narrow field-resolution API to the extension that returns ranked candidates with confidence, provenance, and sensitivity flags.

### Cited Findings

**Local-first sync engines (2026 status)**
- ElectricSQL is a read-path-only sync engine: it replicates Postgres table shapes to clients; writes go through the application's own API, and conflict handling is the application's responsibility; it was stable at 1.7.x/1.8.x in 2026 and is Apache 2.0 — [Kryptonforge comparison](https://kryptonforge.in/blog/local-first-sync-engines-electricsql-powersync-zero-2026); [MechCrate survey](https://mechcrate.dev/docs/corpus/architecture/local-first-sync-engines-crdts-in-practice/)
- PowerSync provides full read-write sync into client SQLite, with a durable upload queue (`ps_crud`) drained by an application-supplied `uploadData()`, bucket/checkpoint downloads, and causal+ consistency; its documented default conflict rule is per-field last-write-wins by server arrival order, customizable in the backend — [Syncular](https://syncular.dev/blog/offline-first-writes/); [MechCrate survey](https://mechcrate.dev/docs/corpus/architecture/local-first-sync-engines-crdts-in-practice/)
- PowerSync supports Postgres and MongoDB (GA) plus MySQL and SQL Server (beta), with native SDKs for React Native, Flutter, Kotlin, Swift, and web; self-hosted core is FSL (source-available), client SDKs Apache-2.0 — [Kryptonforge comparison](https://kryptonforge.in/blog/local-first-sync-engines-electricsql-powersync-zero-2026); [MechCrate survey](https://mechcrate.dev/docs/corpus/architecture/local-first-sync-engines-crdts-in-practice/)
- Zero (Rocicorp) reached GA in March 2026; it syncs live ZQL query results from a Postgres replica, runs optimistic client mutators that re-run authoritatively on the server, and explicitly rejects offline writes while allowing offline reads; it is Postgres-only, TypeScript-only, Apache 2.0 — [Syncular](https://syncular.dev/blog/offline-first-writes/); [MechCrate survey](https://mechcrate.dev/docs/corpus/architecture/local-first-sync-engines-crdts-in-practice/)
- Jazz v2 (public alpha since April 2026) integrates database, sync, permissions, and schema evolution; it stores row-version histories (per-field LWW, concurrent edits to different fields survive, losing versions retained), supports encrypted columns, and uses schema lenses so clients on different schema versions can exchange data — [Syncular](https://syncular.dev/blog/offline-first-writes/)
- Replicache is in maintenance mode with users directed to Zero; Electric, PowerSync, and Zero are row-sync engines, not CRDTs for arbitrary concurrent document edits — CRDTs (Automerge, Yjs, Loro) remain the tool for collaborative document merging — [MechCrate survey](https://mechcrate.dev/docs/corpus/architecture/local-first-sync-engines-crdts-in-practice/); [Kryptonforge comparison](https://kryptonforge.in/blog/local-first-sync-engines-electricsql-powersync-zero-2026)
- PowerSync's local SQLite store supports SQL queries; Zero's local store is the union of active/cached query results with TTLs; Jazz's browser replica lives in IndexedDB under a SharedWorker — [Syncular](https://syncular.dev/blog/offline-first-writes/)

**Encryption and storage**
- SQLCipher encrypts SQLite at the page level with AES-256, deriving keys and providing tamper detection — [SQLCipher design](https://www.zetetic.net/sqlcipher/design/)
- Jazz v2 encrypted columns let sensitive fields remain hidden from the sync server — [Syncular](https://syncular.dev/blog/offline-first-writes/)
- Chrome extensions have `chrome.storage.local`/`sync` APIs with quotas; local storage is not designed as an encrypted secret vault — [Chrome storage API](https://developer.chrome.com/docs/extensions/reference/api/storage)
- Chrome extensions can communicate with a native companion app via native messaging — [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)

**Migrations and schema evolution**
- Reactive Resume normalizes legacy documents at parse time and rejects renderer-unsafe configurations before persistence — a precedent for runtime coercion plus validation — [DeepWiki schema architecture](https://deepwiki.com/reactive-resume/reactive-resume/5.1-resume-schema-and-data-contracts)
- Jazz schema lenses translate rows across schema versions so mixed-version clients keep exchanging data — [Syncular](https://syncular.dev/blog/offline-first-writes/)
- HR Open uses versioned releases (4.4, 4.5, 4.6 candidate) with explicit change notes and sample updates — [HR Open Standards](https://www.hropenstandards.org/standards)

**Extension/API mechanics**
- Native messaging and extension messaging are the supported ways for a content script to reach app-owned data without exposing the full profile to the page — [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- HTML autocomplete tokens plus label/name/type/options are the descriptor inputs a browser can reliably provide to a field resolver — [MDN autocomplete](https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/autocomplete)

### Inferences
- Recommended topology: the companion app owns a SQLite database (WASM/OPFS in web, native SQLite on desktop/mobile) with FTS5 for keyword search; the extension is a thin client that asks the app to resolve field descriptors and returns only the candidates needed for the current form. This keeps sensitive data out of `chrome.storage` and out of content scripts.
- Sync choice:
  - If the app must accept writes offline across web + mobile, PowerSync is the best-documented fit (SQLite, upload queue, per-field LWW, causal+ checkpoints); the app owns conflict policy and the rejected-write experience.
  - If all writes can go through the app's API and only reads need live replication, ElectricSQL is simpler.
  - Zero is attractive for web-only, connected, Linear-style UX but its offline-write rejection is a poor fit for a personal store edited on planes.
  - Jazz v2 is conceptually closest (row histories, encrypted columns, schema lenses) but alpha risk is high in 2026.
  - Do not use CRDTs for the relational store; use them only if collaborative document editing becomes a requirement.
- Field-resolution API (conceptual):
  - Input: `{ descriptor: { label, name, id, placeholder, ariaLabel, autocomplete, inputType, options[], sectionHeading, formAction, pageDomain }, context: { domainPackId, applicationId? } }`
  - Output: `{ candidates: [{ canonicalFieldId, value, displayValue, confidence, source, sensitivityClass, requiresConfirmation, optionMapping?, documentRef? }] }`
  - Batch endpoint per form; cache descriptor->intent mappings per domain/form signature; store user corrections as new question variants.
- Confidence scoring: exact autocomplete/name match + user-confirmed value = high; label synonym + enum match = medium; embedding/LLM match = low, requires review. Never auto-submit; fill only after user action.
- Sensitive-data flow: values for `demographic_eeo`, `disability`, `veteran`, `government_id`, `date_of_birth`, and `compensation` are encrypted client-side with per-class keys; the sync server stores ciphertext; the resolver returns a redacted candidate ("answer available, confirmation required") unless the user has enabled autofill for that class on that domain.
- Migrations: forward-only numbered SQLite migrations + versioned domain-pack JSON Schemas; additive fields preferred; renames use dual-write/backfill then deprecate; keep a canonical-field registry with deprecation metadata; gate clients by pack version and validate server-side.
- Facts vs event sourcing: start with an assertions table (append-only rows + current-view) rather than a full event-sourced system; add an event log only when multi-source reconciliation, undo, or audit requirements demand it. Documents are immutable versions, never overwritten.
- At-rest encryption: SQLCipher for the whole DB plus field-level envelope encryption for sensitive classes; master key in OS keychain (desktop) / platform keystore (mobile); never derive keys from a user password without a recovery path.

### Gaps
- Chrome MV3 service-worker lifetime and native-messaging host installation remain practical constraints; no standard cross-browser local database access from an extension was found.
- No standard protocol/API exists for form-field resolution or candidate ranking; the descriptor/candidate shape above is a design proposal.
- Cross-device key management and recovery for client-side encrypted fields were not researched.
- Performance of SQLite WASM/OPFS for large document corpora + embeddings was not evaluated.

### Consolidated Link Index
- JSON Resume schema: https://raw.githubusercontent.com/jsonresume/resume-schema/master/schema.json
- HR Open Standards: https://www.hropenstandards.org/standards ; https://schema.hropenstandards.org/ ; https://www.hropenstandards.org/ler-rs
- OPDM standards landscape (TCP/ELM comparison): https://docs.opdm.org/model/standards/
- schema.org Person: https://schema.org/Person
- Europass ELM Browser: https://europa.eu/europass/elm-browser/index.html
- Reactive Resume schema guide: https://docs.rxresu.me/guides/json-resume-schema ; schema: https://rxresu.me/schema.json ; repo: https://github.com/AmruthPillai/Reactive-Resume
- Reactive Resume schema architecture (secondary): https://deepwiki.com/reactive-resume/reactive-resume/5.1-resume-schema-and-data-contracts
- LinkedIn export observations: https://indieweb.org/LinkedIn ; https://tapfornetwork.com/linkedin-data-export/field-by-field ; https://github.com/jbaptisteall/job-application-agent/blob/main/src/job_application_agent/archive.py ; https://github.com/bfcarpio/linkedinto/blob/89885632/src/linkedinto/parser.py
- HTML autocomplete tokens: https://developer.mozilla.org/en-US/docs/Web/HTML/Attributes/autocomplete ; WCAG 1.3.5: https://www.w3.org/WAI/WCAG22/Understanding/identify-input-purpose.html
- EEO-1 instruction booklet (2024): https://www.reginfo.gov/public/do/DownloadDocument?objectID=156685301
- OFCCP CC-305 disability form: https://www.dol.gov/sites/dolgov/files/ofccp/regs/compliance/sec503/self_id_forms/503self-idform-04262023.pdf
- VEVRAA protected-veteran self-ID: https://www.dol.gov/agencies/ofccp/vevraa/self-id-form
- Common App first-year guide: https://www.commonapp.org/apply/first-year-students/ ; Testing guide: https://www.commonapp.org/static/d5fca99aebaebd5bee20bb26d2edc802/Resource_FY_Testing_ENG_2025.06.25_0.pdf
- Common App section/limit details (secondary): https://angelamedia.com/en/education/college-admissions/common-app-how-to/
- Mem0 docs: https://docs.mem0.ai/core-concepts/how-it-works ; graph memory: https://docs.mem0.ai/platform/features/graph-memory ; paper: https://arxiv.org/html/2504.19413
- W3C PROV-O: https://www.w3.org/TR/prov-o/
- JSON Schema 2020-12: https://json-schema.org/draft/2020-12 ; RFC 6901 JSON Pointer: https://www.rfc-editor.org/rfc/rfc6901
- Zod: https://zod.dev ; TypeBox: https://github.com/sinclairzx81/typebox
- Sync engines: https://syncular.dev/blog/offline-first-writes/ ; https://mechcrate.dev/docs/corpus/architecture/local-first-sync-engines-crdts-in-practice/ ; https://kryptonforge.in/blog/local-first-sync-engines-electricsql-powersync-zero-2026 ; official docs: https://electric-sql.com/docs , https://docs.powersync.com , https://zero.rocicorp.dev , https://jazz.tools
- SQLCipher: https://www.zetetic.net/sqlcipher/design/
- Chrome extension storage/messaging: https://developer.chrome.com/docs/extensions/reference/api/storage ; https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging
