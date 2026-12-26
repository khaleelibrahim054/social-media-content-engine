# Ideas (not in the spec)

Proposals found while building. Nothing here is built until the owner moves it into `docs/spec.md`.

| Date | Idea | Why | Effort |
| ---- | ---- | --- | ------ |

- Deliver password-reset / invite links by Telegram (to the linked user) or e-mail instead of the Owner copying them from the Users screen.
- Shared (DB-backed) sign-in rate limiter if the API ever runs as more than one process.

- Rate-limit or collapse audit rows written for updates from unknown Telegram chats (a stranger messaging the bot writes one row per message). (Phase 4 review)
- Warn on the page editor when a page's `telegram_chat_id` is not in `TELEGRAM_ALLOWED_CHAT_IDS` (approvals would be sent there but every tap ignored). (Phase 4 review)
- Telegram `+1 day` keeps the reel's time of day; it could snap to the page's next posting slot after that day instead. (Phase 4 review)
- A NotifyApproval retry after a crash between send and record sends the video twice; an idempotency marker per (reel, version) would avoid it. (Phase 4 review)
- On a failed/ambiguous `media_publish` (crash window), look the post up by caption on the account's recent media before failing the reel. (Phase 5)
- Warn on the Pages screen when `ig_token_expires_at` is within the refresh window and the last `RefreshIgToken` failed. (Phase 5)
- Stream local media from disk (`FileResponse`) instead of loading whole files into memory, and keep the signed token out of access logs (move it to a query parameter or scrub the path in Caddy). (Phase 5 review)
- Integration health: record and expose last success/failure time per integration (spec §11 Settings), via `GET /health/integrations`. (Phase 7)
- Phase 8 QA leftovers: flatten the nested ifs in `ReelLifecycleService.begin_publish` (publish gate — change only with its tests open), `SchedulerService.plan_items_to_reels`, `StorageCleanupService._clear_old_media`, `ReelTransitioner.apply`; move generation work-dir file names (`out`, `reel.mp4`, `thumbs`, `composition`, `check.json`) and the agent slash-command names into `constants/generation.py`; build the session cookie options once in the auth router; replace `window.confirm` on role delete with the dialog kit; Fake agent caps (`[:80]`, `[:15]`) should reuse `Limits`. (Phase 8)
- Seed the QA page with Fake Instagram/Telegram connections in `seed-scenarios` so the whole loop can be tried locally without the page editor. (Phase 8)
