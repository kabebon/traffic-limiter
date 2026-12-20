#!/usr/bin/env bash
# Make a private backup of the actual installed service, including its running image.
# Usage: sudo bash backup-live.sh [/root/traffic-limiter-backups]
set -Eeuo pipefail
umask 077
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
DEST=${1:-/root/traffic-limiter-backups}
COMPOSE="$ROOT/deployments/docker-compose.yml"
[[ $EUID -eq 0 ]] || { echo 'Run as root.' >&2; exit 1; }
for x in docker python3 tar sha256sum mktemp; do command -v "$x" >/dev/null; done
[[ -f "$ROOT/.env" && -f "$COMPOSE" && -d "$ROOT/data" ]] || { echo 'Expected installation not found.' >&2; exit 1; }
mkdir -p -m 700 -- "$DEST"
DEST=$(realpath -- "$DEST")
case "$DEST/" in "$ROOT/"*) echo 'Backup destination must be outside the installation.' >&2; exit 1;; esac
# Never print environment values. Ensure the real container uses this data directory.
python3 - "$ROOT" <<'PY'
import json, os, subprocess, sys
root=sys.argv[1]
c=json.loads(subprocess.check_output(['docker','inspect','traffic-limiter']))[0]
mounts=[m for m in c.get('Mounts',[]) if m['Destination']=='/data']
if len(mounts)!=1 or mounts[0]['Type']!='bind' or os.path.realpath(mounts[0]['Source'])!=os.path.realpath(root+'/data'):
    raise SystemExit('Unexpected /data mount; no backup made.')
e=dict(x.split('=',1) for x in c['Config']['Env'] if '=' in x)
if e.get('DB_PATH')!='/data/state.sqlite':
    raise SystemExit('Unexpected DB_PATH; no backup made.')
compose=json.loads(subprocess.check_output(['docker','compose','--env-file',root+'/.env','-f',root+'/deployments/docker-compose.yml','config','--format','json']))
expected=compose['services']['traffic-limiter'].get('environment',{})
if any(e.get(k)!=str(v) for k,v in expected.items() if v is not None):
    raise SystemExit('Runtime environment differs from Compose; reconcile .env before backup.')
