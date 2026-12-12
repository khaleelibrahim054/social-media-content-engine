# Build plan

Built by `autopilot/loop.sh`, one phase per run, in order. A phase is ticked (`- [x]`) by the builder only when every
acceptance item holds **and** `autopilot/verify.sh` is green; the loop re-runs verify before committing.
The progress format below is parsed by the loop — keep the `- [ ] **Phase N — Title**` line shape.

---

- [ ] **Phase 0 — Foundation**

Scaffold `api/` (uv project, package `reels` under `src/`, FastAPI app factory, `config.py`, `clock.py`, container,
`/health`, structlog, ruff + mypy + pytest config, Alembic wired to async engine, test DB fixture that creates
`ml_reels_agent_test` and runs migrations) and `dashboard/` (pnpm, Next.js 15, TS strict, Tailwind 4, shadcn/ui init,
SWR, nuqs, Vitest, ESLint with layering + clock rules, Playwright installed but no tests yet, `messages/en.json`,
`src/config/environments.ts`, `src/lib/clock.ts`, `src/lib/i18n.ts`, `src/services/api.ts` + `api-routes.ts`,
`/api` rewrite to `API_INTERNAL_URL`). `.env.example` in both. Settings include `DATABASE_URL` and `TEST_DATABASE_URL` (the builder container provides
both, pointing at the `db` service). `docs/ideas.md` already exists.

Acceptance:
- `autopilot/verify.sh` green, including both convention tests (already in place — do not edit them except the
  marked settings blocks, and log any settings change).
- `uv run uvicorn reels.main:app` serves `/api/v1/health` → `{"status":"ok"}` (DB checked); a test covers it.
- `pnpm build` succeeds; the dashboard root renders a placeholder sign-in page using the kit.

Notes:

---

- [ ] **Phase 1 — Data model, auth, RBAC, audit**

All tables from spec §3 with models (one per file), repositories, Alembic migration(s), indexes, check constraints
from `Limits`, audit trigger (`db/triggers.sql` applied by migration). Auth per CLAUDE.md (argon2, sessions, CSRF,
lockout, rate limit on login, reset tokens SHA-256). RBAC with constants + seeded roles (Owner, Reviewer). Audit
service. CLI: `create-admin`, `seed-scenarios` (refuses on servers; scenarios: 1 page "[Claude QA] Thrissur Bakes"
with slots and plan items; reels in every status). Routers: auth, me, users, roles, permissions catalogue, audit (+CSV).

Acceptance:
- Service tests: login ok/wrong/unknown/locked/disabled, session revocation on disable & permission change, CSRF
  required on writes, reset token single-use + expiry, Owner gets new permissions automatically, audit append-only
  (repository has no update/delete; raw SQL UPDATE fails via trigger).
- Migration up/down/up works on the test DB.
- verify green.

Notes:

---

- [ ] **Phase 2 — Reel domain, jobs runner, scheduler, integrations skeleton**

`domain/reel_workflow.py` (state machine §5), `domain/slots.py`, `ReelService` (approve, comment, reschedule, drop,
retry, regenerate, create from plan item), `PageService`, `PlanService`, `SettingsService` (app_settings with config
defaults). Outbox runner + scheduler per §6 (all job handlers exist; generation/publish handlers may call integration
Protocols that only have Fake implementations at this point). All six integration Protocols + Fakes + container
selection by mode + startup refusal rules. Routers: pages (incl. assets, slots), plans, reels, calendar, jobs, settings.

Acceptance:
- Unit tests: every legal and illegal transition; approve stale version refused; publish refused unless current
  version approved (**approval-gate test**); slot finder (week wrap, taken slots, timezone); scheduler tick enqueues
  the right jobs with dedupe given a `FixedClock` (one test per scheduler rule in §6); runner: SKIP LOCKED (two
  concurrent runners never take the same job), retry/backoff, Dead after max attempts.
- Startup with `APP_ENV=Production` and any Fake mode fails with a clear message (test).
- verify green.

Notes:

---

- [ ] **Phase 3 — Studio template and generation pipeline**

`studio/template/`: HyperFrames project via `npx hyperframes init` (pin the version), adapted to 1080×1920 @ 30 fps
with brand CSS variables, self-hosted Malayalam fonts (copy woff2 files from the npm packages
`@fontsource/noto-sans-malayalam` and `@fontsource/manjari` into `fonts/`), a caption component, logo end card, safe
area guides (top 250 px, bottom 400 px). Install the HyperFrames agent skills into `studio/agent/`
(`npx skills add heygen-com/hyperframes` run there) and copy `docs/references/runtime-agent/` into `studio/agent/`.
Script schema + validation; the full `GenerateReel` / `RegenerateReel` pipeline (§7) with scene audio cache, ffmpeg
helpers (concat, duration, frames, preview compress), storage writes, version rows. Live `agent` (claude subprocess
with timeout + process-group kill) and Live `renderer` (HyperFrames CLI). TTS Live client (HTTP to tts-server).
`tts-server/` service (FastAPI, adapter for Mozhi, number normalisation, `/health`, `/voices`, `/synthesize`).

Acceptance:
- With all Fakes: a reel goes PLANNED → GENERATING → AWAITING_APPROVAL with a real MP4 produced by the Fake renderer
  (ffmpeg), 3 thumbnails, version 1; a comment → REGENERATING → v2 with only changed scenes re-synthesised (cache test).
- Integration test (marker `render`, run by verify when `npx` and Chromium exist): render `studio/template` with a
  2-scene Malayalam sample to MP4; extract a frame; assert size 1080×1920 and duration within ±0.2 s.
