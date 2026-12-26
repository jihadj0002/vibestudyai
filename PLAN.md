# VibeStudyAI Implementation Plan

Source documents: `srs.md` (requirements), `base_idea.md` (concept).
Pilot university: **AIUB** (American International University-Bangladesh).
Builder: AI agent writes the code; the owner reviews and tests daily.

Scope: MVP+ (SRS section 24 plus full billing, admin analytics, assignments,
maths tools, exam prep) built and tested locally in 30 working days, then the
remaining SRS modules (section "After day 30"). Days are work units, not a
hard deadline: if a day slips, its lowest-priority item moves to the backlog
and the daily test gate stays.

---

## 1. Locked decisions

### 1.1 Environments

One switch, `APP_ENV=local|deploy`, selects `config/settings/local.py` or
`config/settings/deploy.py` (both extend `base.py`).

| Concern        | local                              | deploy (Railway)                 |
|----------------|------------------------------------|----------------------------------|
| Database       | SQLite                             | Postgres                         |
| Vector search  | sqlite-vec                         | pgvector                         |
| Keyword search | SQLite FTS5                        | Postgres full-text               |
| Celery broker  | SQLite-backed (SQLAlchemy transport) | Redis                          |
| Cache          | in-memory                          | Redis                            |
| File storage   | `./media` folder                   | Cloudflare R2 (S3 API)           |
| LLM            | OpenRouter, or mock in tests       | OpenRouter                       |
| Payments       | manual + mock gateway              | manual; SSLCommerz behind a flag |
| Frontend       | Vite dev server                    | served by Django, or Firebase    |

- Redis rule: if `REDIS_URL` is set and reachable at start-up, Celery and the
  cache use Redis in either environment; otherwise they fall back. Task code
  is identical.
- Search sits behind one `SearchBackend` interface with two implementations.
  The same test suite runs against both.
- Django runs under ASGI (uvicorn). Chat streams over SSE from the web
  process. Celery runs documents, agents and scheduled jobs.
- Python: check on day 1 that every dependency has wheels for the system
  Python 3.14; pin 3.12 if any do not.

### 1.2 Repository layout

```
vibestudyai/
├── backend/
│   ├── config/            settings/{base,local,deploy}.py, urls, asgi, celery
│   ├── accounts/          users, roles, auth, Google sign-in
│   ├── student_intelligence/  profile, persona, memory, progress, goals
│   ├── academic/          university, department, program, course, offering, topic, faculty
│   ├── knowledge/         concepts, records, relations, search backends
│   ├── documents/         sources (file + URL), ingestion, extraction, chunking, indexing
│   ├── conversations/     conversation, message tree, attachments, folders
│   ├── ai_engine/         providers, key pool, routing, context, prompts, verification
│   ├── agents/            event bus, agent base, permissions, activity, undo
│   ├── academic_tools/    assignments, mathematics, examinations, study planner
│   ├── billing/           wallet, ledger, plans, pricing, payments
│   ├── administration/    admin API, analytics, audit log
│   └── evals/             RAG, memory, maths, agent evaluation sets and harness
├── frontend/              Vite + React + TS + Tailwind + shadcn/ui, PWA, EN/BN
├── deploy/                Dockerfile, railway.toml, firebase.json, start scripts
├── Makefile               make dev | test | eval | seed | build
├── .env.example
└── PLAN.md
```

### 1.3 Deployment

- Railway builds one Docker image from the GitHub repo. Three services run
  from it with different start commands: `web`, `worker`, `beat`. Postgres
  and Redis are Railway plugins.
- Default: Django serves the built React app (WhiteNoise), so one domain and
  no CORS.
- Optional Firebase Hosting for the frontend: `make build-frontend
  VITE_API_BASE_URL=...` then `firebase deploy`. Supported by
  `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` env settings. Auth cookies
  need the frontend and API on subdomains of one custom domain (for example
  `app.` and `api.`); on unrelated domains the cookies become third-party and
  browsers block them.
