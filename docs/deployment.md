# Deployment runbook

One Linux VPS, Docker Compose. Services: `caddy` (HTTPS), `postgres`, `migrate` (one-shot), `api`, `worker`,
`studio-runner` (generation and planning), `scheduler`, `bot`, `tts-server`, `dashboard`. Files: `deploy/`,
`Makefile`, `deploy/.env.example`.

> Nothing in this pack was built or run by the autopilot (no Docker in the builder). Expect to fix small things on
> the first `make up`; section 12 lists the likeliest.

## 1. VPS size

With `TTS_PROVIDER=google` (section 6, option A) the voice runs at Google and **4 GB RAM / 2 vCPU / 40 GB SSD** is
enough. With `TTS_PROVIDER=mozhi`: CPU-only ONNX Mozhi needs **≥ 8 GB RAM** (the model is ~5.2 GB on disk); Chromium rendering and Claude Code add more.
Recommended: **4 vCPU / 16 GB RAM / 80 GB SSD**, Ubuntu 24.04 LTS. Generation runs one reel at a time
(`GENERATE_CONCURRENCY=1`), so more CPUs mainly make renders faster.

## 2. Ubuntu setup

```bash
adduser reels && usermod -aG sudo reels            # then log in as reels
sudo apt update && sudo apt -y upgrade
sudo apt -y install ufw git make curl
sudo ufw allow OpenSSH && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw enable
```

## 3. Docker

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker reels      # log out and in again
docker compose version             # needs v2.24 or newer
```

## 4. DNS

Create an `A` record (and `AAAA` if the VPS has IPv6) for your host, e.g. `reels.example.com` → the VPS IP. Wait until
`dig +short reels.example.com` returns it — Caddy cannot get a certificate before that.

## 5. Clone and configure

```bash
sudo mkdir -p /opt/ml-reels-agent && sudo chown reels: /opt/ml-reels-agent
git clone <your repo url> /opt/ml-reels-agent && cd /opt/ml-reels-agent
cp deploy/.env.example .env && chmod 600 .env
```

Edit `.env`: `PUBLIC_BASE_URL=https://reels.example.com`, `POSTGRES_PASSWORD` (`openssl rand -hex 24`),
`APP_SECRET_KEY` (`openssl rand -hex 32`; it also signs the media links), `APP_ENCRYPTION_KEY` (a Fernet key, command in
the file). Every other setting has a default in `api/src/reels/config.py`; `api/.env.example` lists them all, copy a line
into `.env` only to change it. On a server the API **refuses to start** with Fake integrations, placeholder secrets or a
localhost `PUBLIC_BASE_URL` — read `make logs s=api` if it exits.

## 6. Malayalam voice provider

Pick one in `.env` with `TTS_PROVIDER`. Only the chosen provider is installed in the `tts-server` image; after
changing it run `make up` again (it rebuilds `tts-server`).

### Option A — Google Cloud Text-to-Speech (`TTS_PROVIDER=google`, the default in `deploy/.env.example`)

1. <https://console.cloud.google.com> → project → billing on → **APIs & Services → Library** → enable
   **Cloud Text-to-Speech API**.
2. **Credentials → Create credentials → Service account** → name `ml-reels-tts` → Done (no role needed) → open it →
   **Keys → Add key → Create new key → JSON**.
3. Copy the file to the server as `<repo>/secrets/google-tts.json` (`/secrets/` is git-ignored; compose mounts it
   read-only at `/secrets`): `scp key.json user@server:/opt/ml-reels-agent/secrets/google-tts.json`, then on the
   server `chmod 700 secrets && chmod 600 secrets/google-tts.json && sudo chown -R 1000:1000 secrets` (the container
   user is uid 1000). Delete the downloaded copy.
4. `.env`: `TTS_PROVIDER=google`, `TTS_MODEL_VERSION=google-ml-IN`,
   `GOOGLE_TTS_CREDENTIALS_FILE=/secrets/google-tts.json`, and map every app voice in `TTS_VOICES` (default `Thara`)
   to a Google `ml-IN` voice: `GOOGLE_TTS_VOICE_MAP=Thara=ml-IN-Wavenet-A`. (An API key in `GOOGLE_TTS_API_KEY`
   works instead of the file.)
