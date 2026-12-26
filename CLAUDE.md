# ml-reels-agent — working notes

**ml-reels-agent** — Khaleel's own product: an autonomous **Malayalam social-media reel agent**. For each social
page (brand) it holds a profile (what the page is about, audience, tone, brand) and an optional reel plan; when no plan
exists it plans reels itself. For every reel it writes a Malayalam script (Claude Code, headless), voices it with
**Mozhi-TTS**, builds an animated vertical composition in **HyperFrames** HTML timed to the audio, renders an MP4, and
sends it to **Telegram** for approval. *Approve* → it is published to Instagram at its scheduled time. *Changes* → the
owner's comment is stored and the reel is regenerated as a new version, then sent again. A **dashboard** manages pages,
plans, the calendar, approvals, versions, users and shows **Instagram metrics**, which feed the next week's plan.

Python 3.12 **FastAPI** API + workers (one package `reels`, in `api/`) over **Postgres**; **Next.js 15** dashboard
(`dashboard/`, a client of the API); HyperFrames template and the runtime agent's files in `studio/`; Mozhi runs in a
small `tts-server` service. English UI (one locale file, ready for more); all reel content is Malayalam.

Read this before changing anything. `docs/spec.md` is the product, `docs/plan.md` is the build order. The **Stack**
section near the end turns these rules into this codebase's folders, wiring, tests, traps and commands.

---

## Autopilot mode (read first)

This repo is built by Claude Code running unattended (`autopilot/loop.sh`), one phase of `docs/plan.md` per run.

- **Never stop to ask.** Nobody is watching. When something is unclear, take the most reasonable reading of
  `docs/spec.md`, log it in `docs/decisions.md` as `Who: Autopilot assumption`, and continue.
- **One phase per run.** Work only on the phase you were given. Finish it completely: code, migrations, tests,
  docs. Tick its checkbox in `docs/plan.md` **only** when every acceptance item is met and `autopilot/verify.sh` is green.
- **Never commit, push, tag or rewrite git history.** The loop commits after it re-verifies the phase.
- **Never call a live external service** — Telegram, Meta/Instagram, Hugging Face model downloads, Anthropic from
  inside app code or tests, S3. Every integration has a `Fake` mode; build and test against it. Live clients are
  written from the documentation in `docs/spec.md` and tested with recorded/mocked HTTP (`respx`). Package registries
  (npm, PyPI) and `npx hyperframes` are allowed.
- **Never read or print `autopilot/.env`** or any real secret. Never write a real token into any file.
- **Blocked?** If a phase cannot be finished (a tool missing from the image, a contradiction in the spec you cannot
  resolve), write `autopilot/BLOCKED.md` (what, why, what you tried, what is needed) and stop. Do not fake progress.
- **Out-of-spec ideas** go to `docs/ideas.md`, never into code.

---

## Sources

| File | What it is | Authority |
| ---- | ---------- | --------- |
| `docs/spec.md` | The product specification | **What to build, exactly** |
| `docs/plan.md` | Phases, acceptance items, progress | The build order |
| `docs/references/runtime-agent/` | The runtime agent's CLAUDE.md and slash commands | Copied into `studio/` as-is, then evolved |

**Order of authority:** `docs/spec.md` > `docs/plan.md` > this file's examples. Conflicts are settled in
`docs/decisions.md`.

Ours, in `docs/` (prose only): `plan.md`, `decisions.md` (date, decision, why, who), `team.md`, `ideas.md`,
`deployment.md` (written in the deployment phase), `DEPRECATED.md`.

---

## How we build

1. **Spec first.** The data model, roles, screens and jobs are in `docs/spec.md`. Build what it says; anything extra
   goes to `docs/ideas.md`.
2. **Open items are never hard-coded.** Every duration, cap, slot, retry count and list is a setting or lookup data,
   never a constant buried in code.
3. **Demo accounts are scenarios, not data.** They live only in a `seed-scenarios` command that refuses outside
   Local / Development / Testing, and every scenario they demonstrate is also covered by a test.