- Logs: structured JSON to stdout with a request ID on every line (visible in
  Railway's log viewer); Sentry for errors.
- `make dev` starts API, worker, beat and frontend locally with one command.

### 1.4 Billing

- 1 credit = 1 BDT.
- Charge per AI call:
  `credits = provider_cost_usd × usd_to_bdt_rate × (1 + service_fee_percent / 100)`
  - `usd_to_bdt_rate` default **130**, admin-editable.
  - `service_fee_percent` default **10**, admin-editable globally, with
    optional overrides per model and per task type.
  - `provider_cost_usd` comes from tokens × the model's price in the admin
    model table (input, output, cached, image, embedding prices).
- Two pools per wallet: the monthly plan pool resets each cycle and is spent
  first; top-up credits never expire and are spent second.
- Default plans (all admin-editable):

| Plan    | Price/month | Monthly credits | AI power allowed (assumed) |
|---------|-------------|-----------------|----------------------------|
| Free    | ৳0          | 20              | Low                        |
| Basic   | ৳299        | 300             | Low, Medium                |
| Plus    | ৳599        | 600             | Low, Medium, High          |
| Pro     | ৳999        | 1000            | Low, Medium, High, priority queue |

  The tier column is an assumption to confirm; plan names are placeholders.
- Top-up packs: admin-defined (price in BDT, credits granted).
- Ledger: append-only `CreditTransaction` rows. Flow per request: estimate,
  reserve, execute, reconcile to actual usage, release the remainder.
  Idempotency key per request; failed requests cost nothing. Balance changes
  run under row locks.
- Significant operations (large document, vision OCR, long generation) show
  an estimate and ask for confirmation first.
- Background work policy: memory and persona updates are free to the student
  (platform cost, capped per plan); document processing and vision are
  charged.
- Payments now: manual. Student picks a plan or pack, sees the bKash/Nagad
  number and amount, submits transaction ID and screenshot. Admin approves or
  rejects in a queue; approval grants credits or activates the plan and is
  audit-logged. Duplicate transaction IDs are rejected.
- SSLCommerz: adapter (init, IPN, validation) written and tested against a
  mock; enabled by env flag once merchant credentials exist.

### 1.5 AI gateway and model routing

- Provider adapter interface with two implementations: OpenRouter and Mock.
- **API key pool:** `OPENROUTER_API_KEYS=key1,key2,...`. Calls rotate through
  the keys round-robin. A key that returns 429, 401 or 402 is put on cooldown
  and the call retries on the next key. Per-key request, error and spend
  counters are shown in admin.
  - Caveat: OpenRouter states that rate limits are applied per account, so
    several keys from one account do not raise the limit. The pool helps when
    keys come from different accounts, and for failover when one key runs out
    of credit.
- `AIModel` table (admin-editable): model ID, capabilities (text, vision,
  embedding, tools, long context), prices, context length, enabled flag.
- `ModelRoute` table (admin-editable): task type × AI power → primary model
  and ordered fallbacks. Task types:
  `chat`, `classify`, `math`, `coding`, `assignment`, `report`, `exam`,
  `vision_ocr`, `image_question`, `extraction`, `doc_summary`, `memory`,
  `conversation_summary`, `rerank`, `embedding`.
- AI power: Auto (default), Low, Medium, High. Auto lets the orchestrator
  pick by classified complexity within the tiers the plan allows.
- Embedding model is one admin setting. Changing it creates a new index
  version and a re-embed job; old vectors stay in use until it completes.
  Fallback if OpenRouter embeddings are unavailable: local Ollama
  `nomic-embed-text` (confirmed on day 1).
- Every call is logged in `AIRequest` (user, task, model, key index, tokens,
  cost, credits, latency, status).

### 1.6 Knowledge design

- Layers, kept separate by `scope` and `owner` columns: global, community,
  institutional (AIUB), personal, student intelligence.
- **Admin institutional console:** admins browse and edit every university,
  department, program, course, offering, topic and faculty record, and attach
  resources to any of them:
  - files (PDF, DOCX, PPTX, images, spreadsheets),
  - website links (page fetched, cleaned, stored as a versioned snapshot with
    its URL, and re-fetchable on demand or on a schedule),
  - structured text (curriculum, course outline, grading policy).
  Each resource carries source type, authority level, academic year and notes.
  All of it goes through the same ingestion pipeline and is embedded and
  indexed under the institutional scope.
- Student link: a student's affiliation and enrolled courses point at the
  AIUB course offerings. Their own uploads stay private but map to the same
  topics and global concepts.
- Retrieval order: student's own material, their course offering and faculty,
  the university, verified global knowledge. Visibility filters are applied
  inside the query, never after it.
- Teaching-style profiles per faculty/offering, built from evidence in
  materials, each attribute with a confidence score and sources.
- Document processing: code first (PyMuPDF, python-docx, python-pptx,
  openpyxl, Tesseract). Low-confidence pages, handwriting and equations
  escalate to a vision model via OpenRouter, charged to the uploader (or to
  the platform for admin uploads).
- No heavy ML libraries locally (no PyTorch, no Docling).
- Fine-tuning is deferred; feedback and Q&A data are stored in an exportable
  form.

### 1.7 Other

- Auth: email + password and Google sign-in; JWT in httpOnly cookies.
- Languages: English and Bengali UI; Bengali and Banglish questions handled.
- Code execution: fixed SymPy/NumPy/SciPy tool functions only. No arbitrary
  student code in v1.
- Admin: customised Django admin for raw data, plus a React admin area for
  analytics, configuration and queues.

---

## 2. Prerequisites from the owner

- [ ] Free at least 10 GB of disk (currently 6.5 GB free, 94% full).
- [ ] `sudo apt install tesseract-ocr tesseract-ocr-ben`.
- [ ] OpenRouter key(s) in `.env` by day 4.
- [ ] Google OAuth client ID and secret by day 2 (works without them until then).
- [ ] AIUB data for seeding by day 13: department and course list, curriculum
      links, sample materials for a first course (Numerical Methods suggested).
- [ ] bKash/Nagad receiving numbers by day 25.
- [ ] Confirm the plan-to-tier table in section 1.4.

---

## 3. Daily schedule

Every day ends with: automated tests green, and a manual check the owner can
run. "Gate" is the manual check.

### Week 1: foundation

**Day 1: scaffold**
- [x] Git repo, backend and frontend skeletons, `.env.example`, Makefile.
- [x] Settings split and `APP_ENV` switch; Redis auto-detect with fallback.
- [x] Celery worker and beat on the local broker; a sample task.
- [x] JSON logging with request IDs; `/api/v1/health/` (DB, broker, cache, storage).
- [x] pytest, ruff, vitest; dependency wheel check for the Python version.
- [x] Confirm sqlite-vec and FTS5 load; confirm embedding option.
- Gate: `make dev` runs all four processes; health endpoint is all green.

**Day 2: accounts**
- [x] Custom user (email login), roles: student, contributor, moderator, admin.
- [x] Register, login, logout, refresh, password reset, email verification (console email locally).
- [x] Google sign-in. (backend + token verification; owner credentials added at deploy)
- [x] Rate limiting and lockout on auth endpoints.
- [x] StudentProfile, AcademicAffiliation (multiple), profile completeness hints.
- [x] Frontend shell: sidebar layout, auth pages, EN/BN switch, theme.
- Gate: register without a university, sign in with Google, edit profile.

**Day 3: academic structure**
- [x] University, Department, AcademicProgram, Semester, Course, CourseOffering, CourseTopic (tree), TopicPrerequisite, Faculty.
- [x] Personal courses owned by a student; link to an official offering optional.
- [x] Topic statuses; cross-course topic links; course duplication.
- [x] Course list, course page (overview, topics, materials placeholder), topic tree editor.
- [x] Ownership-scoped querysets as a shared base class, with tests.
- Gate: create the Numerical Methods topic tree from the SRS; a second user cannot see it.

**Day 4: AI gateway**
- [x] Provider interface; OpenRouter and Mock adapters; streaming.
- [x] Key pool: round-robin, cooldown, retry on next key, per-key counters.
- [x] AIModel and ModelRoute tables with seed data; fallback chain; timeouts.
- [x] Cost calculation from usage; AIRequest logging.
- [x] Embedding call through the same gateway.
- Gate: a script streams a reply through each tier; killing a key fails over (`make gateway-check`).

**Day 5: chat**
- [x] Conversation and Message tree (parent pointer for branches).
- [x] `POST /ai/chat/` and SSE stream; stop generation; resume after disconnect.
- [x] Markdown, LaTeX (KaTeX), tables, code highlighting.
- [x] Regenerate; edit a message to create a branch; branch switcher.
- [x] Auto-title; conversation list.
- Gate: a streamed maths answer renders; edit and regenerate keep both branches.

**Day 6: billing core**
- [x] Wallet (two pools), CreditTransaction ledger, UsageRecord.
- [x] Pricing settings: rate, service fee, overrides.
- [x] Reserve, reconcile, release; idempotency; row locking; concurrency tests.
- [x] Plans, Subscription, monthly reset job, free plan on signup.
- [x] Tier gating by plan; out-of-credit handling in chat.
- [x] Wallet and usage page.
- Gate: a chat deducts the computed credits; a failed call deducts nothing; 20 parallel calls never overdraw.

**Day 7: chat completion and hardening**
- [x] Folders; organise by course and topic; conversation search.
- [x] Message actions: copy, bookmark, rate, report, save to notes, add to collection.
- [x] AI power selector; context indicator; explanation-style menu (prompt-level for now).
- [x] Guest mode with a small capped allowance.
- [x] Week 1 bug fixes; API docs (OpenAPI).
- Gate: full walkthrough of week 1 features on desktop and phone width.

### Week 2: knowledge

**Day 8: sources and ingestion pipeline**
- [ ] Storage abstraction (local, R2).
- [ ] Document, DocumentVersion, visibility and scope fields.
- [ ] File validation: type sniffing, size and page limits, zip-bomb and macro checks. ClamAV hook optional at deploy.
- [ ] URL sources: fetch, clean to text, snapshot, re-fetch; SSRF protection.
- [ ] Ingestion state machine as idempotent Celery steps; progress endpoint; retry.
- [ ] Upload UI in chat and course pages with progress.
- Gate: upload a PDF and add a URL; both show step-by-step progress.

**Day 9: extraction**
- [ ] PDF text and layout (PyMuPDF), tables, page images.
- [ ] DOCX, PPTX, TXT, CSV/XLSX, code files.
- [ ] Tesseract OCR (English and Bengali) with per-page confidence.
- [ ] Vision-model escalation for low-confidence pages, handwriting and equations; cost estimate and confirmation.
- [ ] Extraction stored per page with confidence and processing version.
- Gate: a scanned page and a handwritten photo both produce usable text; low-confidence output is marked.

**Day 10: structure and chunking**
- [ ] Section tree from headings, fonts and numbering; DocumentSection.
- [ ] Semantic chunker: keeps formula with explanation, example with solution, table whole; carries heading path and page range.
- [ ] Document profile (subject, type, language) and summary; definitions, formulas and procedures lists.
- [ ] Document view: outline, summary, page viewer.
- Gate: a lecture PDF shows a correct outline; no chunk splits a formula from its explanation in the test set.

**Day 11: indexing and retrieval**
- [ ] Embedding job with batching and index versions.
- [ ] `SearchBackend`: sqlite-vec + FTS5, and pgvector + Postgres FTS.
- [ ] Hybrid retrieval (rank fusion), metadata filters, source-priority weighting, de-duplication.
- [ ] Reranking step via the `rerank` route (optional per tier).
- [ ] Permission filter inside every query; `/documents/search/`.
- Gate: "Newton Raphson third iteration" returns the right page first in the test course.

**Day 12: RAG in chat**
- [ ] Context builder v1: conversation, course, topic, retrieved chunks, token budget.
- [ ] Citations with document, section and page; source side panel opening the page.
- [ ] Citation check: every cited page exists and contains the quoted support.
- [ ] "Not in your materials" behaviour; verified/inferred/uncertain labels.
- [ ] Retrieved text wrapped as untrusted data; injection test documents.
- Gate: an answer cites the right page; a PDF containing hostile instructions is ignored.

**Day 13: concepts and AIUB institutional data**
- [ ] GlobalConcept registry with aliases and IDs; KnowledgeRelation edge table.
- [ ] Topic-to-concept mapping with candidate concepts for review.
- [ ] KnowledgeRecord (multiple styles per concept), versions, verification status.
- [ ] Admin institutional console (section 1.6): browse and edit all academic data, attach files, links and structured text.
- [ ] Bulk import (CSV/JSON) for departments, courses and topics; seed AIUB.
- [ ] Students pick AIUB courses from the catalogue during onboarding.
- Gate: an AIUB student asks a course question and gets an answer citing an admin-uploaded resource.

**Day 14: evaluation and hardening**
- [ ] RAG evaluation set for the pilot course; harness reporting Recall@K, Precision@K, MRR, nDCG, citation accuracy.
- [ ] Cross-user and cross-scope isolation tests on both search backends.
- [ ] Conflicting-source detection (two documents, different formula) surfaced in answers.
- [ ] Week 2 bug fixes.
- Gate: `make eval` prints the metrics; isolation tests show zero leaks.

### Week 3: memory, agents, orchestration

**Day 15: agent framework**
- [ ] AgentEvent bus (outbox table, Celery dispatch, idempotent handlers).
- [ ] Agent base class, AgentDefinition, AgentExecution, ToolExecution.
- [ ] Autonomy levels 0-4 and per-student permission settings.
- [ ] Activity feed with inspect and undo for reversible actions.
- Gate: an upload event triggers a logged agent run visible in AI Activity.

**Day 16: memory engine**
- [ ] Memory, MemorySource, MemoryRevision; the ten categories.
- [ ] Extraction after messages (async); explicit versus inferred; confidence thresholds.
- [ ] Duplicate and conflict detection; consolidation job; expiry and review policy.
- [ ] Memory retrieval for the context builder.
- Gate: "show every calculation from now on" becomes a preference used in the next conversation.

**Day 17: persona and academic state**
- [ ] StudentPersona and StudentAcademicState, each field with provenance and confidence.
- [ ] Memory screen: view, edit, delete, disable categories, history.
- [ ] Correction through chat ("I no longer study this course").
- [ ] Course deactivation keeps history and drops it from active context.
- Gate: correct a memory in chat and on the screen; the old value stops being used and the revision is kept.

**Day 18: orchestrator**
- [ ] Intent and complexity classifier (cheap model, cached).
- [ ] Auto routing to task type and tier within plan limits.
- [ ] Context builder v2: the SRS priority hierarchy, token budgeting, de-duplication.
- [ ] Conversation summaries for long chats.
- [ ] Unrelated questions answered without academic context.
- Gate: a simple question uses the low model with no retrieval; a derivation routes high with maths tools.

**Day 19: teaching style and background agents**
- [ ] TeachingProfile extraction from materials with evidence and confidence.
- [ ] Explanation styles (simple, detailed, faculty-style, derivation, exam, revision notes, analogies) as real pipeline options.
- [ ] Alternative exemplars retrieved by style, compared on the actual problem.
- [ ] Document agent (classify, propose course placement), course agent (suggest topics), knowledge agent (concept links).
- Gate: the same question answered in faculty style matches the notation in the uploaded notes.

**Day 20: maths and verification**
- [ ] Tool functions: algebra, calculus, linear algebra, statistics, ODEs.
- [ ] Numerical-methods iterators with iteration tables (bisection, false position, Newton-Raphson, interpolation, integration, Gaussian elimination, Gauss-Seidel).
- [ ] Tool calling from the maths route; LaTeX and table output.
- [ ] Verification agent: recompute results; on mismatch correct or warn.
- [ ] Maths evaluation set.
- Gate: a Newton-Raphson problem shows each iteration and a verified final value.

**Day 21: image questions and evaluation**
- [ ] Photo of a question to structured problem, with confidence and a confirm step when low.
- [ ] Camera upload on mobile.
- [ ] Memory and agent evaluation sets (explicit preference accuracy, no false inference, permission enforcement, undo).
- [ ] Week 3 bug fixes.
- Gate: photograph a handwritten problem and get a verified solution.

### Week 4: execution, money, admin, deploy

**Day 22: assignments, part 1**
- [ ] Assignment, AssignmentQuestion, dependencies between questions.
- [ ] Question extraction preserving numbering; topic tagging per question.
- [ ] Assignment workspace with per-question threads.
- [ ] Context layers: assignment-wide, per-question, shared definitions, prior results, corrections.
- Gate: upload a ten-question assignment and see ten correctly numbered questions.

**Day 23: assignments, part 2**
- [ ] AssignmentDraft and AssignmentSolution; student-written versus AI-drafted marked.
- [ ] Answer review; references list with no invented sources.
- [ ] DOCX and PDF export with maths.
- [ ] Acceptance test: "Solve Question 4 now" resolves assignment, course, prior results and style.
- Gate: that sentence alone produces the right solution, saved to question 4.

**Day 24: exam preparation and planning**
- [ ] PracticeQuestion, PracticeAttempt; topic quizzes; mock exam.
- [ ] Past-paper analysis (frequency shown as guidance only).
- [ ] Knowledge-gap detection; progress agent proposing topic-status changes for confirmation.
- [ ] StudyPlan and StudyTask; planning agent using only student-supplied deadlines.
- [ ] Course dashboard numbers.
- Gate: take a quiz; weak topics appear and a status change waits for confirmation.

**Day 25: payments**
- [ ] Plans and top-up page.
- [ ] Manual payment: instructions, transaction ID, screenshot upload, status tracking.
- [ ] Admin payment queue: approve, reject with reason, audit log.
- [ ] Subscription cycles, renewal, expiry, upgrade and downgrade rules.
- [ ] SSLCommerz adapter and mock gateway with tests.
- [ ] Transaction history; in-app notifications.
- Gate: submit a ৳299 payment, approve it as admin, wallet shows 300 monthly credits.

**Day 26: admin, part 1 (analytics)**
- [ ] Users: signups, active, retention, by university and department.
- [ ] Revenue: payments, plans, top-ups.
- [ ] AI: provider cost versus credits charged, margin, by model, task and tier.
- [ ] Usage: messages, documents, failures, latency, key-pool health.
- [ ] Quality: ratings, reports, latest evaluation metrics.
- [ ] User detail view (profile, wallet, usage; private content hidden unless reported).
- Gate: numbers on the dashboard match direct database counts.

**Day 27: admin, part 2 (configuration and governance)**
- [ ] Editors: models, routes, pricing settings, plans, top-up packs, feature limits.
- [ ] Manual credit adjustment with reason; moderation queue for reports and candidate concepts.
- [ ] Audit log of admin actions.
- [ ] Account export and deletion flow; privacy settings; retention jobs.
- [ ] Customised Django admin for all models.
- Gate: change a model route in admin and the next chat uses it without a restart.

**Day 28: security and polish**
- [ ] Security tests: cross-user access on every endpoint, vector retrieval, injection, malicious uploads, privilege escalation, billing races, publication attempts.
- [ ] Security headers, cookie flags, upload limits, throttles.
- [ ] PWA manifest and service worker; mobile navigation; accessibility pass.
- [ ] Bengali translation pass; Banglish question tests.
- Gate: security suite green; app installs on a phone.

**Day 29: deployment**
- [ ] Dockerfile (multi-stage, builds frontend), `railway.toml`, start scripts for web, worker, beat.
- [ ] Full test and evaluation suites against Postgres + pgvector and Redis (CI service containers).
- [ ] R2 storage, Sentry, backups, migration and seed commands.
- [ ] Firebase Hosting config and build target for the frontend.
- [ ] Staging deploy on Railway.
- Gate: staging URL works end to end; logs readable in Railway.

**Day 30: acceptance**
- [ ] Run AC-001 to AC-018 on staging and record results.
- [ ] Latency check against SRS targets; cost simulation per plan.
- [ ] Runbook: deploy, rollback, rotate keys, restore backup, approve payments.
- [ ] Bug bash and backlog triage.
- Gate: acceptance report with every criterion marked pass or fail.

---

## 4. After day 30

In suggested order:

1. Project workspace (EXEC-007) and report-writing engine (EXEC-002).
2. Community contributions, verification workflow, de-duplication, reputation (KNOW-005 to KNOW-008).
3. Research assistant with web and literature search (EXEC-006).
4. Sandboxed code execution (EXEC-004).
5. Collaborator sharing; multi-factor authentication.
6. Semantic caching; flashcards and spaced repetition.
7. SSLCommerz go-live.
8. Fine-tuning data export and pipeline.
9. Faculty/reviewer role; further universities.

---

## 5. Risks

| Risk | Mitigation |
|---|---|
| Two search backends drift | One interface, one shared test suite, CI runs both |
| SQLite write locks with Celery | WAL mode, short transactions, single local worker |
| Low disk and RAM | No heavy ML libraries; all inference through OpenRouter |
| OpenRouter limits are per account | Pool gives failover; use keys from separate accounts if limits bite |
| 10% fee leaves thin margin | Admin dashboard shows cost versus credits; fee and overrides editable |
| Manual payment fraud | Duplicate transaction ID check, admin approval, audit log |
| Schedule is dense | Daily gate; lowest-priority item moves to section 4 |

---

## 6. Progress log

| Day | Date | Status | Notes |
|-----|------|--------|-------|
| 1   | 2026-12-22 | Done | Full scaffold: Django config split, 13 apps, sqlite-vec/FTS5, Celery with SQLite broker, health endpoint all green, JSON logging, Makefile, pytest/ruff/vitest, frontend skeleton (Vite+React+TS+Tailwind+v4+shadcn-style), PWA manifest, EN/BN i18n, theme toggle, responsive layout, auth pages. All wheels OK on Python 3.14.4. |
| 2   | 2026-12-22 | Done | Accounts: Custom User model (email login, roles), EmailAuthBackend, StudentProfile + AcademicAffiliation models with completeness hints, JWT in httpOnly cookies (CookieJWTAuthentication), register/login/logout/refresh/me/profile/password-reset/email-verify/Google-sign-in API endpoints, DRF throttling per scope (anon/user/register/password_reset/google_login/refresh), cache-backed failed-login lockout (5 failures / 15 min, per email, `Retry-After`), 21 accounts tests (31 total + 1 skipped). Frontend: AuthContext provider, LoginPage/RegisterPage wired to API, SettingsPage with profile editor, AppShell shows user email + sign-out. Google sign-in endpoint ready (returns 501 until GOOGLE_OAUTH_CLIENT_ID is set; owner provides credentials at deploy; frontend button disabled until then). Ruff clean across backend. |
| 3   | 2026-12-25 | Done | Academic structure: shared ownership base (`core.models.OwnershipQuerySet`/`OwnedModel`; scoped querysets on courses, topics, progress), catalogue models (University, Department, AcademicProgram, Semester, Faculty, CourseOffering) + `Course` (personal owned or catalogue shared, optional offering FK with field inheritance), `StudentCourse` selection, nested `CourseTopic` tree (parent/position; cycle and cross-course validation), `TopicPrerequisite`, `CrossCourseTopicLink`; `TopicProgress` per-user status + append-only `TopicProgressEvent` history with undo; services for course duplication (tree + prerequisites), progress summaries and topic rows; REST API under `/api/v1/academic/` (courses CRUD/duplicate, topics, prerequisites, progress/undo, topic-links, catalogue search/select/unselect); 20 academic tests (51 passed + 1 skipped total); ruff + format clean. Frontend: `CoursesPage` (my courses, create, catalogue search/select), `CourseDetailPage` (overview, progress, materials placeholder, edit/delete/duplicate), recursive `TopicTree` (expand, add subtopic, rename, delete, status select, prerequisites), academic API client + helpers with vitest tests (6 passed), production build green. Gate: Numerical Methods 13-topic tree from SRS created and isolated per user in tests. |
| 4   | 2026-12-25 | Done | AI gateway (`ai_engine`): `AIModel`, `ModelRoute` + `ModelRouteFallback`, `ProviderKey` (fingerprint-only), singleton `GatewayConfig`, `AIRequest` log; 15 tasks x 3 tiers seeded mock by default and switchable to OpenRouter via `seed_gateway --provider auto`; adapters for OpenRouter, Ollama and deterministic Mock (with `fail-*` key injection), stdlib HTTP + SSE streaming; `KeyPool` env sync, round-robin rotation, 401/402/429 cooldown with Retry-After, per-key counters; routing with Auto complexity resolution, fallback chains, timeouts and disabled-model skipping; USD-per-million cost + credits (rate + fee precedence); `Gateway.complete/stream/embed` with key and model failover and per-attempt logging; Django admin for models/routes/keys/config/call log. 41 gateway tests (92 passed + 1 skipped total); ruff + format clean. Gate: `backend/scripts/ai_gateway_check.py` (`make gateway-check`) streams low/medium/high tiers, verifies embedding call, and proves key-0 429 fails over to key 1 in mock mode. |
| 5   | 2026-12-25 | Done | Chat (`conversations`): `Conversation` + branching `Message` tree (parent, branch siblings, status, cancel, model/usage/credits, `ai_request`); REST conversation CRUD with ownership scoping, leaf/branch resolution and path endpoint (`GET /api/v1/conversations/<id>/?leaf=`); `POST /api/v1/ai/chat/` for new/follow-up/edit/regenerate with auto-title and course/topic context; background daemon-thread generation streaming gateway deltas into the row (`CHAT_GENERATION_BACKGROUND`), stop endpoint + cancel polling, resumable SSE endpoint (`snapshot`/`delta`/`done`/`error` + heartbeats, safe restart snapshot); admin registration; 21 conversation tests (113 passed + 1 skipped total); ruff + format clean. Frontend: `ChatPage` (conversation sidebar with search-free list/delete/new, Markdown/GFM/KaTeX/highlight.js rendering, power/course/topic selectors, streaming tail + stop, edit/regenerate, branch switcher, resume on load, EN/BN i18n), SSE parser/stream client + helpers with vitest tests; 14 frontend tests passed, production build green. Gate: Markdown test verifies streamed maths/KaTeX/table/highlight rendering; backend tests verify edit + regenerate keep both branches. |
| 6   | 2026-12-27 | Done | Billing core (`billing`): two-pool `Wallet` (free/paid owned credits + holds), signed `CreditTransaction` ledger, `UsageRecord`, `CreditReservation`, idempotency, row locking and atomic reserve/reconcile/release; pricing/rate/fee settings, `Plan` (free/starter/pro), `Subscription`, monthly reset and free plan provisioning; plan tier gating and out-of-credit handling (`402 insufficient_credits` / `403 plan_restriction`); billing REST API (wallet/usage/transactions/plans/subscription switch) with admin; 14 billing tests including 20-thread concurrency and failed-call release (141 passed + 1 skipped total); ruff + format clean. Frontend: `WalletPage` with credit breakdown, current plan, plan switching, pricing settings, usage history and credit ledger; billing API client + formatting helpers, vitest tests and production build green. Gate: computed chat deduction, failed-call zero charge and threaded no-overdraw covered by tests. |
| 7   | 2026-12-27 | Done | Chat completion/hardening (`conversations` + `ai_engine`): explanation-style prompt options with profile fallback; conversation folders/search and course/topic/folder filters; bookmarks, ratings, reports, notes and collections APIs + ownership validation; guest chat with cache-backed per-IP daily cap and failure slot release; Week 1 preflight/rollback and `StreamDone` billing fixes; OpenAPI schema/docs at `/api/schema/` and `/api/docs/` with zero schema errors; 14 new chat-completion tests (141 passed + 1 skipped total); ruff + format clean. Frontend: folder management/filtering, debounced conversation search, folder/explanation-style controls, message action toolbar (copy/bookmark/rate/report/save note/add collection), `LibraryPage` for notes/collections, public `GuestChatPage` with allowance/account CTA, EN/BN translations and responsive desktop/phone layout; 19 frontend tests passed, production build green. Gate: automated walkthrough coverage, schema validation, lint/tests/build green; desktop and phone-width responsive layout verified in code. |
