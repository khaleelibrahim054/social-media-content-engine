# ml-reels-agent — product specification

The source of truth for what to build. Anything not here goes to `docs/ideas.md`.

## 1. What it does

1. The owner registers one or more **Pages** (an Instagram professional account + its brand profile).
2. Each page has an optional **plan** of reels. If the plan is empty or used up, the **planning agent** creates the
   next two weeks of reels from the page profile, posting slots, past metrics and past feedback.
3. Ahead of each reel's slot the **generator** makes a version:
   script (Claude) → Malayalam voice per scene (Mozhi) → HyperFrames composition timed to the audio (Claude) →
   MP4 render → stored → sent to the owner on **Telegram** with buttons.
4. The owner taps **Approve**, **Changes** (then types a comment), **Reschedule** or **Drop**. The same actions exist
   in the dashboard.
5. *Changes* stores the comment and regenerates a new version, applying **all** feedback so far (latest wins). Unchanged
   scenes reuse their audio.
6. At the slot time an **approved** reel is published to Instagram as a Reel. Never an unapproved one.
7. Metrics are collected periodically and shown in the dashboard; a summary feeds the next plan.

## 2. Roles and permissions

Roles live in the DB, editable on screen. Seeded roles:

| Role | Permissions |
| ---- | ----------- |
| Owner | everything (automatically) |
| Reviewer | `pages:view`, `reels:view`, `reels:approve`, `reels:comment`, `metrics:view` |

Permission keys (constants): `pages:view`, `pages:manage`, `plans:manage`, `reels:view`, `reels:approve`,
`reels:comment`, `reels:reschedule`, `reels:drop`, `reels:regenerate`, `reels:publish_retry`, `metrics:view`,
`users:manage`, `roles:manage`, `audit:view`, `settings:manage`.

A user may link their Telegram account (store `telegram_user_id`); the bot acts as that user and their permissions
apply. Only chats listed in `TELEGRAM_ALLOWED_CHAT_IDS` are answered; everything else is ignored and audited.

## 3. Data model

All tables: `id uuid (v7) pk`, `created_at`, `updated_at`, `deleted_at`. Indexes on every FK and filter column.

- **users** — email (unique, citext), name, password_hash, status (`Invited|Active|Disabled`), failed_logins,
  locked_until, telegram_user_id (unique, nullable).
- **roles**, **role_permissions** (role_id, permission_key), **user_roles** (user_id, role_id).
- **sessions** — user_id, token_hash (SHA-256), csrf_token, expires_at, last_seen_at, ip, user_agent.
- **audit_log** (append-only, DB trigger blocks UPDATE/DELETE) — actor_user_id (nullable = system), actor_kind
  (`user|system|telegram`), action (enum key), entity_type, entity_id, data jsonb (secrets redacted), reason.
- **pages** — name, slug (unique), timezone (IANA, default `Asia/Kolkata`), profile jsonb (see §4), ig_user_id,
  ig_access_token (encrypted with `APP_ENCRYPTION_KEY`, Fernet), ig_token_expires_at, telegram_chat_id, active bool.
- **posting_slots** — page_id, weekday (0–6), local_time, active. (e.g. Mon/Wed/Fri 19:30)
- **plan_items** — page_id, title, goal, hook, length_sec, topic, scheduled_at (nullable = "next free slot"),
  source (`Owner|Agent`), used bool.
- **reels** — page_id, plan_item_id, title, brief jsonb, status (enum §5), scheduled_at (tz-aware), current_version
  int, approved_version int null, approved_by, approved_at, reminder_sent_at, ig_container_id, ig_media_id,
  permalink, published_at, publish_key (unique, = `reel_id:version`), last_error, last_error_at.
  Index: (status, scheduled_at), (page_id, scheduled_at).
- **reel_versions** — reel_id, version (unique per reel), script jsonb, caption, hashtags, durations jsonb,
  video_key, preview_key (≤ 48 MB copy for Telegram), thumbnail_key, size_bytes, duration_sec, changes_summary,
  generation_log_key, created_by (user/system).
