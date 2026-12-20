#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/scripts/common.sh"
require_host
if docker inspect traffic-limiter >/dev/null 2>&1; then
  echo 'Existing traffic-limiter container found. Use update.sh or restore instructions; installation will not overwrite it.' >&2
  exit 1
fi
if [[ ! -f "$ROOT/.env" ]]; then
  python3 "$ROOT/scripts/preflight.py" setup
fi
python3 "$ROOT/scripts/preflight.py" check
if [[ -e "$ROOT/data" ]]; then
  echo 'Existing data directory found; not changing ownership or deleting contents. Verify same panel IDs before proceeding.'
  read -r -p 'Type RESTORE to reuse existing data: ' response
  [[ $response == RESTORE ]] || exit 1
else
  install -d -m 700 -o 65532 -g 65532 "$ROOT/data"
fi
compose build traffic-limiter
compose up -d --no-build traffic-limiter
check_live
printf '%s\n' 'Local service ready. Configure panel webhook if not already configured, then perform the end-to-end test in docs/INSTALL-RU.md.'