5. `make up`, then `… exec tts-server curl -s localhost:8100/health` shows `"provider":"google","model_loaded":true`.
   If not, `error` names the problem; an unknown voice lists the available ones. No `HF_TOKEN` and no
   `make tts-install` are needed. Emotions are accepted but Google `ml-IN` voices ignore them.

### Option B — Mozhi (self-hosted, `TTS_PROVIDER=mozhi`, ≥ 8 GB RAM)

Set `TTS_PROVIDER=mozhi` and `TTS_MODEL_VERSION=mozhi-v1` in `.env`, then:

1. Create a Hugging Face account, open `https://huggingface.co/nuhmanpk/mozhi-tts-v1` and `…/mozhi-tts-onnx`, accept the terms.
2. Create a **read** token (Settings → Access Tokens) and set `HF_TOKEN=` in `.env`.
3. `make up` builds `tts-server` with the token as a BuildKit secret (the gated Mozhi package is installed from it).
4. Download the model into the `models` volume (≈ 5.2 GB, once): `make tts-install`, then `docker compose --env-file .env -f deploy/docker-compose.prod.yml restart tts-server`.
5. Check: `docker compose --env-file .env -f deploy/docker-compose.prod.yml exec tts-server curl -s localhost:8100/health` shows `model_loaded: true`.

Have a native Malayalam speaker listen to a sample (section 11) and read `tts-server/tests/test_normalise.py` — the
number-to-words sandhi forms are the part most likely to need a correction.

## 7. Claude Code (the script writer)

On any machine where you are signed in to a Claude subscription run `claude setup-token`, and put the result in `.env` as
`CLAUDE_CODE_OAUTH_TOKEN=`. Alternatively set `ANTHROPIC_API_KEY=` (billed per use). Only `studio-runner` uses it.

## 8. Telegram

1. In Telegram open **@BotFather** → `/newbot` → copy the token into `TELEGRAM_BOT_TOKEN`.
2. Send any message to your new bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` once in a browser and
   read `message.chat.id` (this is your chat id; it is the only chat the bot answers). Put it in `TELEGRAM_ALLOWED_CHAT_IDS`.
3. After sign-in, set the same chat id on each page (Pages → edit → Telegram) and link your own account: Profile →
   *Link Telegram* shows a code, send `/link <code>` to the bot.

## 9. Instagram (Meta)

1. Instagram account type **Professional** (Business or Creator).
2. <https://developers.facebook.com> → create an app (type Business) → add the **Instagram** product with
   *Instagram API with Instagram Login*; add your account as a tester/role and accept.
3. Permissions needed: `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`.
4. Generate a **long-lived token** (60 days) and note the **Instagram user id**. The app refreshes the token itself
   (`RefreshIgToken` job) before expiry — it must be refreshed at least once every 60 days, so keep the stack running.
5. In the dashboard: Pages → edit the page → Instagram: paste the user id and token → **Test connection**.
   Tokens are stored encrypted with `APP_ENCRYPTION_KEY` — back that key up; losing it means re-entering tokens.
6. `PUBLIC_BASE_URL` must be reachable from the internet over HTTPS: Instagram downloads each reel from a signed
   `/api/v1/media/<token>` link on it (valid ≥ 2 h).

## 10. Start, first admin, backups

```bash
make up                                   # builds every image (first time: 15–30 min), runs migrations, starts all
make logs s=api                           # Ctrl-C to leave
make create-admin email=you@example.com   # prompts for a password
```

Open `https://reels.example.com` and sign in. Then:

```bash
crontab -e   # add:
15 2 * * * cd /opt/ml-reels-agent && deploy/backup.sh >> backups/backup.log 2>&1
```

`deploy/backup.sh` writes `backups/ml_reels_agent_<UTC>.sql.gz` and deletes dumps older than 14 days
(`BACKUP_KEEP_DAYS`). Copy `backups/` off the server (rsync/rclone) — a backup on the same disk is not a backup.
Restore: `gunzip -c backups/<file>.sql.gz | docker compose --env-file .env -f deploy/docker-compose.prod.yml exec -T postgres psql -U reels ml_reels_agent` into an empty database. Media (`storage` volume) is regenerable
from the reels' scripts but not from the dump; snapshot the VPS if you want it kept.