- **scene_audio_cache** — hash (unique: sha256 of voice+emotion+style+text+tts model version), audio_key,
  duration_sec.
- **feedback** — reel_id, version, user_id, source (`Telegram|Dashboard`), comment, applied_in_version (nullable).
- **approval_tokens** — token (random 16 chars, unique), reel_id, version, action, expires_at, used_at. (Telegram
  callback data carries only `a:<token>`.)
- **jobs** (outbox) — type (enum), payload jsonb, status (`Queued|Running|Done|Failed|Dead`), run_after, attempts,
  max_attempts, locked_by, locked_at, last_error, dedupe_key (unique where status in Queued/Running).
- **metric_snapshots** — reel_id, taken_at, views, reach, likes, comments, shares, saved, reels_skip_rate,
  raw jsonb. Index (reel_id, taken_at).
- **app_settings** — key (unique), value jsonb — runtime-editable settings (see §9) with defaults from config.

## 4. Page profile (pages.profile)

```json
{
  "about": "Home bakery in Thrissur, custom cakes and Kerala snacks",
  "audience": "Young families in Thrissur, 22–40",
  "tone": "warm, playful, conversational Malayalam",
  "allow_manglish_words": true,
  "brand": { "primary": "#C2410C", "secondary": "#FEF3C7", "font": "Manjari" },
  "voice": { "name": "Thara", "default_emotion": "happy", "style": null },
  "cta": "ഇപ്പോൾ തന്നെ DM ചെയ്യൂ",
  "content_pillars": ["offers", "behind the scenes", "recipes"],
  "do_not": ["political topics", "competitor names"],
  "hashtags_base": ["#thrissur", "#keralafood"],
  "reel_length_sec": { "min": 20, "max": 40 },
  "assets": ["logo.png", "shop-front.jpg"]
}
```

Validated by a Pydantic model. Voice, emotion and font are **picked from lists** (voices/emotions from
`TTS_VOICES` / `TTS_EMOTIONS` settings; fonts from the fonts present in `studio/template/fonts`). Brand assets are
uploaded through the dashboard into storage under `pages/<page_id>/assets/`.

## 5. Reel state machine (`domain/reel_workflow.py`)

```
PLANNED ──generate──► GENERATING ──ok──► AWAITING_APPROVAL ──approve──► APPROVED ──slot──► PUBLISHING ──ok──► PUBLISHED
   │                      │fail             │    │changes                    │                 │fail
   │                      ▼                 │    ▼                           │                 ▼
   │                   FAILED ◄─────────────┼─ CHANGES_REQUESTED ─► REGENERATING ─ok─► AWAITING_APPROVAL
   │                      │retry            │                         │fail → FAILED
   └──drop──► DROPPED ◄───┴─────────────────┘ (drop allowed from any state before PUBLISHING)
```

Rules (each one a service test):
- Only `ReelWorkflow.transition(reel, event, actor)` changes status; illegal transitions return `Err`.
- **Approve** applies to a specific version and only when that version is the current one. Approving an old version
  (stale Telegram button) is refused with `reels.approve.stale_version`.
- A new version (after changes) clears `approved_version`.
- **Publish** requires `status == APPROVED` and `approved_version == current_version`. Checked again inside the
  publish job, inside the transaction that sets `PUBLISHING`.
- FAILED keeps `last_error`; *Retry* returns it to the step that failed (GENERATING/REGENERATING/PUBLISHING).
- Reschedule allowed in PLANNED, GENERATING, AWAITING_APPROVAL, CHANGES_REQUESTED, REGENERATING, APPROVED, FAILED.

## 6. Jobs and scheduler

Job types: `PlanWeek`, `GenerateReel`, `RegenerateReel`, `NotifyApproval`, `SendReminder`, `PublishReel`,
`CollectMetrics`, `RefreshIgToken`, `CleanupStorage`.

