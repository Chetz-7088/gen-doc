# App Checkup Report — "Repo Analyzer / Gen-Doc"

> Full body-checkup performed on commit `395a1f5` (branch `chat`), September 2026.
> This document includes the cleanup already done to the backend (see the **Backend Cleanup Log** at the end).

---

## 1. What the app is

A FastAPI (Python 3.13) + Vue 3 (TypeScript / Vite / Tailwind) web app:

1. User pastes a GitHub repository URL.
2. Backend clones it (`git clone --depth 1`) into a temp dir.
3. Frontend shows an expandable file/dir tree; user selects files.
4. The **new** backend flow (the current pivot): send the selected files to an LLM (Groq `llama-3.3-70b-versatile`), which rewrites each file with Google-style docstrings → the code is validated with `ast.parse`, saved under `doc_files/<report_id>/`, and a static **HTML doc page** is generated per file via AST parsing + a Jinja2 template. Finally the LLM writes a whole-repo **architecture analysis**.
5. Auth: JWT register/login (bcrypt), required on all repo/report routes.
6. Reports: MongoDB-backed background processing with a queued/processing/completed/failed lifecycle (`/reports/*`).

Commits reveal the evolution: `css added` → `business logic` → `authentication` → `db integrated` → `dockerization` → `deployment` → `backend changes` (the docstring/HTML pivot).

---

## 2. ✅ Achievements (working things)

- **Authentication is complete and works** — register, login, bcrypt hashing, JWT creation/validation, and route protection via `Depends(get_current_user)` (`auth/`, `routes/auth_routes.py`).
- **MongoDB integration works** — Motor async client, `users` + `reports` collections, full reports CRUD (`routes/report_routes.py`).
- **Repo cloning & file abstraction works** — shallow clone to temp dir with guaranteed cleanup (`utils/git_handler.py`), tree builder with ignore lists, safe file reader (`services/repo_service.py`).
- **File tree UI works** — expand/collapse + select with parent/child checkbox cascade, "Continue" routes to the result page (`TreeView.vue`, `TreeNode.vue`).
- **License-covered AI pipeline works** — per-file docstring rewrite → AST validation → persisted documented source → **AST-based static HTML docs** (`ai/utils/html_generator.py`, `doc_template.html`). The generated sample in `doc_files/` is high quality.
- **LLM provider abstraction begun** — Groq is wired and active (`ai/services/ai_service.py`).
- **Clean-up of ignored files** — `ai/utils/file_filters.py` respects locks, minified bundles, build/dist/vendor dirs, etc.
- **Dockerized** — backend, nginx-served frontend, Mongo; dev + prod compose files. Backend deployed to Railway (see URLs in env files).
- Dev conveniences: axios auth interceptor, `git-auto.sh`, `.gitignore` sets.

---

## 3. 🟡 Half-achievements (built but incomplete / inconsistent)

1. **Frontend was never migrated to the new backend flow.** The frontend `Result.vue` still calls the removed/legacy synchronous analysis and reads the old response shape (`file_summaries`), while the new backend produces `documented_files` + generated HTML through the background `/reports/*` flow. **This is the single biggest gap: the app's core output (documented code + HTML pages) is persisted server-side but never shown or served to the user.**
2. **Generated docs are unreachable/non-persistent.** `doc_files/` lives on the backend container: (a) no route/static mount exposes the generated `.py`/`.html` to users; (b) `docker-compose.prod.yml` declares no volume for it → output lost on redeploy/restart.
3. **Reports UI does not exist.** `/reports/create`, `/reports`, `/reports/{id}`, `/reports/{id}` DELETE are fully implemented with a background status lifecycle, but the frontend never calls them. `Dashboard.vue` and other stubs (below) were planned but never built.
4. **Real chunking doesn't exist.** `ai/utils/chunking.py` truncates to `content[:4000]` and sends a single chunk. For any file over 4000 chars the LLM gets an incomplete file and is asked to "return the COMPLETE file" → likely truncated output → `ast.parse` fails → the file is marked `failed`. The name promises multi-chunk handling; only naive truncation exists.
5. **Two overlapping ignore systems.** `repo_service.IGNORE_FOLDERS/IGNORE_FILES` (used by the tree) and `ai/utils/file_filters.SKIP_PATTERNS` (used by analysis) cover similar ground and can drift apart.
6. **Deployment config is fragile/stale.**
   - `frontend/.env.production` contains one garbage line (`baseURL: import.meta.env.VITE_API_URL`) that is not a valid env entry — Vite will ignore it.
   - `frontend/src/services/api.ts` currently points at `VITE_LOCAL_API_URL` (`127.0.0.1:8000`), which only works on a dev machine, not in the deployed build.
   - `docker-compose.yml` maps `5173:5173` for the frontend, but the container runs nginx on port **80** → unreachable from the host.
7. **Reports are ephemeral in production** — see point 2.

---

## 4. 💀 Dead code & empty stubs (backend cleaned, frontend pending)

### Removed in this cleanup pass (see Cleanup Log):
- Dead Gemini integration block in `ai/services/ai_service.py` (unused `genai` import, `client`, `MODEL`, commented-out call).
- Legacy `/repo/analyze` endpoint in `backend/main.py` — its function is fully superseded by the `/reports/create` + `process_report` flow (clone → read → analyze → persist → HTML). It was also calling the new `analyze_repository(report_id, files)` with the old single-argument signature → guaranteed HTTP 500.
- The ineffective `should_skip_file` filter inside that endpoint (applied to previously-added files, never the current one).
- `GEMINI_API_KEY` config in `backend/config/settings.py` (no longer used after the Groq switch).

### Still present / frontend-side:
- **Empty files (0 bytes):** `frontend/src/views/Dashboard.vue`, `frontend/src/stores/auth.ts`, `frontend/src/components/SelectedFiles.vue`, `frontend/src/components/ReportStatus.vue`, `frontend/src/components/ReportCard.vue`.
- **Unused exports in `frontend/src/services/api.ts`:** `registerUser`, `loginUser`, `createReport`, `getReports`, `getReport`, `deleteReport` — nothing imports them (Login/Register call `API.post` directly; the reports endpoints are never called).
- `Result.vue` reads `analysisRes.data.file_summaries` — a legacy key the current backend no longer returns.

---

## 5. 🐛 Bugs (highlights)

1. `frontend/src/views/Result.vue` reads `file_summaries` but the backend now returns `documented_files` → empty File Summaries panel. (Will dissolve when the frontend migrates to the reports flow.)
2. `frontend/.env.production` — invalid single line; ignored by Vite, so the deployed build has no API base URL.
3. `frontend/src/services/api.ts` hardcodes the localhost dev URL.
4. `docker-compose.yml` frontend port mismatch (80 vs 5173).
5. `backend/auth/auth_handler.py` — `SECRET_KEY`/`ALGORITHM`/`EXPIRY` read straight from env; if unset they become `None` → cryptic failures.
6. `backend/main.py` — CORS `origins` list can contain `None` when the env vars are not set.
7. `backend/utils/doc_writer.py` + `backend/utils/html_generator.py` use **cwd-relative paths** (`doc_files/`, `utils/templates/`) — they break if the server is started from a directory other than `backend/`.
8. `backend/services/report_service.py` still uses deprecated `datetime.utcnow()` (deprecated in Python 3.12+).
9. `frontend/src/views/Result.vue` renders LLM output through `v-html` — an XSS surface if a model ever emits HTML/script (use a markdown renderer with scripting disabled).
10. `frontend/src/views/Register.vue` has no error handling or loading state (unlike `Login.vue`).
11. `backend/ai/utils/chunking.py` truncation vs. the "return the COMPLETE file" prompt (see §3.4).

---

## 6. 🔴 Security issues (critical)

1. **Live secrets are committed to the repository.** `backend/.env`, `frontend/.env`, `frontend/.env.production` are tracked by git and contain a real `GEMINI_API_KEY`, `GROQ_API_KEY`, and the **MongoDB connection string with its password**. They have been committed across several commits. **Action required: rotate all three credentials, add `*.env` to `.gitignore`, and scrub them from git history** (e.g., `git filter-repo`).
2. **JWT stored in `localStorage`** + the router guard only checks token *presence*, never expiry/validity → expired tokens pass the guard and only fail at the API layer.
3. **No URL validation/allowlist on `git clone`** — an attacker-authenticated user can point the server at arbitrary git (or crafted) URLs; cloning is a DoS/scanning surface.

---

## 7. ⚠️ General quality notes

- **No tests, no CI, no lint config.** The only checks are `vite`'s `npm run type-check` (not enforced), and `vue-tsc` is defeated by pervasive `any` typing in the tree components.
- **File fragmentation:** several one-line collection modules (`database/user_collection.py`, `report_collection.py`) and tiny schema files could be consolidated.
- The new `ai_service.py` flow is **well structured** — per-file try/except, AST validation gate, skipped-file handling, and a separate summary pass are all good patterns. Minor: errors are only `print`-ed (line 135) — should be `logging`.
- No project-level `README`; `backend/Readme.md` is a single command.
- Empty-looking comment blocks and verbose blank-line formatting are consistent but noisy in places.

---

## 8. 🩺 Overall verdict

**A functional MVP of the "old" product and a ~80% complete backend for the new one.**
The strongest code is the current backend: auth, persistence, background reports, the docstring/HTML generation pipeline. The glaring gap is that **the frontend still drives the legacy flow and the new backend output (documented files + HTML) is never surfaced to the user**. After that lands, the two most important housekeeping items are **rotating the leaked keys** and **fixing the production build/env wiring**.

---

## 9. ✅ Frontend Rebuild (post-report, completed)

The frontend was rebuilt from scratch against the fine-tuned backend (routes verified end-to-end:

`/auth/*`, `/repo/tree`, `/reports/create`, `/reports`, `/reports/{id}`).

- **Architecture** — Vue 3 + TS + Vite + Tailwind v4 + Pinia + vue-router + axios + `marked` + `highlight.js`.
  Layered: `types/` → `services/` (http + feature services) → `stores/` (auth, toast) → `composables/` (polling)
  → `components/` (`layout/`, `ui/`) → `views/`. Lazy-loaded routes, auth + guest route guards, 401 auto-redirect.
- **Pages** — Landing (`/`), Login, Register, Analyze (`/analyze`: repo tree → file selection → queued report),
  My Reports (`/reports`), Report detail (`/reports/:id`: live polling, Documented/Original tabs, highlighted code,
  rendered architecture analysis, delete).
- **Deleted** — every old view/component (`Home.vue`, `Result.vue`, `RepoInput.vue`, `TreeView.vue`, `TreeNode.vue`,
  empty stubs, etc.) and the single-purpose `api.ts` (replaced by typed services).
- **Fixed** — garbage `.env.production` line removed and rewritten; `.env` (dev → localhost) vs `.env.production`
  (prod → Railway) split; `api.ts` localhost hardcode replaced with env-aware `http.ts`.
- **Security** — LLM markdown is sanitized (raw HTML neutralized in `MarkdownView.vue`); no `v-html` of untrusted content.

## 10. ✅ Backend Cleanup Log (done in this pass)

| File | Change |
|---|---|
| `backend/ai/services/ai_service.py` | Removed unused `google.genai` import, `GEMINI_API_KEY` import, `client`/`MODEL` stubs, commented-out Gemini block, and stale "recommended models" comment. |
| `backend/main.py` | Removed legacy `/repo/analyze` endpoint (superseded by `/reports/create`), its imports, and the broken duplicate file-filter logic. |
| `backend/config/settings.py` | Removed unused `GEMINI_API_KEY`. |

Still pending (frontend/ops, deliberately left for the ongoing frontend migration): empty Vue stubs, unused API exports, `Result.vue` legacy contract, env/prod fixes, and the leaked-key rotation.