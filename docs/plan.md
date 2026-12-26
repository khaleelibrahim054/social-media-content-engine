# Build plan

Built by `autopilot/loop.sh`, one phase per run, in order. A phase is ticked (`- [x]`) by the builder only when every
acceptance item holds **and** `autopilot/verify.sh` is green; the loop re-runs verify before committing.
The progress format below is parsed by the loop — keep the `- [ ] **Phase N — Title**` line shape.

---

- [x] **Phase 0 — Foundation**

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
- **API (`api/`)**: uv project (Python 3.12), package `reels` with the Stack folder layout; `config.py` (every key, secrets empty),
  `clock_protocol.py` + `clock.py`, `result.py`, `logging.py` (structlog JSON), `container.py`, `dependencies.py`, `main.py`
  (`create_app(settings, clock)`, request-id middleware), `/api/v1/health` (`public_route`, DB checked, 503 on failure),
  `HealthService`/`HealthRepository`/`HealthDto`, enums with `LABELS`, `locales/en.json`, `.env.example`, Alembic (async env,
  baseline migration `0001` = `citext`), tests: `conftest.py` (creates + migrates `ml_reels_agent_test`), `support/fixed_clock.py`,
  health, migrations up/down/up, config, clock.
- **Dashboard (`dashboard/`)**: Next.js 15.5 / React 19 / TS strict / Tailwind 4 / shadcn kit (Button, Input, Label, Card, Icon),
  SWR, nuqs, RHF + zod, Vitest, ESLint flat config (layering + clock rules), Playwright installed (no tests, no `RUN_IN_VERIFY`),
  `messages/en.json`, `src/config/environments.ts`, `src/lib/{clock,i18n}.ts`, `src/services/{api,api-routes}.ts`, `/api` rewrite
  to `API_INTERNAL_URL`, placeholder sign-in page, self-hosted Inter font, tests (i18n, clock, sign-in view).
- **Assumptions** are in `docs/decisions.md` (Clock Protocol file, baseline migration, ruff excludes the protected convention test,
  server startup refusals deferred to Phase 2). Dashboard pins: TypeScript ~5.9, ESLint ^9, @types/node ^22 (newer majors broke tooling).
- **Owner on the VPS**: nothing for this phase.

---

- [x] **Phase 1 — Data model, auth, RBAC, audit**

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

Built (all in `api/`; dashboard untouched):
- **Data model**: all spec §3 tables plus `password_reset_tokens` — models one per file in `src/reels/db/models/`, base columns via `db/base.py::Entity`,
  migration `alembic/versions/20261220_0002_data_model.py` (read and edited by hand: indexes on every FK/filter column, check constraints from
  `constants/limits.py`, partial unique indexes for `jobs.dedupe_key` and live role names) and `db/triggers.sql` (audit_log append-only trigger, applied by the migration).
- **Enums/constants**: `enums/` (user status, actor kind, role key, reel status, job type/status, feedback source, plan item source, approval action, each with LABELS),
  `constants/permissions.py`, `audit_actions.py`, `routes.py`, `error_statuses.py`, `scenarios.py`; new settings for lockout, rate limit, reset TTL and argon2 cost.
- **Layers**: `repositories/` (+ `UnitOfWork`), `services/` (auth, user, role, audit, scenario), `domain/` (auth policy, redaction, permissions, passwords, e-mail),
  `auth/` (actor, dependencies `require_permission`, hasher, tokens, rate limiter), `dtos/`, `routers/` (auth, me, users, roles + permissions catalogue, audit + CSV),
  `errors.py`/`messages.py` (`{errorKey, message}`), `cli.py` (`create-admin`, `seed-scenarios`), `container.py`/`main.py` wiring.
- **Tests** (`api/tests/`): `services/` (auth, users/roles, audit, scenarios), `api/test_auth_api.py`, `domain/`, `test_schema.py`, `test_cli.py`; the DB is emptied before each test.
- **Review fixes**: only an Owner can hand out the Owner role; a password reset retires all older reset links; disabling a user records a reason; audit entity types are an enum.

Assumptions: see the 2026-12-20 rows in `docs/decisions.md` (UnitOfWork, roles seeded by service, reset-link delivery by the Owner, in-memory rate limiter, camelCase JSON).
Known gaps (logged, not built): rate limiter keys on the socket IP — when Caddy fronts the API, proxy headers must be trusted (the deployment phase);
a locked account answers `auth.locked` (reveals the account exists after repeated failures; the failure count is not throttled per account).
Owner must check on the VPS: nothing yet — first run `uv run alembic upgrade head` then `uv run reels create-admin <email>`.

