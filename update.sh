#!/usr/bin/env bash
# Install reviewed source from the current checkout; never git pull automatically.
set -Eeuo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/scripts/common.sh"
require_host
python3 "$ROOT/scripts/preflight.py" check
[[ $(docker inspect traffic-limiter --format '{{.State.Running}}') == true ]] || { echo 'Existing service must be running.' >&2; exit 1; }
# The private backup includes the exact old image and stopped DB snapshot.
# Sources in that backup are from the current checkout (candidate), not necessarily the old image.
bash "$ROOT/backup.sh" "${1:-/root/traffic-limiter-backups}"
old_image=$(docker inspect traffic-limiter --format '{{.Image}}')
rollback_tag="traffic-limiter:rollback-$(date -u +%Y%m%dT%H%M%SZ)"
docker tag "$old_image" "$rollback_tag"
# Test only source files; never mount .env or live SQLite into the test container.
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a "$ROOT/go.mod" "$ROOT/go.sum" "$ROOT/internal" "$ROOT/cmd" "$work/"
find "$work" -type f -name '*.bak' -delete
docker run --rm -v "$work:/src:ro" -w /src -e CGO_ENABLED=0 golang:1.26-alpine go test -timeout 120s ./...
compose build traffic-limiter
if compose up -d --no-build --force-recreate traffic-limiter && check_live; then
  echo "Updated. Previous image retained as $rollback_tag. Run the functional test."
else
  echo 'Startup/health check failed; attempting image rollback. Database is NOT reverted automatically.' >&2
  docker tag "$rollback_tag" traffic-limiter:local
  compose up -d --no-build --force-recreate traffic-limiter
  check_live || echo 'Rollback health failed; inspect logs and private backup.' >&2
  echo 'Review panel changes, schema compatibility and saved database before any manual restore.' >&2
  exit 1
fi
