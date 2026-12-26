#!/usr/bin/env bash
# Nightly Postgres dump into ./backups, keeping BACKUP_KEEP_DAYS (default 14). Run from cron on the host:
#   15 2 * * *  cd /opt/ml-reels-agent && deploy/backup.sh >> backups/backup.log 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."
keep_days="${BACKUP_KEEP_DAYS:-14}"
compose=(docker compose --env-file .env -f deploy/docker-compose.prod.yml)
mkdir -p backups
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
target="backups/ml_reels_agent_${stamp}.sql.gz"
"${compose[@]}" exec -T postgres pg_dump -U reels --no-owner ml_reels_agent | gzip > "${target}.partial"
mv "${target}.partial" "${target}"
find backups -name 'ml_reels_agent_*.sql.gz' -mtime "+${keep_days}" -delete
echo "backup written: ${target}"