PY
[[ -f "$ROOT/data/state.sqlite" ]] || { echo 'SQLite file not found.' >&2; exit 1; }
WORK=$(mktemp -d -- "$DEST/.work.XXXXXXXX")
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="traffic-limiter-live-${STAMP}-$(basename "$WORK" | cut -d. -f3).tar.gz"
STOPPED_BY_US=0
cleanup() {
  local rc=$?
  trap - EXIT
  if [[ $STOPPED_BY_US == 1 ]]; then
    echo 'Restarting traffic-limiter after backup interruption...' >&2
    docker compose --env-file "$ROOT/.env" -f "$COMPOSE" start traffic-limiter || { echo 'WARNING: restart failed; run docker compose start traffic-limiter manually.' >&2; rc=1; }
  fi
  rm -rf -- "$WORK"
  if [[ $rc != 0 ]]; then echo 'Backup did not finish successfully.' >&2; fi
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
BUNDLE="$WORK/traffic-limiter-live"
APP="$BUNDLE/traffic-limiter"
mkdir -p "$APP/deployments"
# Record the exact running image, not whatever currently has the :local tag.
IMAGE_ID=$(docker inspect traffic-limiter --format '{{.Image}}')
printf '%s\n' "$IMAGE_ID" > "$BUNDLE/image-id.txt"
docker image inspect "$IMAGE_ID" --format '{{.Os}}/{{.Architecture}}' > "$BUNDLE/image-platform.txt"
printf '%s\n' "$STAMP" > "$BUNDLE/backup-utc.txt"
echo 'Saving current image (service stays online)...'
docker image save -o "$BUNDLE/image.tar" "$IMAGE_ID"
# Stop only the limiter for a consistent SQLite copy. Do not restart the panel.
if [[ $(docker inspect traffic-limiter --format '{{.State.Running}}') == true ]]; then
  STOPPED_BY_US=1
  docker compose --env-file "$ROOT/.env" -f "$COMPOSE" stop -t 30 traffic-limiter
fi
[[ $(docker inspect traffic-limiter --format '{{.State.Running}}') == false ]] || { echo 'Container did not stop.' >&2; exit 1; }
cp -a "$ROOT/data" "$APP/data"
install -m 600 "$ROOT/.env" "$APP/.env"
# Save source and deployment files; do not copy old .bak files or unrelated secrets.
for name in internal cmd; do
  cp -a "$ROOT/$name" "$APP/$name"
done
find "$APP/internal" "$APP/cmd" -type f -name '*.bak' -delete
for name in Dockerfile go.mod go.sum README.md README_RU.md .env.example .dockerignore .gitignore install.sh update.sh uninstall.sh backup.sh; do
  if [[ -f "$ROOT/$name" ]]; then cp -a "$ROOT/$name" "$APP/$name"; fi
done
cp -a "$COMPOSE" "$APP/deployments/docker-compose.yml"
for name in scripts docs; do
  if [[ -d "$ROOT/$name" ]]; then cp -a "$ROOT/$name" "$APP/$name"; fi
done
if [[ ! -f "$APP/.dockerignore" ]]; then
  cat > "$APP/.dockerignore" <<'IGNORE'
**
!Dockerfile
!go.mod
!go.sum
!internal/
!internal/**
!cmd/
!cmd/**
**/*.bak
**/.env*
**/*.sqlite*
IGNORE
fi
if [[ $STOPPED_BY_US == 1 ]]; then
  docker compose --env-file "$ROOT/.env" -f "$COMPOSE" start traffic-limiter
  STOPPED_BY_US=0
fi
# Check only the private COPY, not the live DB; keep WAL/SHM with the snapshot.
python3 - "$APP/data/state.sqlite" <<'PY'
import sqlite3, sys
from pathlib import Path
uri=Path(sys.argv[1]).resolve().as_uri()+'?mode=ro'
with sqlite3.connect(uri, uri=True) as db:
    result=db.execute('PRAGMA quick_check').fetchall()
    if result != [('ok',)]: raise SystemExit('Copied database failed quick_check')
print('SQLite snapshot: quick_check OK')
PY
cat > "$BUNDLE/RESTORE.txt" <<'RESTORE'
PRIVATE BACKUP: includes API token, webhook secret, SQLite and exact Docker image.
Read the separate Russian installation guide before restore. Do not send this archive to a third party.
Restore only against the same panel database/user IDs and matching squads, or migrate state explicitly.
Verify archive SHA256. Extract as root in a private staging directory.
For same-platform image restore: docker load -i image.tar ; docker tag "$(cat image-id.txt)" traffic-limiter:local
With old limiter stopped/removed and existing directory safely moved aside, copy traffic-limiter/ to /opt/traffic-limiter.
Keep .env mode 600; data owned by 65532:65532. Ensure the shared network in REMNAWAVE_NETWORK exists and panel is reachable.
Start: cd /opt/traffic-limiter && docker compose --env-file .env -f deployments/docker-compose.yml up -d --no-build --force-recreate traffic-limiter
Check: curl -fsS http://127.0.0.1:8088/healthz ; docker logs --tail=100 traffic-limiter
This archive does not back up Remnawave PostgreSQL, panel configuration or VPN nodes.
RESTORE
# Write privately, publish only a finished archive plus its checksum.
tar -C "$WORK" -czf "$WORK/$OUT" traffic-limiter-live
chmod 600 "$WORK/$OUT"
mv -- "$WORK/$OUT" "$DEST/$OUT"
(cd "$DEST"; sha256sum -- "$OUT" > "$OUT.sha256")
chmod 600 "$DEST/$OUT.sha256"
printf 'Backup: %s\nSHA256: %s\n' "$DEST/$OUT" "$DEST/$OUT.sha256"
echo 'Keep both files privately. Check service logs and /healthz.'