- tts-server tests with the Mozhi adapter mocked; number normalisation tests (e.g. 150 → നൂറ്റമ്പത്).
- Live agent runner tested with a fake `claude` executable on PATH (timeout, non-zero exit, invalid JSON).
- verify green.

Notes:

---

- [ ] **Phase 4 — Telegram approval loop**

`reels bot` (python-telegram-bot, long polling), allowed chats, approval tokens (§3), NotifyApproval/SendReminder
handlers, buttons, force-reply comments, `/comment`, `/status`, `/queue`, `/link <code>`, reschedule sub-menu, button
cleanup on new versions, error alerts for FAILED/Dead jobs.

Acceptance:
- Handler tests with the Fake Telegram and a fake `Update` factory: approve → APPROVED + audit; stale button refused;
  changes → reply text becomes feedback → RegenerateReel queued; unknown chat ignored and audited; reschedule next
  free slot; drop; callback tokens expire and are single-use.
- verify green.

Notes:

---

- [ ] **Phase 5 — Instagram publishing, metrics, token refresh**

Live Instagram client (httpx) per §8, Fake account, `PublishReel` (idempotent, publishing-limit check, container
polling with timeout), `CollectMetrics`, `RefreshIgToken`, page "Test Instagram/Telegram" endpoints, signed public
media URL route for `STORAGE_BACKEND=local`.

Acceptance:
- respx tests for every Graph call (success, ERROR container, expired token, rate limit).
- Idempotency: publish job run twice → one media; crash after `media_publish` → retry does not publish again.
- Approval gate re-checked inside the publish transaction (test: version changes between enqueue and run → refused).
- Metrics snapshots stored; derived engagement computed in the service, not stored.
- verify green.

Notes:

---

- [ ] **Phase 6 — Planning agent**

`PlanWeek` per §12 (summaries built by services, `/plan-week` agent run, validation, insertion), manual
`POST /pages/{id}/plan/generate`, MIN_PLANNED_AHEAD trigger.

Acceptance:
- With Fake agent: plan created only into free slots, never duplicates a slot, respects horizon; summaries tested
  with seeded metrics; invalid agent output → job fails with reason, no partial inserts.
- verify green.

Notes:

---

- [ ] **Phase 7 — Dashboard**

All screens in spec §11 with the kit (table widget, chart widget, video player, calendar with @dnd-kit, step dialog
for the page editor), permissions from `/me` hide menu items/buttons, URL state for filters/tabs/modals, 360 px.

Acceptance:
- Vitest component tests for the calendar drag → reschedule call, approval actions, page editor validation.
- Convention test green (views ≤ 150 lines etc.); `pnpm build` green.
- verify green.

Notes:

---

- [ ] **Phase 8 — End-to-end and QA pass**

Playwright E2E against API + dashboard + worker + scheduler with every integration Fake and `seed-scenarios`: sign in
as Owner and Reviewer; plan → generate → approve in dashboard → publish (Fake IG) → metrics visible; changes flow
creates v2; calendar reschedule; Reviewer cannot see users/settings. Desktop and 360 px; fail on console errors, raw
locale keys, horizontal overflow. Code QA pass (indexes for every filter, guard clauses, nothing hard-coded); log
findings fixed in `docs/decisions.md`. `pnpm e2e` starts the stack itself (API, worker, scheduler, dashboard on
the test DB); create the empty marker file `dashboard/e2e/RUN_IN_VERIFY` so `autopilot/verify.sh` runs it.

Acceptance:
- `autopilot/verify.sh` (now including E2E) green.

Notes:

---

- [ ] **Phase 9 — Deployment pack and runbook**

`deploy/`: Dockerfiles — `api` (one image for api/worker/scheduler/bot), `studio-runner` (worker image plus Node 22,
Chromium deps, ffmpeg, Claude Code CLI, HyperFrames skills; runs the `GenerateReel`/`RegenerateReel`/`PlanWeek`
queues), `tts-server`, `dashboard` (Next standalone). `docker-compose.prod.yml` (Caddy with automatic HTTPS for
`PUBLIC_BASE_URL`, Postgres 17 with volume, named volumes for storage/work/models, healthchecks, restart policies,
migrations as a one-shot service), `deploy/backup.sh` (nightly pg_dump, 14 days), `Makefile` (`up`, `down`,
`logs`, `migrate`, `create-admin`, `backup`, `smoke`). `docs/deployment.md`: VPS size (CPU-only ONNX TTS needs
≥ 8 GB RAM; recommend 4 vCPU / 16 GB / 80 GB SSD), Ubuntu setup, Docker install, DNS, clone, `.env` from example,
Hugging Face terms + `HF_TOKEN` + model download command, Claude Code auth (`claude setup-token` →
`CLAUDE_CODE_OAUTH_TOKEN`, or `ANTHROPIC_API_KEY`), Telegram bot via @BotFather + chat id, Meta app + Instagram
professional account + long-lived token, first admin, a **Live smoke test** checklist (TTS sample, render sample,
Telegram message, Instagram test-connection, one reel end to end) and troubleshooting.

Acceptance:
- `docker compose -f deploy/docker-compose.prod.yml config` validates; all Dockerfiles build in the builder container
  if Docker is available there, otherwise `hadolint`-style review logged and the build left for the VPS.
- `make smoke` runs against Fake mode locally (compose override `deploy/docker-compose.fake.yml`).
- verify green.

Notes:
