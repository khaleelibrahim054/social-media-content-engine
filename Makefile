export HF_TOKEN := $(shell grep -s '^HF_TOKEN=' .env | cut -d= -f2-)
TTS_PROVIDER := $(or $(shell grep -s '^TTS_PROVIDER=' .env | cut -d= -f2-),mozhi)
COMPOSE = docker compose --env-file .env -f deploy/docker-compose.prod.yml
FAKE    = docker compose -f deploy/docker-compose.prod.yml -f deploy/docker-compose.fake.yml

.PHONY: up down logs migrate create-admin backup tts-install smoke smoke-down

up:            ## build and start the production stack
	$(COMPOSE) up -d --build
down:
	$(COMPOSE) down
logs:          ## make logs s=worker
	$(COMPOSE) logs -f --tail=200 $(s)
migrate:
	$(COMPOSE) run --rm migrate
create-admin:  ## make create-admin email=owner@example.com
	$(COMPOSE) run --rm api reels create-admin $(email) --name "Owner"
backup:
	deploy/backup.sh
tts-install:   ## download the Mozhi model into the models volume (needs HF_TOKEN in .env and accepted terms)
	@[ "$(TTS_PROVIDER)" = mozhi ] || { echo "TTS_PROVIDER=$(TTS_PROVIDER): no model to download (only mozhi needs one)"; exit 1; }
	$(COMPOSE) run --rm tts-server python -c "from huggingface_hub import snapshot_download; snapshot_download('nuhmanpk/mozhi-tts-onnx', local_dir='/models/mozhi')"
smoke:         ## Fake-mode stack on http://localhost:8080
	$(FAKE) up -d --build
	deploy/smoke.sh
smoke-down:
	$(FAKE) down -v