4. **Always built:** users, roles & permissions screens, and an audit log screen.
5. **The service layer is the API.** Routers stay thin so every action is equally usable from the dashboard, the
   Telegram bot, jobs and the CLI — they all call the same service methods.
6. **Real data only.** No sample numbers on any screen; every figure is derived from the data.
7. **Phase by phase.** Each phase ends with its features working, its rules covered by tests, and `docs/plan.md` and
   the *State* section of this file updated.

## Working rules

- **Small, atomic changes**; keep existing structure and naming; no speculative code "for later".
- **Log every decision** in `docs/decisions.md` and update the doc or code it changes in the same step.
- When finishing a phase, list the files created/changed in the phase's *Notes* in `docs/plan.md`.
- If a rule here can be checked by a test, it gets one.
- **Do not add top-level folders** beyond: `api/`, `dashboard/`, `studio/`, `tts-server/`, `deploy/`, `autopilot/`,
  `docs/`. Inside each, follow the Stack layout.

---

## Agent safety

- **No features beyond `docs/spec.md`** — propose them in `docs/ideas.md`.
- **Never weaken the approval gate.** Nothing is ever published unless its *current* version was approved by a user
  with `reels:approve`. No setting, flag or shortcut may bypass this. A test enforces it.
- **Never publish twice.** Publishing is idempotent per reel version (see Integrations).
- **Tests and seeds never touch production data or live services.** Test data is prefixed `[Claude QA]`.
- **Searchable means indexed.** Every field a user can search, filter or sort by and every join key has an index.
  In autopilot mode, add the index in the same migration and log it.
- **Look for design and experience improvements** in the flow you touch; make small UI ones, log bigger ones in
  `docs/ideas.md`.

---

## Team and communication

Personal project. `docs/team.md` names the owner. Rules name **roles** (Owner, Reviewer), never people.
The owner's Telegram chat is the only chat the bot answers.

---

## Deprecations

`docs/DEPRECATED.md` is the register of old code waiting to be deleted. A refactor that replaces code adds a row
(paths, replacement, date, remove-after +30 days) and marks the old code `# Deprecated: use X. See docs/DEPRECATED.md`.
Never delete code that isn't in the register.

---

## Older code (before these rules)

This repo starts under these rules, so the convention-test `BASELINE` lists are empty and may only stay empty. If an
earlier phase's code breaks a rule, fix the code — never add it to a baseline, never weaken a test.

---

## Identifiers and links

**Never deleted when this file is trimmed.**

- **No sequential or guessable ids — anywhere.** Primary and foreign keys are **UUID v7** (`uuid6.uuid7()` in Python).
  No autoincrement/serial keys, no counters in URLs, file names, Telegram callback data or storage keys.
- **Clients never build ids.** The dashboard and bot use the ids the API returns.
- **An unguessable id is not access control.** Every read re-checks permission on the server; media goes out through
  signed, expiring URLs; Telegram callbacks are checked against the owner chat id **and** the reel's current version.

---

## Code conventions

Enforced in review and by **convention tests** — a broken rule is a red test, and the fix is the code, never the test.

- **One contract per file.** A `Protocol` / ABC never shares a file with an implementation.
- **Guard clauses, not nested ifs.** Reject early, then the happy path.
- **No hard-coded values.** Limits, permission keys, audit action keys, route prefixes and the dashboard menu each live
  in one constants module.
- **Enums, not strings,** for every closed set (reel status, job type, integration mode, feedback source, role key).
  Labels come from one map; a test checks every value has a label.
- **A value from a known list is picked, never typed** (voice, emotion, page, posting slot).
- **The service layer is the API.** Routers parse, call one service method, respond. Services never import FastAPI,
  Starlette or SQLAlchemy; they get repositories, integrations, the clock and the actor injected. Reads return DTOs;
  writes return `Result` carrying a message **key** on failure.
- **Derived values are computed, never stored** (engagement rate, "overdue", next slot) — except what an outside
  system returned (Instagram metrics snapshots, media ids).
- **Every state change is one service method with a guard,** writing its audit row in the same transaction. Reel
  status changes go only through `ReelWorkflow` (the state machine in `docs/spec.md`).

---

## Settings and secrets

- **Every key the code reads is declared in one config schema with its default** (`api/src/reels/config.py`,
  `dashboard/src/config/environments.ts`). `null`/empty for secrets.
- **`.env` files hold only secrets and server-specific values.** `.env.example` lists every key with placeholders.
- A test fails on a setting read in code but missing from the schema or from `.env.example`.
- **On a server** (`APP_ENV` not in Local, Development, Testing) startup refuses `Fake` integrations, placeholder
  secrets and a localhost public base URL.

---

## Database

- Alembic migrations from code, committed. **Read every generated migration.**
- Base columns on every table: `id` (UUID v7), `created_at`, `updated_at`, `deleted_at`; reads hide soft-deleted rows.
- Every searchable/filterable/sortable field and every join key is indexed; composite indexes follow filter order.
- Real FKs (`RESTRICT` for "who did it" columns), unique constraints where a double submit must give one row,
  check constraints from `Limits`. Money is never float (none expected).
- Every timestamp is `timestamptz`, stored UTC.
- The audit log is **append-only**: the repository has no update/delete, a DB trigger rejects UPDATE/DELETE, a test
  enforces both.
- Migration data SQL is idempotent. DB names: `ml_reels_agent_dev`, `ml_reels_agent_test`; `ml_reels_agent` on servers.

---

## Auth, roles and audit

- Cookie sessions for the dashboard (server-side session rows, re-checked every request — sign-out, disabling, password
  reset and permission changes apply at the next request). Passwords hashed with argon2.
- Lockout after repeated failures; one message for wrong password and unknown email. Reset/invite links single-use,
  time-limited, stored as SHA-256. Sign-in is rate-limited.
- **RBAC:** permissions are constants (`module:action`); roles live in the DB and are editable on screen. The Owner
  role gets every permission automatically. Every route declares its permission (or `public_route`).
- **CSRF:** cookies are `HttpOnly; Secure; SameSite=Strict`, and every state-changing request must carry the
  `X-CSRF-Token` header matching the session's token.
- **Audit:** append-only, same transaction. Record sign-ins, refusals, every state change, approvals, comments,
  publishes, reschedules, exports, and every manual override with its reason. Secrets redacted.

---

## UI

- **Pages load nothing from the internet** — fonts self-hosted, no CDNs.
- **Small components, not big pages.** A view file stays under **150 lines** (a test fails above it). A pattern seen a
  second time becomes a component.
- Views never hand-write inline SVG; icons through one `Icon` component (lucide-react inside it).
- Validation messages come from the API by key; the UI only mirrors rules the API enforces.
- Text meets **WCAG AA**. **Every screen works at 360 px.** Dates `YYYY-MM-DD HH:mm` in the page's timezone.

---

## Integrations

Every external dependency is an integration: **tts** (Mozhi via tts-server), **renderer** (HyperFrames CLI),
**agent** (Claude Code CLI), **telegram**, **instagram**, **storage** (local disk or S3).

- A **mode switch** in config: `Fake` (Local, Development, Testing — in memory/tmp, deterministic), `Off`, `Live`.
  Startup refuses `Fake` on a server and `Live` without its secrets.
- Secrets only in `.env`; endpoints in config.
- **Nothing waits on an external service in a request:** work runs as outbox jobs with retries, backoff and a timeout;
  failures are kept with their reason and shown with a Retry action.
- **Publishing is idempotent** — one key per reel version; a retry after success never posts again.
- **Tests, seeders and scripts never call a live service.**
- Borrowed tokens (Instagram long-lived token) are tracked with their expiry and refreshed by a job before expiry.

---

## Locales and time

- One flat `"section.key"` locale file (`dashboard/messages/en.json`, `api/src/reels/locales/en.json`), sorted; a test
  fails on a missing key or a key used in code that doesn't exist.
- **All time goes through one clock** (`reels.clock`, `dashboard/src/lib/clock.ts`), swappable in tests. Never read
  the system clock directly — a test enforces it. Each page has its own IANA timezone (default `Asia/Kolkata`).

---

## Tests

**No tolerated red tests.** `autopilot/verify.sh` must be green at the end of every phase.

| Area | Rule |
| ---- | ---- |
| Backend | contract per file · services never import FastAPI/SQLAlchemy · routers never touch repositories/models/sessions · every route declares a permission or `public_route` · live/fake integration modules imported only by the container · only known folders · no direct system clock · every setting in the schema and `.env.example` · no autoincrement keys · audit log never updated/deleted |
| UI | views ≤ 150 lines · no inline SVG outside the kit · no hard-coded internal links · nothing loaded from the internet · `fetch` only in `src/services` · `process.env` only in the config file · no direct clock |
| Locales | keys sorted, no blanks · every key used in code exists |

An in-process test app (`httpx.AsyncClient` on the real app) runs on `ml_reels_agent_test` with every integration in
Fake mode; tests sign in through the real login. **Every business rule gets a service test**; the approval gate, the
idempotent publish and every reel state transition get one each.

---

## Deployment

Target: one Linux VPS with Docker Compose (Caddy for HTTPS, Postgres, api, worker, scheduler, bot, studio-runner,
tts-server, dashboard). The owner downloads models and authenticates services on the VPS; the deployment phase writes
`docs/deployment.md` as a step-by-step runbook.

---

## Stack

### Stack: FastAPI (Python 3.12) + Next.js 15 dashboard

**API & workers (`api/`):** FastAPI, Pydantic v2, `pydantic-settings`, SQLAlchemy 2.0 (async, `asyncpg`), Alembic,
`uuid6` for UUID v7, `argon2-cffi`, `httpx`, `python-telegram-bot` v21 (async), `typer` CLI, `structlog`. Jobs use a
**Postgres outbox table** (`SELECT … FOR UPDATE SKIP LOCKED`) — no Redis. Tooling: `uv`, `pytest` + `pytest-asyncio`,
`respx`, `ruff`, `mypy --strict` on `src/reels/services` and `src/reels/domain`.

**Dashboard (`dashboard/`):** Next.js 15 App Router, React 19, TypeScript strict, Tailwind 4, shadcn/ui as the kit,
SWR, `nuqs`, `react-hook-form` + Zod, `date-fns` + `date-fns-tz`, Recharts only inside the chart widget, `@dnd-kit`
for the calendar, Vitest + Testing Library, Playwright. pnpm. It is a **client of the API**: screens are client
components fetching through one `apiClient`; `next.config` rewrites `/api/*` to the API in dev, Caddy routes it in prod.

#### Layout

| Folder | Holds |
| ------ | ----- |
| `api/src/reels/main.py` | App factory (`create_app(settings)`), router registration, startup checks |
| `api/src/reels/config.py` | **The only reader of the environment** — `Settings` with every key and default |
| `api/src/reels/clock.py` | `Clock` protocol + `SystemClock`; `FixedClock` lives in tests |
| `api/src/reels/container.py` | Builds repositories, services and integrations (picks live/fake by mode) |
| `api/src/reels/constants/` | `limits.py`, `permissions.py`, `audit_actions.py`, `routes.py` |
| `api/src/reels/enums/` | `StrEnum`s + `LABELS` maps |
| `api/src/reels/domain/` | Pure logic: `reel_workflow.py` (state machine), `slots.py`, `script_schema.py` |
| `api/src/reels/db/` | `base.py`, `session.py`, `models/` (one model per file), `triggers.sql` |
| `api/src/reels/repositories/` | **The only code using the SQLAlchemy session or models** |
| `api/src/reels/services/` | Business rules; one service per area; take an `Actor` |
| `api/src/reels/dtos/` | Pydantic request/response models |
| `api/src/reels/routers/` | Thin FastAPI routers under `/api/v1` |
| `api/src/reels/auth/` | Sessions, `require_permission()`, `public_route`, CSRF, `Actor` |
| `api/src/reels/integrations/<name>/` | `client.py` (Protocol only), `live.py`, `fake.py` |
| `api/src/reels/jobs/` | One handler per `JobType`; `runner.py` (SKIP LOCKED loop), `scheduler.py` (tick) |
| `api/src/reels/bot/` | Telegram bot entry + handlers (call services only) |
| `api/src/reels/cli.py` | `create-admin`, `seed-scenarios`, `worker`, `scheduler`, `bot` commands |
| `api/src/reels/locales/` | `en.json` (API message keys) |
| `api/alembic/`, `api/tests/`, `api/scripts/` | Migrations · tests (`test_conventions.py`, `services/`, `api/`, `integrations/`) · helper scripts |
| `dashboard/src/app/` | Routes and layouts only — each `page.tsx` renders one view |
| `dashboard/src/features/<feature>/` | `components/` · `hooks/` (SWR) · `views/` |
| `dashboard/src/services/` | `api.ts` (`apiClient`, CSRF header, 401 handling), `api-routes.ts` (**the only place a URL is written**), `<domain>-service.ts` |
| `dashboard/src/components/ui/`, `shared/` | The kit · cross-feature composites (table widget, chart widget, video player, calendar) |
| `dashboard/src/config/environments.ts` | **The only reader of `process.env`** |
| `dashboard/src/constants/` | `routes.ts`, `permissions.ts`, `menu.ts`, `limits.ts` |
| `dashboard/src/lib/` | `clock.ts`, `i18n.ts` (`t()` over `messages/en.json`), formatters |
| `dashboard/messages/`, `dashboard/tests/`, `dashboard/e2e/` | Locale · Vitest incl. `conventions.test.ts` · Playwright |
| `studio/template/` | HyperFrames project template (1080×1920), fonts, brand slots |
| `studio/agent/` | Runtime agent `CLAUDE.md` + `.claude/commands/` (from `docs/references/runtime-agent/`) |
| `tts-server/` | Tiny FastAPI service that loads Mozhi once and synthesises scenes |
| `deploy/` | Dockerfiles, `docker-compose.prod.yml`, `Caddyfile`, backup scripts |

#### Wiring

- FastAPI dependencies: `get_container()` → per-request services; `get_actor()` reads the session once. Routers call
  `Depends(require_permission(Permission.REELS_APPROVE))` (or `public_route`), then one service method.
- Jobs and the bot build services from the same container with a **system actor** or the Telegram owner's user.
- Writes return `Result[T] = Ok(value) | Err(error_key)`; routers map `Err` to 4xx with `{"errorKey": …, "message": …}` (message from
  `api/src/reels/locales/en.json`); the dashboard and bot show `message`, never a raw key.
- Dashboard data flow: view → feature hook (SWR) → service function → `apiClient`. Filters/tabs/modals in the URL via
  `nuqs`. No global store.

#### Enforcement

`autopilot/verify.sh` runs: `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run pytest` (api);
`pnpm lint`, `pnpm tsc --noEmit`, `pnpm test`, `pnpm build` (dashboard); `pnpm e2e` once the E2E phase is done.
Convention tests: `api/tests/test_conventions.py`, `dashboard/tests/conventions.test.ts`.

#### Traps

- **Async SQLAlchemy lazy loads raise** (`MissingGreenlet`) — load relationships explicitly in repositories.
- **`SKIP LOCKED` needs the row lock and status update in one transaction**, or two workers take the same job.
- **`datetime` without tz** — always aware UTC from the clock; convert to the page's timezone only at the edge.
- **Telegram callback data is limited to 64 bytes** — send a short random token mapped to (reel, version, action)
  in the DB, never raw ids + JSON.
- **Telegram bots can upload videos only up to 50 MB** — send a compressed preview when the render is larger.
- **Instagram fetches `video_url` itself** — it must be a public HTTPS signed URL that stays valid for the whole
  container-processing time (set ≥ 2 h).
- **Instagram `plays`, `clips_replays_count` and `video_views` are deprecated** — use `views`, `reach`, `likes`,
  `comments`, `shares`, `saved`, `reels_skip_rate`.