**Runner** (`reels worker`): loops; claims one due job with `FOR UPDATE SKIP LOCKED`; runs it with a per-type timeout;
on failure retries with exponential backoff (`JOB_BACKOFF_BASE_SEC`, `max_attempts` per type), then `Dead` + reel
`FAILED` + Telegram error message. Concurrency per type from settings (`GENERATE_CONCURRENCY` default 1).

**Scheduler** (`reels scheduler`) ticks every `SCHEDULER_TICK_SEC` (30) and enqueues with dedupe keys:
- PLANNED reels with `scheduled_at - GENERATE_LEAD_HOURS (24) <= now` → `GenerateReel`.
- APPROVED reels with `scheduled_at <= now` → `PublishReel`.
- AWAITING_APPROVAL with `scheduled_at - REMIND_BEFORE_HOURS (3) <= now` and no reminder yet → `SendReminder`.
- AWAITING_APPROVAL/CHANGES_REQUESTED past `scheduled_at` → `SendReminder` saying the slot was missed, with buttons
  *Next free slot* / *Pick time in dashboard* / *Drop*. When approved after its slot passed, behaviour follows setting
  `LATE_APPROVAL_POLICY` = `NextFreeSlot` (default) | `Immediately`.
- Per page, when fewer than `MIN_PLANNED_AHEAD` (3) future unused plan items/reels exist, or on `PLAN_WEEKDAY`
  (Sunday) → `PlanWeek` (dedupe per page per day).
- PUBLISHED reels younger than `METRICS_WINDOW_DAYS` (30), every `METRICS_INTERVAL_HOURS` (6) → `CollectMetrics`.
- Pages whose token expires within `IG_TOKEN_REFRESH_DAYS` (10) → `RefreshIgToken`.
- Plan items with no reel and a slot inside the generate horizon become reels (PLANNED) with that slot.

Slot assignment (`domain/slots.py`): next active posting slot of the page (in its timezone) not taken by another
non-dropped reel. Pure function, fully unit-tested incl. DST-free zones and week wrap.

## 7. Generation pipeline (`GenerateReel` / `RegenerateReel`)

Each run works in a fresh dir `WORK_DIR/<reel_id>/v<n>/`, created by copying `studio/template/` and `studio/agent/`.
Inputs written as files: `page.json`, `brief.json`, `feedback.json` (all comments, oldest first),
`previous/script.json` + `previous/composition/` (regenerate only), `assets/` (page assets), `voices.json`.

1. **Script** — `agent.run("/write-script", workdir)` → `script.json`. Validated against `domain/script_schema.py`
   (below). Invalid → one retry with the validation error appended to `agent_errors.txt`; still invalid → fail.
2. **Voice** — for each scene, hash (voice, emotion, style, text, `TTS_MODEL_VERSION`); cache hit → reuse audio; miss
   → `tts.synthesize(...)` → WAV (store + cache). Durations = audio length + `SCENE_PADDING_SEC` (0.3). Concatenate
   into `audio/voice.wav` (ffmpeg). Write `durations.json`.
3. **Composition** — `agent.run("/compose", workdir)` → `composition/` (HyperFrames project, 1080×1920, 30 fps),
   scene lengths exactly from `durations.json`.
4. **Render** — `renderer.render(workdir/composition)` → `out/reel.mp4`. Then ffmpeg: 3 frames (`thumbs/`), and a
   Telegram preview if size > `TELEGRAM_MAX_VIDEO_MB` (48).
5. **Check** — `agent.run("/check-frames", workdir)` looks at the 3 frames and writes `check.json`
   `{ "ok": bool, "problems": [] }` (Malayalam boxes, text outside safe area, overlapping text). Not ok →
   one `/compose` retry with problems appended; still not ok → continue but include problems in the Telegram message.
6. **Store** — upload mp4, preview, thumbnail, `generation.log` to storage; create `reel_versions` row; mark applied
   feedback `applied_in_version`; reel → AWAITING_APPROVAL; enqueue `NotifyApproval`.

Regenerate = same pipeline with `previous/` and feedback present; `/write-script` and `/compose` make the smallest
change that satisfies the feedback; `changes_summary` comes from `CHANGES.md` the agent writes.

**script.json schema**

```json
{
  "title": "Onam payasam pre-order",
  "caption": "Malayalam caption, 1–3 lines",
  "hashtags": ["#onam", "#payasam"],
  "scenes": [
    { "n": 1, "voiceover": "ഈ ഓണത്തിന് പായസം ഉണ്ടാക്കാൻ സമയമില്ലേ?", "emotion": "curious",
      "style": null, "on_screen_text": "സമയമില്ലേ?", "visual": "kinetic title, steam particles" }
  ]
}
```
Limits (in `constants/limits.py`): 3–8 scenes, voiceover ≤ 220 chars/scene, on_screen_text ≤ 40 chars,
caption ≤ 2,000 chars, ≤ 15 hashtags, emotion ∈ `TTS_EMOTIONS`.

### Integrations

| Name | Protocol | Live | Fake |
| ---- | -------- | ---- | ---- |
| `agent` | `run(command, workdir, timeout) -> AgentRun` | subprocess `claude -p "<command>" --output-format json --dangerously-skip-permissions --max-turns <AGENT_MAX_TURNS>` with `cwd=workdir`, env `CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY`, timeout `AGENT_TIMEOUT_SEC` (900), kill the process group on timeout; store stdout JSON (cost, turns) in the generation log | Writes deterministic valid outputs (`script.json` from brief, a minimal composition, `check.json` ok, `CHANGES.md`) |
| `tts` | `synthesize(text, voice, emotion, style) -> bytes(wav)` | HTTP POST `TTS_SERVER_URL/synthesize` (tts-server) | ffmpeg sine tone, length ≈ 0.08 s × characters |
| `renderer` | `render(project_dir, out_path)` | `npx hyperframes render` in `project_dir` (check `npx hyperframes render --help` for output flags; pin the version in `studio/template/package.json`), timeout `RENDER_TIMEOUT_SEC` | ffmpeg `testsrc2` 1080×1920 30 fps for the total duration + the voice track |
| `telegram` | `send_video`, `send_message`, `edit_buttons`, `answer_callback` | python-telegram-bot | Records calls in memory |
| `instagram` | `create_reel_container`, `container_status`, `publish`, `media_insights`, `refresh_token`, `permalink` | httpx to `https://graph.facebook.com/<IG_GRAPH_VERSION>` (see §8) | In-memory account; containers finish after 1 status poll |
| `storage` | `put`, `get`, `signed_url(key, ttl)`, `delete` | `STORAGE_BACKEND=local` (disk under `STORAGE_DIR`, served by the API at `/media/<signed token>`) or `s3` (boto3 presigned) | Temp dir |

**tts-server** (`tts-server/`, separate container, Python): loads Mozhi once at startup; `POST /synthesize`
`{text, voice, emotion, style}` → `audio/wav`; `GET /health`; `GET /voices`. Mozhi facts for implementation:
model `nuhmanpk/mozhi-tts-v1` is **gated** (owner accepts terms on Hugging Face and sets `HF_TOKEN` on the VPS); the
Python package installs with `pip install git+https://huggingface.co/nuhmanpk/mozhi-tts`; CLI form
`mozhi-tts "<text>" -o out.wav --voice Thara --emotion happy [--style news]`; an ONNX export
`nuhmanpk/mozhi-tts-onnx` runs without PyTorch (~5.2 GB download) via
`MozhiONNX.from_pretrained(dir)` → `audio, sr = tts(text, voice=..., emotion=...)`. Support `MOZHI_BACKEND=onnx|torch`
(default `onnx` for CPU VPS). The engine is selectable with `TTS_PROVIDER=mozhi|google` (Google Cloud Text-to-Speech `ml-IN`
over REST; app voice names map to Google voices via `GOOGLE_TTS_VOICE_MAP`); only the chosen provider is installed. Text normalisation before TTS: numbers → Malayalam words (unit-tested). The builder
cannot download the model; write the server against these interfaces, keep the model call in one adapter file, and
test with the adapter mocked. The owner verifies it on the VPS (`docs/deployment.md`).

## 8. Telegram and Instagram

**Telegram bot** (`reels bot`, long polling, python-telegram-bot):
- `NotifyApproval`: `sendVideo` (preview if needed, `supports_streaming`) to the page's `telegram_chat_id`, caption:
  title, page, version, scheduled time (page timezone), caption text, `changes_summary`, check problems; inline
  buttons ✅ Approve · ✏️ Changes · 🗓 Reschedule · ❌ Drop (callback `a:<token>`). Older version messages get their
  buttons removed.
- ✏️ → bot replies with `force_reply` "What should change in v<n>?"; the next text reply in that chat (tracked by
  `reply_to_message_id`) becomes feedback → `RegenerateReel`. Also accept `/comment <text>` replying to the video.
- 🗓 → buttons: *Next free slot*, *+1 day*, *Open in dashboard* (link).
- Commands: `/status` (upcoming reels per page), `/queue` (awaiting approval), `/help`.
- Every action calls the same service as the dashboard; refusals answer with the localized message.

**Instagram** (Graph API, Instagram professional account, permissions `instagram_business_basic`,
`instagram_business_content_publish`, `instagram_business_manage_insights`; version in `IG_GRAPH_VERSION`):
- Publish: `POST /<IG_USER_ID>/media` `media_type=REELS&video_url=<signed URL>&caption=<caption + hashtags>&share_to_feed=true`
  → container id (store it); poll `GET /<container>?fields=status_code` every `IG_POLL_SEC` until `FINISHED`
  (`ERROR`/`EXPIRED` → fail with message); `POST /<IG_USER_ID>/media_publish creation_id=<container>` → media id;
  `GET /<media_id>?fields=permalink`.
- Idempotency: if `ig_media_id` is set for the approved version, the job is a no-op; if a container exists and is
  FINISHED, reuse it. The account limit is 100 API-published posts per 24 h — check
  `GET /<IG_USER_ID>/content_publishing_limit` before publishing.
- Metrics: `GET /<media_id>/insights?metric=views,reach,likes,comments,shares,saved,reels_skip_rate` → snapshot.
- Token: long-lived token stored encrypted; `RefreshIgToken` refreshes it; failures alert on Telegram.

## 9. Settings

Config (`config.py`, env) holds infrastructure + secrets + defaults. Runtime-editable values live in `app_settings`
and are edited on the Settings screen (defaults from config): `GENERATE_LEAD_HOURS`, `REMIND_BEFORE_HOURS`,
`LATE_APPROVAL_POLICY`, `MIN_PLANNED_AHEAD`, `PLAN_WEEKDAY`, `PLAN_HORIZON_DAYS` (14), `METRICS_INTERVAL_HOURS`,
`METRICS_WINDOW_DAYS`, `TTS_VOICES`, `TTS_EMOTIONS`, `SCENE_PADDING_SEC`.

Env keys (all in `.env.example`): `APP_ENV`, `PUBLIC_BASE_URL`, `DATABASE_URL`, `APP_SECRET_KEY`,
`APP_ENCRYPTION_KEY`, `SESSION_TTL_HOURS`, `AGENT_MODE`, `TTS_MODE`, `RENDERER_MODE`, `TELEGRAM_MODE`,
`INSTAGRAM_MODE`, `STORAGE_MODE`, `STORAGE_BACKEND`, `STORAGE_DIR`, `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT_URL`,
`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `ANTHROPIC_API_KEY`, `CLAUDE_CODE_OAUTH_TOKEN`, `AGENT_TIMEOUT_SEC`,
`AGENT_MAX_TURNS`, `TTS_SERVER_URL`, `TTS_MODEL_VERSION`, `RENDER_TIMEOUT_SEC`, `WORK_DIR`, `STUDIO_DIR`,
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_CHAT_IDS`, `TELEGRAM_MAX_VIDEO_MB`, `IG_GRAPH_VERSION`, `IG_POLL_SEC`,
`IG_TOKEN_REFRESH_DAYS`, `SCHEDULER_TICK_SEC`, `JOB_BACKOFF_BASE_SEC`, `GENERATE_CONCURRENCY`, `LOG_LEVEL`,
plus the runtime defaults above. tts-server: `HF_TOKEN`, `MOZHI_BACKEND`, `MOZHI_MODEL_DIR`.