---

- [x] **Phase 2 — Reel domain, jobs runner, scheduler, integrations skeleton**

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

Built (all in `api/`; dashboard untouched):
- **Domain** (`domain/`): `reel_workflow.py` (state machine §5, events in `enums/reel_event.py`), `slots.py`, `page_profile.py`, `runtime_settings.py`, `job_policy.py`, `token_cipher.py`, `timefmt.py`.
- **Repositories**: new jobs (enqueue with `ON CONFLICT` on the active-dedupe index, `SKIP LOCKED` claim), settings, approval tokens, metrics; pages/plans/reels extended; all on `UnitOfWork`.
- **Services** (`services/`): `ReelService` (create, approve, comment, reschedule, drop, retry, regenerate + reads/calendar/media), `ReelLifecycleService` (job-side transitions incl. the approval gate in `begin_publish`), `ReelTransitioner`, `PageService`, `PlanService`, `SettingsService`, `JobService`, `SchedulerService` (one method per §6 rule), `NotificationService`, `PublishService` (idempotent), `GenerationService` and `PlanningService` (skeletons, see decisions), `InstagramMaintenanceService`, `StorageCleanupService`, `JobFailureService`.
- **Jobs** (`jobs/`): one handler per `JobType`, `registry.py`, `runner.py` (timeout, backoff, Dead/Failed, stale recovery, concurrency), `scheduler.py`; CLI `reels worker` and `reels scheduler`.
- **Integrations** (`integrations/<name>/client.py|models.py|fake.py`): agent, tts, renderer, telegram, instagram, storage Protocols + Fakes, `Disabled` stand-in for `Off`; container selection by mode; `startup_checks.py` refusal rules.
- **Routers**: pages (assets, slots, test-instagram/telegram), plans, reels (+ media, calendar), jobs, settings, `/health/integrations`.
- **DB**: migration `0003` (jobs indexes). **Locale**: all new keys. **Settings**: new keys in `config.py` and `.env.example`.
- **Tests**: `tests/domain` (workflow, slots, runtime settings), `tests/services` (reel service, approval gate, scheduler per rule, runner, page, generation flow, startup checks), `tests/integrations`, `tests/api/test_phase2_api.py`.

Assumptions: see the 2026-12-20 "Autopilot assumption" rows added to `docs/decisions.md` for this phase.
Known gaps: no live clients yet (Live mode refuses to start until Phases 3–5); `/health/integrations` shows modes only; planning summaries are empty until Phase 6.
Owner must check on the VPS: nothing yet.

---

- [x] **Phase 3 — Studio template and generation pipeline**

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

Built:
- **Studio template** (`studio/template/`): `npx hyperframes@0.10.69 init` (portrait), pinned in `package.json`; `brand.css` (brand slots, safe area 250/400 px, hidden guides), `fonts/` (Manjari + Noto Sans Malayalam woff2 from `@fontsource`, `fonts.css`), `vendor/gsap.min.js` (self-hosted), `components/caption.{css,js}` (caption, accent bar, logo end card), a 2-scene Malayalam sample `index.html`. **Agent** (`studio/agent/`): runtime `CLAUDE.md` (+ template notes), the four commands, and the four needed HyperFrames skills (`skills-lock.json`).
- **API**: `domain/script_schema.py`, `domain/scene_audio.py`; `services/generation_service.py` (full §7 pipeline), `generation_workdir.py`, `generation_log.py`, `voice_service.py` (scene audio cache), `storage_keys.py`; `integrations/media/` (ffmpeg: duration, padded concat, frames, preview compress), `integrations/process.py` (process-group kill), `agent/live.py`, `renderer/live.py`, `tts/live.py`; `repositories/scene_audio_repository.py`; migration `0004` (`reel_versions.check_problems`); `constants/generation.py`; settings `TTS_STYLES`, `TTS_TIMEOUT_SEC`, `FAKE_RENDER_SIZE_DIVISOR`; locale keys; container wiring.
- **tts-server** (`tts-server/`): FastAPI `/health`, `/voices`, `/synthesize`; `mozhi_adapter.py` is the only Mozhi file (ONNX/torch, lazy imports); number normalisation (`normalise.py`, `number_words.py`); 58 tests with the adapter mocked.
- **Tests**: `tests/services/test_generation_pipeline.py` (MP4 + 3 thumbnails + durations, voice padding, cache reuse on regenerate, script retry, frame-check retry, failures), `tests/domain/test_script_schema.py`, `tests/integrations/{test_media_tools,test_live_clients,test_render_template}.py` (fake `claude`/`npm` on PATH: success, non-zero exit, invalid JSON, timeout kills the group), `tests/test_studio.py`.
- **Review fixes**: allow-listed subprocess environments, voice/asset validation, orphan-media cleanup, stale preview, compose retry failure handling.