- **Malayalam rendering** — the font must be self-hosted and loaded before frames are captured, or Chromium shows
  boxes (□). Always verify a rendered frame.
- **`claude -p` runs can hang** — always run with a timeout and kill the process group.
- **`NEXT_PUBLIC_` vars are public and baked at build time** — never secrets.
- **Tailwind classes must appear whole** — no `"bg-" + colour`.

#### Commands

```bash
# api
cd api && uv sync && uv run alembic upgrade head
uv run pytest && uv run ruff check && uv run mypy
APP_ENV=Local uv run reels create-admin owner@example.com --name "Owner"
APP_ENV=Local uv run reels seed-scenarios
uv run uvicorn reels.main:app --reload
uv run reels worker | uv run reels scheduler | uv run reels bot
# dashboard
cd dashboard && pnpm install && pnpm dev
pnpm lint && pnpm tsc --noEmit && pnpm test && pnpm build && pnpm e2e
# everything
autopilot/verify.sh
```

---

## State

**Done:** Kit set up. Phase 0 — Foundation: `api/` skeleton (config, clock, container, `/api/v1/health`, Alembic, test DB fixture) and `dashboard/` skeleton (kit, config, i18n, clock, api service, placeholder sign-in). Phase 1 — Data model (all spec §3 tables), auth (sessions, CSRF, lockout, reset tokens), RBAC (Owner/Reviewer), audit (append-only), users/roles/audit routers, `create-admin` and `seed-scenarios` CLI.
Phase 2 — Reel state machine and slots, Reel/Page/Plan/Settings/Job/Scheduler services, outbox runner + scheduler (`reels worker`, `reels scheduler`), six integration Protocols with Fakes, startup refusal rules, routers for pages, plans, reels, calendar, jobs, settings.
Phase 3 — `studio/` (HyperFrames template 1080×1920 with self-hosted Malayalam fonts, runtime agent files and skills), the full generation pipeline (script → voice with scene-audio cache → composition → render → frame check → store), Live agent/renderer/TTS clients, ffmpeg helpers, `tts-server/`.
Phase 4 — Telegram approval loop: `reels bot` (long polling), allow-listed chats, linked users (`/link <code>`), single-use expiring version-bound tokens, approve / changes (force-reply and `/comment`) / reschedule menu / drop, `/status`, `/queue`, button cleanup on new versions, Live Telegram client.
Phase 5 — Live Instagram client, Live storage (local signed `/api/v1/media/<token>` route, S3), publish gate re-checked before `media_publish`, container/token/rate-limit error handling, metrics API with derived engagement.
Phase 6 — Planning agent: `PlanWeek` with metrics/feedback/history summaries, validated all-or-nothing insertion into free slots, manual and MIN_PLANNED_AHEAD triggers.
Phase 7 — Dashboard: all spec §11 screens (shell with permission-gated menu/deep links, calendar with @dnd-kit, approvals, reel detail, page editor step dialog, plan, metrics, jobs, users, roles, audit, settings, profile), kit widgets, locale merge script; Vitest tests for drag→reschedule, approvals, editor validation.
Phase 8 — Playwright E2E (`pnpm e2e` starts API, worker, scheduler and dashboard on the test DB, all Fake; Owner/Reviewer access, connect page, plan → generate → approve → publish → metrics, changes → v2, calendar drag; desktop and 360 px; console-error / raw-key / overflow / internet-request guards) and the QA pass (page-profile API contract, reminder job storm, migration 0007 indexes, constants).
Phase 9 — Deployment pack (`deploy/` Dockerfiles, prod + Fake compose, Caddy, backup, `Makefile`, `docs/deployment.md`; `reels worker --types` splits generation (studio-runner) from the other queues). Written without Docker in the builder: images and `make smoke` are unbuilt until the owner runs them.
**Next:** none planned — owner deploys and runs the Live smoke test in `docs/deployment.md`.
**Known, unaddressed:** Live integrations (Mozhi model, Telegram, Instagram, Claude runtime auth) are verified only on
the VPS by the owner, following `docs/deployment.md`.
