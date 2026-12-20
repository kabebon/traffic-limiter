#!/usr/bin/env bash
# Shared deployment functions. Do not source .env as shell code.
set -Eeuo pipefail
umask 077
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
COMPOSE="$ROOT/deployments/docker-compose.yml"
require_host() {
  [[ $EUID -eq 0 ]] || { echo 'Run with sudo/root.' >&2; exit 1; }
  for x in docker python3 curl; do command -v "$x" >/dev/null || { echo "Missing: $x" >&2; exit 1; }; done
  docker compose version >/dev/null
  docker info >/dev/null
}
compose() { docker compose --env-file "$ROOT/.env" -f "$COMPOSE" "$@"; }
check_live() {
  local n
  for n in {1..20}; do
    if [[ $(curl -fsS --max-time 2 http://127.0.0.1:8088/healthz 2>/dev/null || :) == ok ]] && [[ $(docker inspect traffic-limiter --format '{{.State.Running}}' 2>/dev/null || :) == true ]]; then
      python3 "$ROOT/scripts/preflight.py" verify-webhook && return 0
      return 1
    fi
    sleep 1
  done
  echo 'Health check failed. Review docker logs traffic-limiter.' >&2
  return 1
}