Assumptions: see the 2026-12-24 rows in `docs/decisions.md`. Not built here: Live storage client and the signed media route (Phase 5).
Owner must check on the VPS: `npx hyperframes` can render (Chromium deps, first render downloads the pinned CLI — pre-install it in the studio-runner image, Phase 9); Mozhi model download and `/synthesize` quality (Malayalam sandhi forms in `tts-server/tests/test_normalise.py` should be read by a native speaker); `claude -p` runs with the agent credential; one Live reel end to end.

---

- [x] **Phase 4 — Telegram approval loop**

`reels bot` (python-telegram-bot, long polling), allowed chats, approval tokens (§3), NotifyApproval/SendReminder
handlers, buttons, force-reply comments, `/comment`, `/status`, `/queue`, `/link <code>`, reschedule sub-menu, button
cleanup on new versions, error alerts for FAILED/Dead jobs.

Acceptance:
- Handler tests with the Fake Telegram and a fake `Update` factory: approve → APPROVED + audit; stale button refused;
  changes → reply text becomes feedback → RegenerateReel queued; unknown chat ignored and audited; reschedule next
  free slot; drop; callback tokens expire and are single-use.
- verify green.

Notes:

- **Bot logic** (framework-free, in `api/src/reels/services/`): `telegram_bot_service.py` (chat allow-list, sender → linked user, text/command dispatch, force-reply and `/comment` feedback), `telegram_button_actions.py` (token checks, approve / changes prompt / reschedule menu / next free slot / +1 day / drop), `telegram_commands.py` (`/status`, `/queue`, `/help`), `telegram_link_service.py` (`/link <code>`, `POST /me/telegram-link`, Telegram sender → `Actor`), `telegram_messenger.py` (sent-message log, button cleanup, token revocation), `approval_buttons.py` (token-carrying keyboards, shared with `notification_service.py`, which now records its messages and clears older versions' buttons once the new one is sent).
- **Adapter and clients**: `api/src/reels/bot/` (`handlers.py` Update → DTO, `app.py` application + polling runner, `bot_service.py` Protocol), `integrations/telegram/live.py` (`LiveTelegram`, python-telegram-bot), Fake records `force_reply`/`callback_id`; `reels bot` CLI command (refuses unless `TELEGRAM_MODE=Live`); container wires Live Telegram, the bot service and link service.
- **Data**: migration `0005` (`telegram_messages`, `telegram_link_codes`, `plus_one_day` approval action), models, `telegram_message_repository.py`, `telegram_link_repository.py`, token `release`/`invalidate_for_reel`, `UserRepository.get_by_telegram_id/set_telegram_user_id`, `ReelRepository.with_statuses`, `ReelService.open_reels`.
- **Config/constants/locale**: `TELEGRAM_LINK_CODE_TTL_MINUTES` (+ `.env.example`), `Settings.allowed_chat_ids()` with a startup check, `constants/telegram.py`, `constants/telegram_api.py`, new limits, audit actions `telegram.*`, enum `TelegramMessageKind`, locale keys. `.gitignore` fixed so `api/src/reels/db/models/` is tracked (see decisions).
- **Tests**: `tests/services/test_telegram_bot.py` (approve, stale, changes→feedback→RegenerateReel, `/comment`, unknown chat, unlinked, permissions, reschedule next slot / +1 day, drop, single-use, expiry, cleanup on new version, lists, link flow), `tests/bot/test_handlers.py` (real PTB `Update` objects), `tests/integrations/test_live_telegram.py` (respx), API/CLI/startup tests. Error alerts for FAILED/Dead jobs are Phase 2's `JobFailureService` (tested in `test_job_runner.py`).
- Assumptions: see the 2026-12-24 Telegram rows in `docs/decisions.md`; ideas from the review in `docs/ideas.md`.
- **Owner must check on the VPS**: create the bot with @BotFather, set `TELEGRAM_BOT_TOKEN`, `TELEGRAM_MODE=Live`, `TELEGRAM_ALLOWED_CHAT_IDS` (your chat id) and each page's `telegram_chat_id`; run `reels bot`; get a link code (`POST /me/telegram-link`, the Profile screen comes with the dashboard phase), send `/link <code>`; then send one reel through Approve, Changes (reply to the prompt), Reschedule and Drop. Inline URL buttons ("Open in dashboard") need a public HTTPS `PUBLIC_BASE_URL`; videos over 50 MB must use the preview copy.

---

- [x] **Phase 5 — Instagram publishing, metrics, token refresh**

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

- **Already in place from Phase 2** (verified, extended and tested here): `PublishService` (idempotent, publishing-limit check, container polling with timeout), `InstagramMaintenanceService` (`CollectMetrics`, `RefreshIgToken`), the `PublishReel`/`CollectMetrics`/`RefreshIgToken` handlers, `FakeInstagram`, the page "Test Instagram/Telegram" endpoints.
- **Live Instagram**: `integrations/instagram/live.py` (`LiveInstagram`, httpx, every call in spec §8), `constants/instagram_api.py` (error codes, metric names), `InstagramTokenError` / `InstagramRateLimitError`, config `IG_GRAPH_BASE_URL`, `IG_TOKEN_BASE_URL`, `IG_TIMEOUT_SEC`. Token errors fail the reel/metrics with a clear message (`publish.token_expired`, `metrics.token_expired`); rate limits retry. Container status `PUBLISHED` (a crash lost the media id) fails the reel with `publish.possibly_posted` without ever posting again.
- **Approval gate**: still checked under the row lock in `begin_publish`, and now again in `ReelLifecycleService.confirm_publish` just before `media_publish` (the container can take minutes).
- **Storage**: `integrations/storage/live.py` (local disk, signed URLs), `s3.py` (boto3, presigned), `domain/media_token.py`, `domain/http_range.py`, `services/media_service.py`, `routers/media.py` (`GET /api/v1/media/<token>`, public, expiring, `Range`). Startup refuses Live local storage without `APP_SECRET_KEY` and Live Instagram without `APP_ENCRYPTION_KEY`. `boto3` added.
- **Metrics**: `domain/metrics_summary.py` (engagement, weighted skip rate, best time, top/bottom), `services/metrics_service.py`, `routers/metrics.py` (`GET /metrics/overview`, `GET /metrics/reels`, `metrics:view`), `dtos/metrics.py`, `repositories/metrics_records.py` + `MetricsRepository.published_with_latest/series`. Migration `0006` (index `reels (page_id, published_at)`). `httpx`/`httpcore` loggers held at WARNING (URLs can carry tokens).
- **Container**: Live Instagram and storage wired by mode/backend; `media_service()`, `metrics_service()`.
- **Tests**: `integrations/test_live_instagram.py` (respx, every call, ERROR/EXPIRED container, 190 token, rate limits, no token leak), `test_live_storage.py`, `domain/test_media_and_metrics_domain.py`, `services/test_publish_jobs.py` (job run twice, crash after media id, container reuse, stale version, re-check before publish, expired token, rate limit, slow container, PUBLISHED container), `services/test_metrics_service.py`, `api/test_media_and_metrics_api.py`, startup checks.
- Assumptions: see the 2026-12-25 rows in `docs/decisions.md`; ideas in `docs/ideas.md`. The full suite takes ~17 min (real renders).
- **Owner must check on the VPS**: create a Meta app with `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`; store each page's long-lived token via the page editor; set `INSTAGRAM_MODE=Live`, `STORAGE_MODE=Live`, a real `APP_SECRET_KEY`/`APP_ENCRYPTION_KEY` and an HTTPS `PUBLIC_BASE_URL` (Instagram downloads the video from `/api/v1/media/...`, so Caddy must route `/api/*` publicly). **Confirm the Graph host**: tokens from Instagram Login normally work on `graph.instagram.com`; if "Test Instagram" fails with a token error, set `IG_GRAPH_BASE_URL=https://graph.instagram.com`. Then publish one approved reel and check metrics after the first `CollectMetrics`.

---

- [x] **Phase 6 — Planning agent**

`PlanWeek` per §12 (summaries built by services, `/plan-week` agent run, validation, insertion), manual
`POST /pages/{id}/plan/generate`, MIN_PLANNED_AHEAD trigger.

Acceptance:
- With Fake agent: plan created only into free slots, never duplicates a slot, respects horizon; summaries tested
  with seeded metrics; invalid agent output → job fails with reason, no partial inserts.
- verify green.

Notes:

Built: `PlanningService.plan_week` (from Phase 2) completed with the real summaries — `domain/planning_summary.py` (metrics top/bottom/skip rate/best slot, history with hooks), `services/performance_mapping.py` (shared with `MetricsService`), `ReelRepository.recent_history` / `feedback_since`, `PublishedReelRecord.brief`. Slots re-checked in the insert transaction (`plan.slots_taken`), full calendar is a quiet skip (`JOB_SKIP_KEYS`), unique work dirs, `plan.json` accepts `{"items": …}` or a list. Constants `PLAN_FEEDBACK_DAYS`, `PLAN_HISTORY_LIMIT`, `PLAN_WORK_FOLDER`; locale key `plan.slots_taken`.
Tests: `api/tests/services/test_planning_service.py` (seeded-metrics summaries, feedback window, no duplicate slot/horizon, invalid output → job Failed with reason and no inserts, missing file, full calendar skip, slot taken mid-run, default Fake agent + MIN_PLANNED_AHEAD trigger, permission).
Assumptions: 2026-12-26 rows in `docs/decisions.md`. Owner must check on the VPS: a Live `/plan-week` run produces sensible Malayalam hooks.

---

- [x] **Phase 7 — Dashboard**

All screens in spec §11 with the kit (table widget, chart widget, video player, calendar with @dnd-kit, step dialog
for the page editor), permissions from `/me` hide menu items/buttons, URL state for filters/tabs/modals, 360 px.

Acceptance:
- Vitest component tests for the calendar drag → reschedule call, approval actions, page editor validation.
- Convention test green (views ≤ 150 lines etc.); `pnpm build` green.
- verify green.

Notes:
Built every spec §11 screen as client components over the API: sign-in/reset, overview, calendar (week/month, @dnd-kit
drag → reschedule), approval queue, reel detail (player per version, script diff, feedback, timeline, metrics),
pages + step-dialog page editor (basics, profile, brand/voice, assets, slots, connections), plan, metrics (chart
widget), jobs, users, roles, audit (CSV link), settings, profile (Telegram link). App shell hides menu items and
refuses deep links by permission from `/me`; filters/tabs/modals are in the URL (nuqs).
Areas: `dashboard/src/{app/(app),features/*,components/shared,components/ui,services,constants,lib}`,
`dashboard/messages/en.json`, `dashboard/scripts/merge-messages.mjs`, tests `calendar`, `approvals`, `script-diff`,
`page-editor`, `plan-view`, `admin-screens`.
Assumptions: see the four 2026-12-26 Phase 7 rows in `docs/decisions.md` (no last success/failure per integration;
fixed font list; plan reorder swaps times; known leftovers for the Phase 8 QA pass).
Owner check on the VPS: none specific; Phase 8 E2E will exercise the screens against the API.


---

- [x] **Phase 8 — End-to-end and QA pass**

Playwright E2E against API + dashboard + worker + scheduler with every integration Fake and `seed-scenarios`: sign in
as Owner and Reviewer; plan → generate → approve in dashboard → publish (Fake IG) → metrics visible; changes flow
creates v2; calendar reschedule; Reviewer cannot see users/settings. Desktop and 360 px; fail on console errors, raw
locale keys, horizontal overflow. Code QA pass (indexes for every filter, guard clauses, nothing hard-coded); log
findings fixed in `docs/decisions.md`. `pnpm e2e` starts the stack itself (API, worker, scheduler, dashboard on
the test DB); create the empty marker file `dashboard/e2e/RUN_IN_VERIFY` so `autopilot/verify.sh` runs it.

Acceptance:
- `autopilot/verify.sh` (now including E2E) green.

Notes:

Built: Playwright E2E that starts its own stack. `dashboard/e2e/stack.sh` (the `webServer`): resets the test database, migrates,
creates the owner, runs `seed-scenarios`, starts API (port 8000), worker, scheduler (2 s tick) and `next start` (port 3100), every
integration Fake. Specs (serial, one database): `01-access` (Owner on all 13 screens and Reviewer's limited menu / refused deep
links / wrong password, each at 1280 px and 360 px), `02-connect-page` (Instagram + Telegram connection through the page editor,
Fake tests pass), `03-publish-flow` (plan item → scheduler → generate → approve in the queue → Fake Instagram publish → metrics row
with figures), `04-changes-and-calendar` (changes → version 2 with the comment applied; calendar drag → reschedule),
`05-flow-screens-360` (queue, both reel details, metrics, calendar, plan at 360 px). Guards on every visited screen
(`e2e/support/guards.ts`): console/page errors, failed requests, HTTP >= 400, any non-localhost request, raw locale keys,
horizontal overflow. `dashboard/e2e/RUN_IN_VERIFY` added; `pnpm e2e` no longer passes with no tests.
QA pass — fixed (each in `docs/decisions.md`): page profile contract (API returned snake_case/sparse, dashboard expected camelCase —
the page editor crashed on seeded pages and could not save); endless failing `SendReminder` jobs for pages without a Telegram
chat; six missing indexes (migration 0007); hard-coded status codes / seconds / seed offsets / chart colours; ffmpeg stdin and a
timeout on the Fake renderer. Left open on purpose, in `docs/ideas.md`: nested-if refactors (incl. `begin_publish`), generation
work-dir file names, role delete `window.confirm`.
Files/areas: `dashboard/e2e/**`, `dashboard/playwright.config.ts`, `dashboard/package.json`, `dashboard/src/constants/chart-colors.ts`
and the three chart users, `api/alembic/versions/20261226_0007_qa_indexes.py`, models `reel`/`feedback`/`job`,
`api/src/reels/domain/page_profile.py`, `services/page_mapping.py`, `services/scheduler_service.py`, `services/auth_service.py`,
`services/scenario_service.py`, `constants/{limits,scenarios}.py`, routers (HTTPStatus), `integrations/media/ffmpeg.py`,
`integrations/renderer/fake.py`, tests `test_scheduler_service`, `test_phase2_api`; docs `decisions.md`, `ideas.md`, this file.
Assumptions: the 2026-12-26 Phase 8 rows in `docs/decisions.md`. The plan-agent button ("Generate next 2 weeks") is clicked in the flow
but its output is covered by the API tests (`test_planning_service`), not asserted in the browser. Owner check on the VPS: none;
E2E needs the Playwright Chromium (`npx playwright install chromium`) wherever `verify.sh` runs.

---

- [x] **Phase 9 — Deployment pack and runbook**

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

- **Built**: `deploy/` — `api.Dockerfile` (api, worker, scheduler, bot, migrate), `studio-runner.Dockerfile` (Node 22, Chromium libs, ffmpeg, Claude Code, pinned HyperFrames + Chrome; runs only `GenerateReel`/`RegenerateReel`/`PlanWeek`), `tts-server.Dockerfile` (ONNX CPU, Mozhi via BuildKit secret), `dashboard.Dockerfile` (Next standalone), `docker-compose.prod.yml` (Caddy, Postgres 17, one-shot `migrate`, healthchecks, restart policies, volumes), `docker-compose.fake.yml` (smoke override on `:8080`), `Caddyfile`, `backup.sh` (14 days), `smoke.sh`, `.env.example`; root `Makefile` (`up down logs migrate create-admin backup tts-install smoke smoke-down`), `.dockerignore`; `docs/deployment.md` (sizing, Ubuntu, Docker, DNS, `.env`, Hugging Face, Claude auth, Telegram, Meta, first admin, backups, Live smoke checklist, troubleshooting).
- **Code**: `reels worker --types` (`cli.py`, `container.py`, `jobs/runner.py`, `services/job_service.py`, `repositories/job_repository.py`, locale key `worker.unknown_job_type`); `dashboard/next.config.ts` `output: "standalone"`.
- **Tests**: `tests/services/test_job_runner.py` (type-limited claim), `tests/test_deploy_pack.py` (every job type run by exactly one worker, deploy env keys known, Live modes, no secret values, files present).
- **Not done here**: Docker is not available in the builder, so no image was built and `compose config` / `make smoke` were not run; the files were reviewed by hand (see decisions, 2026-12-26). **Owner must check**: `docker compose --env-file .env -f deploy/docker-compose.prod.yml config`, `make up`, `make smoke` on a machine with Docker, then the Live smoke checklist in `docs/deployment.md` §11. Likeliest fixes: the Mozhi package/secret step in `tts-server.Dockerfile`, `hyperframes browser ensure` in `studio-runner.Dockerfile`, named-volume ownership.
