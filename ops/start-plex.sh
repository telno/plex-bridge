#!/bin/bash
# Starts the Plex container once the media volumes are mounted and the engine answers.
#
# `restart: unless-stopped` does not cover a container that failed to START: an encrypted
# external volume unlocks a while after login, so the engine can try to bind-mount it first,
# fail, and never try again.
#
# Usage: start-plex.sh [ENV_FILE]   (default: ../.env)
set -u
ENV_FILE="${1:-$(cd "$(dirname "$0")/.." && pwd)/.env}"
DOCKER="${DOCKER:-$(command -v docker || echo /usr/local/bin/docker)}"
CONTAINER="${PLEX_CONTAINER:-plex}"
POLL="${POLL_SECONDS:-10}"
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') start-plex: $*"; }

dirs="$(grep -E '^PLEX_MEDIA_DIRS=' "$ENV_FILE" | head -1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//')"
[ -n "$dirs" ] || { log "PLEX_MEDIA_DIRS is not set in $ENV_FILE"; exit 1; }
IFS=':' read -r -a media <<< "$dirs"

for d in "${media[@]}"; do
  [ -z "$d" ] && continue
  [ -d "$d" ] || log "waiting for $d"
  until [ -d "$d" ]; do sleep "$POLL"; done
done
until "$DOCKER" info >/dev/null 2>&1; do sleep "$POLL"; done

# No container yet (before the first `docker compose up`, or after `down`): nothing to start.
"$DOCKER" container inspect "$CONTAINER" >/dev/null 2>&1 || { log "no container named $CONTAINER"; exit 0; }
"$DOCKER" start "$CONTAINER" >/dev/null || { log "docker start $CONTAINER failed"; exit 1; }
log "$CONTAINER is started"
