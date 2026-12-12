# ml-reels-agent — autopilot build kit

This repo doesn't contain the app yet. It holds everything Claude Code needs to **build the app by itself**, one
phase at a time, inside a Docker sandbox on your machine:

| Path | What it is |
| ---- | ---------- |
| `CLAUDE.md` | The rulebook the builder follows (your project-foundation rules + FastAPI/Next.js stack section + autopilot rules) |
| `docs/spec.md` | The product: data model, reel state machine, jobs, generation pipeline, Telegram, Instagram, dashboard |
| `docs/plan.md` | 10 phases with acceptance items; the loop ticks them off |
| `docs/references/runtime-agent/` | The instructions the *runtime* Claude follows on the VPS when it writes Malayalam scripts, compositions and plans |
| `api/tests/test_conventions.py`, `dashboard/tests/conventions.test.ts` | Convention tests that enforce the rules from the first line of code |
| `autopilot/` | Builder Docker image, Postgres, the phase loop, the verify script |
| `.claude/` | Builder slash commands (`/build-phase`, `/fix-red`, `/status`) and deny rules |

## How it works

```
run.sh ─► docker compose up (builder + postgres) ─► loop.sh inside the container:
  for each unticked phase in docs/plan.md:
    claude -p "/build-phase N"           (builds, tests, review subagent, ticks the phase)
    continue runs until the phase is ticked (max MAX_CONTINUES)
    autopilot/verify.sh → if red: claude -p "/fix-red N" (max MAX_FIX_ATTEMPTS)
    git commit "Phase N: <title>"
```

The builder never commits, never calls Telegram, Instagram, Hugging Face or S3, and builds every integration
against fakes. Live services are switched on later, on your VPS.

## 1. Requirements (build machine)

- Docker with Compose v2. On Linux, your user should have uid 1000 (the container user), or adjust ownership after.
- Claude Code auth, either:
  - **Subscription (Pro/Max):** install Claude Code locally and run `claude setup-token`; paste the token as
    `CLAUDE_CODE_OAUTH_TOKEN`. Long builds may hit usage limits; the loop sleeps and resumes automatically.
  - **API key** (`ANTHROPIC_API_KEY`): pay per use; the loop logs each run's cost in `autopilot/logs/loop.log`.
- Internet for npm / PyPI / Playwright downloads. Disk space for images and caches.

## 2. Run it

```bash
unzip ml-reels-agent.zip && cd ml-reels-agent
autopilot/run.sh            # first run creates autopilot/.env and stops: add your token
autopilot/run.sh            # builds all phases back to back
autopilot/run.sh --step     # or: stop after each committed phase so you can review
```

Run it inside `tmux` or `screen` so it survives closing the terminal. The run takes many hours.

**Watch progress:** `tail -f autopilot/logs/loop.log`, `git log --oneline`, the ticks in `docs/plan.md`, and
`docs/decisions.md` (every assumption the builder made is logged there as `Autopilot assumption`).

**Stop:** `touch autopilot/STOP` (stops before the next step), or Ctrl-C.
**Resume:** `autopilot/run.sh`. It continues from the first unticked phase.
**Blocked:** the loop stops and writes `autopilot/BLOCKED.md` with the reason. Fix it, or tell Claude what to do
(`autopilot/run.sh --shell`, then `claude`), delete `BLOCKED.md`, run again.
**Look around:** `autopilot/run.sh --shell` gives you a shell in the builder; `claude` there, then `/status`.

## 3. Before you start: read the spec once

`docs/spec.md` decides what gets built. It's worth 15 minutes to check the defaults (posting lead time 24 h, reminders
3 h before, late approvals go to the next free slot, Reviewer role, English dashboard, `Asia/Kolkata` timezone).
Change anything there **before** running. Later changes are easiest as a new phase appended to `docs/plan.md`.

## 4. After the build: deploy to a VPS

Phase 9 writes `deploy/` (Docker Compose with Caddy HTTPS, Postgres, api, worker, scheduler, bot, studio-runner,
tts-server, dashboard) and `docs/deployment.md`, a step-by-step runbook for the VPS. Roughly:

1. VPS: Ubuntu, 4 vCPU / 16 GB RAM / 80 GB SSD or more (Mozhi runs CPU-only with ONNX; the model is a ~5 GB download).
2. Point a domain at it; install Docker; clone your repo; fill `.env` from `.env.example`.
3. On the VPS: accept Mozhi's terms at huggingface.co/nuhmanpk/mozhi-tts-v1 and set `HF_TOKEN`; download the model.
   Set Claude Code auth for the runtime agent. Create the Telegram bot (@BotFather) and get your chat id.
   Set up the Meta app and the Instagram professional account token.
4. `make up`, `make migrate`, `make create-admin`, then the **Live smoke test** in the runbook: one TTS sample, one
   render, one Telegram approval, one Instagram post.

## Notes

- Check Mozhi's licence terms on its Hugging Face page before posting commercially.
- Instagram publishing needs a professional (Business/Creator) account and a Meta app with the content-publish and
  insights permissions.
- Nothing is ever published without approving that exact version. That gate is in the spec, the rules and a test.