## 10. API (all under `/api/v1`, JSON, permission per route)

Auth: `POST /auth/login`, `POST /auth/logout`, `GET /me` (user, permissions, csrf token), `POST /auth/password/reset-request`,
`POST /auth/password/reset`. Pages: CRUD, assets upload/list/delete, posting slots CRUD, `POST /pages/{id}/test-instagram`,
`POST /pages/{id}/test-telegram`. Plans: list/create/update/delete plan items, `POST /pages/{id}/plan/generate`.
Reels: list (filters: page, status, date range; sort scheduled_at), get (with versions, feedback, timeline from audit),
`POST /reels` (manual brief), `/approve {version}`, `/comment {version, comment}` (→ regenerate), `/reschedule
{scheduled_at | next_free_slot}`, `/drop {reason}`, `/retry`, `/regenerate {reason}`, `GET /reels/{id}/versions/{v}/media`
(signed URLs). Calendar: `GET /calendar?from&to&page`. Metrics: `GET /metrics/overview?page&from&to`,
`GET /metrics/reels?…` (per reel latest + series). Jobs: list/filter, `POST /jobs/{id}/retry`. Users, roles,
permissions catalogue, audit (filter + CSV export with UTF-8 BOM), settings (get/update), `GET /health/integrations`.

## 11. Dashboard screens

1. **Sign in / reset password.**
2. **Overview** — next 7 days per page, awaiting-approval count, failures, last-30-days views/reach trend.
3. **Calendar** — week and month view per page (or all), colour by status, drag to reschedule (calls reschedule),
   click opens reel detail in a new tab.
4. **Approval queue** — reels AWAITING_APPROVAL: player, script, caption, check problems; Approve / Request changes
   (comment box) / Reschedule / Drop.
5. **Reel detail** — versions side by side (player per version), script diff between versions, feedback thread,
   status timeline (from audit), publish info + permalink, metrics series, Retry/Regenerate.
6. **Pages** — list; page editor (profile form with pickers, brand colours, assets upload, posting slots, timezone,
   Instagram + Telegram connection fields with "Test" buttons; tokens write-only).
7. **Plan** — per page list of plan items, add/edit/reorder, "Generate next 2 weeks".
8. **Metrics** — per page: views, reach, engagement (computed), skip rate by reel, best weekday/time, top & bottom reels.
9. **Jobs** — queue/failures with error and Retry.
10. **Users**, **Roles & permissions**, **Audit log** (filters, CSV), **Settings** (runtime settings, integration
    health: mode + last success/failure per integration), **Profile** (link Telegram: one-time code `/link <code>`).

## 12. Planning agent (`PlanWeek`)

Workdir with `page.json`, `slots.json` (free slots in horizon), `metrics_summary.json` (top/bottom 5 reels by views
and skip rate with their hooks/topics, best slots), `feedback_summary.json` (last 30 days of comments), `history.json`
(titles/hooks of the last 60 reels). `agent.run("/plan-week")` → `plan.json` (list of plan items with slot ids),
validated, inserted as `plan_items` with `source=Agent` and reels PLANNED.

## 13. Non-functional

- Structured JSON logs; request id; job id in every job log line.
- `GET /health` (DB) and `/health/integrations`.
- Storage cleanup job deletes work dirs older than `WORK_DIR_RETENTION_DAYS` (7) and non-current version media of
  published reels after `MEDIA_RETENTION_DAYS` (90), never the published version.
- Backups: nightly `pg_dump` in deploy (kept 14 days).
