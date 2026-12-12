# Decisions

| Date | Decision | Why | Who |
| ---- | -------- | --- | --- |
| 2026-12-12 | Project set up from the project-foundation kit: FastAPI (Python 3.12) API + Next.js 15 dashboard, Postgres, outbox jobs in Postgres (no Redis). | Owner's stack choice; one less service to run on a single VPS. | Owner |
| 2026-12-12 | Personal project: no Jira → branch → PR flow and no team register beyond the owner; the autopilot loop commits after each verified phase. | Built unattended by Claude Code; owner reviews the history. | Owner |
| 2026-12-12 | HyperFrames (HTML compositions) renders video, not TSX. | HyperFrames' input is HTML/CSS/JS; Remotion would be the TSX option. | Plan |
| 2026-12-12 | Mozhi-TTS runs in its own `tts-server` container, ONNX backend by default. | Loads the model once; keeps PyTorch/ONNX out of the API image; CPU-only VPS. | Plan |
| 2026-12-12 | Dashboard UI in English only (`en.json`), locale machinery kept; reel content is Malayalam. | Owner's working language for tooling; Malayalam UI can be added as a second locale. | Plan |
| 2026-12-12 | Roles: Owner and Reviewer seeded; Telegram acts as the linked user. | Owner approves on Telegram; a Reviewer may help later. | Plan |
| 2026-12-12 | The approval gate cannot be bypassed by any setting. | Nothing reaches a public account without explicit approval of that exact version. | Owner |
