#!/usr/bin/env bash
# Met à jour le VPS avec la dernière image (ou un tag : ./scripts/vps-update.sh sha-abc1234).
# Prérequis : alias SSH "jr-app" dans ~/.ssh/config (voir deploy/README.md).
set -euo pipefail
TAG="${1:-latest}"
ssh jr-app "cd /srv/toolkit && export TAG=$TAG && docker compose pull toolkit && docker compose up -d && docker image prune -f >/dev/null && docker compose ps"
