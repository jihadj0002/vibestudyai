Locked decisions
- Environments: one APP_ENV=local|deploy switch in config/settings/{base,local,deploy}.py.
Concern	local
Database	SQLite
Vector search	sqlite-vec
Keyword search	FTS5
Celery broker	SQLite-backed
Cache	in-memory
Files	local folder
LLM	OpenRouter (or mock for tests)
Payments	mock + manual
- Redis switch: if REDIS_URL is set and reachable, Celery and the cache use Redis automatically; otherwise they fall back. Task code is identical.
- Search: retrieval sits behind one interface with the two backends, and the same test suite runs against both.
- Streaming: Django runs under ASGI and streams chat over SSE from the web process. Celery handles documents, agents and scheduled jobs.
- Frontend: Vite + React + TypeScript + Tailwind + shadcn/ui, as a PWA with English and Bengali.
- Railway: yes, Railway builds from a Dockerfile. One GitHub repo and one image, run as three services (web, worker, beat) plus the Postgres and Redis plugins. Django serves the built React app. Logs are JSON to stdout, so they show in Railway's log viewer, with Sentry for errors.
- Local run: one command (make dev) starts the API, worker, beat and frontend.
Billing design
- Credits: 1 credit = 1 BDT. A ৳299 plan gives 300 credits.
- Charge formula: tokens × the model's USD price × the admin-set USD-to-BDT rate × the admin-set margin.
- Two pools: the monthly pool resets each cycle and is spent first. Top-up credits never expire.
- Ledger: append-only, with estimate, reserve, reconcile and refund of the unused part. Idempotency keys prevent double charges, and failed requests cost nothing.
- AI power: Auto (default), Low, Medium or High. Plans gate which tiers are available. Free users get a small allowance on Low only.
- Model routing: an admin-editable table maps task type and tier to a primary model and a fallback. Task types are chat, classify, vision/OCR, extraction, memory, summarise, maths, coding and embedding.
- Manual payment: the student picks a plan or top-up, sees the bKash/Nagad number, and submits the transaction ID and a screenshot. An admin approves or rejects it in a queue, and approval grants the credits.
- SSLCommerz: the adapter is written and tested against a mock, then switched on when you have merchant credentials.
Knowledge design for the pilot university
- Institutional layer: admins bulk-upload the pilot university's departments, courses, topics, faculty and materials. This is separate from student-private data.
- Student link: a student's affiliation and courses link to those official courses. Their own uploads stay private but map to the same topics and global concepts.
- Retrieval order: the student's own material, then their course offering and faculty, then the university, then verified global knowledge. Permission filters are applied inside the query.
- Teaching style: faculty profiles are built from evidence in the materials, with confidence scores.
- Document processing: code does the basics (PyMuPDF, python-docx, python-pptx, Tesseract). Low-confidence pages, handwriting and equations escalate to a vision model on OpenRouter, billed with an estimate shown first.
- Fine-tuning: deferred. Feedback and question-answer data are stored in a form that can be exported for it later.
Day-by-day schedule
Each day ends with automated tests passing and a short manual check you can do yourself.
Week 1: foundation
1. Repo scaffold, settings split, env files, Celery fallback, logging, health check, test runner, make dev.
2. Accounts: email login, JWT cookies, roles, password reset, rate limits, profile and affiliations. Frontend shell, auth pages, EN/BN.
3. Academic structure: university, department, program, course, offering, topic tree, faculty, personal courses. Course pages.
4. AI gateway: OpenRouter and mock adapters, model and route tables, pricing, fallback, timeouts, request logging.
5. Chat: conversation and message tree with branching, SSE streaming, markdown, LaTeX and code rendering, regenerate, edit, stop.
6. Billing core: wallet with two pools, ledger, reserve and reconcile, plans, free allowance, tier gating.
7. Chat completion: folders, search, bookmark, rate, report, save to notes, tier selector, context indicator. Week 1 hardening.
Week 2: knowledge
 8. Uploads: storage abstraction, file validation, ingestion state machine, progress display.
 9. Extraction: PDF, DOCX, PPTX, CSV and spreadsheets, Tesseract, confidence scores, vision escalation.
10. Document structure tree, semantic chunking that keeps formulas with their explanations, document profile and summary.
11. Embeddings, both vector and keyword backends, hybrid retrieval, reranking, permission-scoped filters.
12. RAG in chat: context builder v1, page-level citations, source viewer, "not in your materials" handling, prompt-injection defences.
13. Global concept registry, topic-to-concept mapping, knowledge records and relations, admin bulk import for the pilot university.
14. RAG evaluation set and harness (Recall@K, MRR, citation accuracy), cross-user isolation tests. Week 2 hardening.
Week 3: memory, agents, orchestration
15. Event bus, agent base class, autonomy levels and permissions, activity feed, undo.
16. Memory: extraction, confidence, de-duplication, revisions, explicit versus inferred handling.
17. Persona, academic state, memory screen (inspect, edit, disable categories), correction through chat.
18. Orchestrator: intent and complexity classifier, Auto routing, context builder v2 with a token budget, conversation summaries.
19. Teaching-style profiles, explanation-style switcher, alternative exemplars, document, course and knowledge agents.
20. Maths tools (SymPy, NumPy, SciPy, numerical-method iterators), verification agent, uncertainty labels, maths evaluation set.
21. Image questions, memory and agent evaluations. Week 3 hardening.
Week 4: execution, money, admin, deploy
22. Assignments: question extraction, per-question threads, cross-question context.
23. Drafts, answer review, DOCX and PDF export. Acceptance test: "Solve Question 4 now".
24. Exam preparation (practice questions, quizzes, knowledge gaps), study planner, progress agent with confirmable status changes.
25. Purchase flow, manual payment queue, subscription cycles and renewal, SSLCommerz adapter, transaction history.
26. React admin, part 1: analytics for users, revenue, provider cost versus credits charged, usage per model and task, failures and feedback.
27. Admin, part 2: editors for models, routes, pricing and plans, user credit adjustment, moderation queue, audit log. Account export and deletion, privacy settings, retention jobs.
28. Security test pass (cross-user access, injection, upload abuse, billing races), PWA, mobile, accessibility, Bengali pass.
29. Dockerfile and Railway config, full suite against Postgres + pgvector, R2, Sentry, staging deploy.
30. Acceptance run of AC-001 to AC-018 on staging, latency checks, cost simulation, runbook, bug bash.
After day 30
- Project workspace and report-writing engine.
- Research assistant with web and literature search.
- Community contributions, verification workflow and reputation.
- Sandboxed code execution.
- Semantic caching, flashcards and spaced repetition.
- Collaborator sharing and multi-factor authentication.
- SSLCommerz go-live and the fine-tuning pipeline.
The schedule is dense. If a day slips, I move its lowest-priority item to this list and keep the daily test gate.
