#!/usr/bin/env bash
# One-time setup of an Ubuntu server for the autopilot, then starts it.
#   autopilot/setup-ubuntu.sh [run.sh args, e.g. --step]
# Installs: Docker Engine + Compose plugin, git, jq, acl. Everything else (Node, Python, uv,
# pnpm, Chromium, Claude Code, Postgres) lives in the builder container.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)

say() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

[[ -f /etc/os-release ]] && . /etc/os-release
[[ "${ID:-}" == "ubuntu" ]] || die "This script is for Ubuntu (found: ${ID:-unknown})."
[[ $EUID -ne 0 ]] || die "Run as your normal user (it uses sudo when needed), not as root."
sudo -v || die "Needs sudo."

MISSING=()
for pkg in ca-certificates curl gnupg git jq acl; do
  dpkg -s "$pkg" >/dev/null 2>&1 || MISSING+=("$pkg")
done
if (( ${#MISSING[@]} )); then
  say "Installing missing packages: ${MISSING[*]}"
  sudo apt-get update -y
  sudo apt-get install -y "${MISSING[@]}"
else
  say "Base packages already installed"
fi

if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  say "Installing Docker Engine + Compose plugin (official repository)"
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -y
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
else
  say "Docker already installed: $(docker --version)"
fi
sudo systemctl enable --now docker

if ! id -nG "$USER" | grep -qw docker; then
  say "Adding $USER to the docker group"
  sudo usermod -aG docker "$USER"
fi

# The builder container runs as user 'node' (uid 1000) and writes into this folder.
if [[ "$(id -u)" != "1000" ]] && ! getfacl -p "$ROOT" 2>/dev/null | grep -q '^default:user:1000:rwx'; then
  say "Your uid is $(id -u), the container's is 1000 — granting uid 1000 write access to $ROOT"
  sudo setfacl -R -m u:1000:rwX -m d:u:1000:rwX "$ROOT"
fi

say "Checking autopilot/.env"
if [[ ! -f autopilot/.env ]]; then
  cp autopilot/.env.example autopilot/.env
  chmod 600 autopilot/.env
  die "Created autopilot/.env. Put CLAUDE_CODE_OAUTH_TOKEN (from 'claude setup-token') or ANTHROPIC_API_KEY on ONE line, then run this script again."
fi
grep -Eq '^(CLAUDE_CODE_OAUTH_TOKEN|ANTHROPIC_API_KEY)=.+' autopilot/.env \
  || die "autopilot/.env has no CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY. Add one (on one line) and run again."
chmod 600 autopilot/.env

say "Prerequisites ready — starting the autopilot (first run builds the image, ~10 min)"
ARGS=$(printf '%q ' "$@")
if docker info >/dev/null 2>&1; then
  exec autopilot/run.sh "$@"
else
  # Group membership is new in this login session: run through the docker group now.
  exec sg docker -c "cd $(printf '%q' "$ROOT") && autopilot/run.sh $ARGS"
fi