Update: `git pull && make up` (migrations run first).

## 11. Live smoke test

Tick each box in order; stop at the first failure and use section 12.

- [ ] `https://reels.example.com/api/v1/health` → `{"status":"ok"}` and the dashboard signs in.
- [ ] **TTS sample:** `docker compose --env-file .env -f deploy/docker-compose.prod.yml exec tts-server curl -s -X POST localhost:8100/synthesize -H 'content-type: application/json' -d '{"text":"നമസ്കാരം","voice":"Thara","emotion":"neutral","style":null}' -o /tmp/s.wav && ls -l /tmp/s.wav` — a non-empty WAV; copy it out (`docker cp`) and listen.
- [ ] **Render sample:** `docker compose --env-file .env -f deploy/docker-compose.prod.yml exec studio-runner sh -c 'cd /app/studio/template && hyperframes check'`, and `hyperframes doctor` reports Chrome and ffmpeg. The first generated reel's frame check (below) also proves Malayalam glyphs render, not □.
- [ ] **Claude:** `… exec studio-runner claude -p "say ok" --output-format json` answers (confirms the token).
- [ ] **Telegram:** Pages → edit → *Test Telegram* sends a message to your chat; `/status` answers.
- [ ] **Instagram:** Pages → edit → *Test Instagram* succeeds.
- [ ] **One reel end to end:** create a page profile, add one plan item for a slot ≥ 1 h away (or *Generate now* on the Plan screen), wait for the video in Telegram, tap **Changes**, reply with a comment, check v2 arrives, tap **Approve**, wait for the slot, confirm the reel appears on Instagram and the Jobs screen shows `PublishReel` Done. Open the reel's frame in the dashboard and read the Malayalam text.
- [ ] Metrics: after a few hours the Metrics screen shows the reel's views and reach.

## 12. Troubleshooting

| Symptom | Check |
| --- | --- |
| `api` exits at start | `make logs s=api`: Fake mode / placeholder secret / localhost `PUBLIC_BASE_URL` / missing `APP_ENCRYPTION_KEY` — fix `.env`, `make up` |
| Caddy has no certificate | DNS not pointing here yet, ports 80/443 closed (`ufw`, provider firewall); `make logs s=caddy` |
| `tts-server` unhealthy with `provider: google` | the `error` in `/health`: `GOOGLE_TTS_API_KEY` wrong or not allowed for Text-to-Speech, API not enabled/billing off, or a `GOOGLE_TTS_VOICE_MAP` name Google does not have |
| `tts-server` unhealthy, `model_loaded: false` (mozhi) | `make tts-install` not run, the HF terms not accepted or `HF_TOKEN` wrong; the error is in `/health` |
| Build of `tts-server` fails on the secret | `HF_TOKEN` must be in `.env` and `make` (it passes `--env-file .env`); the Mozhi package URL/name may have changed — see `tts-server/README.md` |
| Jobs stay Queued | Generation types are taken only by `studio-runner`, the rest by `worker`: `make logs s=studio-runner` |
| Render fails / boxes (□) | `hyperframes doctor` inside `studio-runner`; fonts live in `studio/template/fonts`; reel detail → job error |
| `claude` hangs or asks to log in | token missing/expired in `.env` (`claude setup-token` again); runs are killed after `AGENT_TIMEOUT_SEC` |
| Telegram silent | `TELEGRAM_MODE=Live`, token, chat id in `TELEGRAM_ALLOWED_CHAT_IDS` **and** on the page; `make logs s=bot` |
| Instagram container ERROR / 400 | `PUBLIC_BASE_URL` reachable from outside, video 9:16 H.264/AAC, token not expired; the job error shows Meta's message |
| Videos over 50 MB in Telegram | the preview copy is sent; lower `TELEGRAM_MAX_VIDEO_MB` if needed |
| Disk full | `docker system df`; old work dirs are cleaned after `WORK_DIR_RETENTION_DAYS`, media after `MEDIA_RETENTION_DAYS` |
| Compose complains about `!override` / `required` | Docker Compose older than v2.24 — upgrade |

Local rehearsal without any live service: `make smoke` (Fake integrations on `http://localhost:8080`; needs Docker),
`make smoke-down` to remove it.
