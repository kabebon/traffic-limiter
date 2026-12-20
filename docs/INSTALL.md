# Installation and operations — Remnawave 3.4.5

[Русская подробная инструкция](INSTALL-RU.md) · [README](../README.md)

## Prerequisites

Use an existing Remnawave 3.4.5 installation on Ubuntu 24.04 with Docker Engine and Compose v2, `python3`, `curl`, `tar`, `coreutils` and sudo/root privileges. The panel container must be named `remnawave`, have port 3000 and the `remnawave` DNS alias on an existing user-defined Docker network. Install one limiter per panel. eGames reverse proxy settings do not need to be changed. Other versions/topologies are unverified.

## Configure the panel

Create two different internal squads: Basic and WhiteList, containing nonoverlapping inbounds. Set each node multiplier to 1; set user traffic consumption multiplier to 0 for Basic and 1 for WhiteList. Verify counters with a test user. The limiter may add Basic to a WhiteList user on block, so do not assign WhiteList to users who must not have Basic access.

Create a dedicated Users API token with list/read-by-ID and user update permissions. The successful 3.4.5 test used all 27 Users read/write permissions; narrow these after verifying the actual required scopes. Do not grant unrelated full-panel privileges.

## Install

Obtain the reviewed source from your fork or the local preparation package. On a new installation only, place the project at `/opt/traffic-limiter` (do not overwrite an existing installation). Run:

```bash
cd /opt/traffic-limiter
sudo bash install.sh
```

The script selects the panel network (prompts if ambiguous), asks for a token and two squad UUIDs, privately reads the panel webhook secret, creates `.env` mode 600 with an independent state token, and verifies read-only API access. It refuses to overwrite an existing container or configuration. The version hint comes from panel startup logs, not a guaranteed version API; verify version in the UI when unknown. It creates a data directory owned by UID/GID 65532, builds the local image and verifies the local server. It never changes panel settings. No write permission or actual squad membership is proven by the read-only preflight.

For manual configuration, copy `.env.example` to `.env` only if absent, chmod 600, and replace placeholders. Use the existing shared network name; URL must be exactly `http://remnawave:3000`. Basic node list, bot URL, admin token and failover config must be empty; subscription proxy false. Set an independent random state token of at least 32 characters. Keep DB path `/data/state.sqlite` and listen `:8080`. Then run the same installer. Do not source `.env` as shell code or print Compose config; it contains secrets.

## Panel webhook

In the panel's own configuration, set:

```dotenv
WEBHOOK_ENABLED=true
WEBHOOK_URL=http://traffic-limiter:8080/webhook
# Keep the existing WEBHOOK_SECRET_HEADER value.
```

Apply changes using the panel's actual deployment procedure; do not bring down its full stack. If already configured, do not restart the panel. Consider other existing webhook consumers: standalone mode does not relay bot events.

```bash
curl -fsS http://127.0.0.1:8088/healthz; echo
sudo python3 scripts/preflight.py verify-webhook
sudo docker logs --tail=100 traffic-limiter
```

Health checks liveness, not end-to-end operation. The signature probe sends `{}` (no user event) and expects unsigned 401 and signed 400.

## Acceptance test

Create a disposable ACTIVE user with a valid expiry, both squads, 50–100 MB quota and `NO_RESET`. Follow logs with `docker logs -f --since 1m traffic-limiter` (Ctrl+C to exit).

1. Edit the user's description. Expect a numeric ID in `user.modified` logs.
2. Consume more than the quota through Basic and verify the quota counter does not rise for this traffic.
3. Consume the quota through WhiteList and wait for panel accounting and `user.limited`. Expect `whitelist: blocked (whitelist squad removed, basic still available)` and no handler error.
4. Check the panel: ACTIVE, traffic limit 0, NO_RESET, Basic retained, WhiteList removed. Refresh the subscription and verify actual client connectivity.
5. Reset traffic manually, confirm original quota/strategy and both squads are restored, repeat the full cycle. Separately test disabled/expired and non-WhiteList users to verify no unintended access.

`handler completed` alone may mean no action was required. Quota enforcement is not instantaneous; brief LIMITED periods are possible. Blocking sets `NO_RESET`, so do not assume periodic panel resets will automatically renew WhiteList; arrange a verified reset/renewal signal. Reconciliation only covers known users.

## Diagnostics

```bash
sudo python3 scripts/preflight.py check
sudo docker logs --since 15m traffic-limiter
sudo docker logs --since 15m remnawave 2>&1 | grep -Ei 'webhook|limited|exceeded|error|401|403'
```

401 webhook: verify matching secret and signature. 403 API: check Users scopes. EOF/fetch failed: check shared network and exact URL; do not weaken the public reverse proxy. Empty ID: wrong code/API shape. SQLite permission denied: check UID/GID 65532 and mount. Basic poller disabled is normal. If LIMITED persists, investigate API/event errors without deleting SQLite. Distroless has no shell/printenv. Redact logs and never print tokens. After env changes, recreate rather than restart the container.

## Backup, restore, update, uninstall

`sudo bash backup.sh` creates a **private** archive of the exact running image, current configuration, source snapshot and SQLite; stops only the limiter briefly and checks the copied database. Default location: `/root/traffic-limiter-backups/`. Keep encrypted off-host copies and checksum. It does not back up panel PostgreSQL or nodes. Events may be missed during downtime.

Restore only to the same panel database/IDs and squads (or explicitly migrate state). Verify SHA256, extract privately, read `RESTORE.txt`, load the image with `docker load -i image.tar`, tag the ID in `image-id.txt` as `traffic-limiter:local`, move the previous app directory safely aside, copy the saved app into place, ensure `.env` mode 600 and data owned by 65532:65532. Image architecture must match. Start from the root of the restored project:

```bash
sudo docker compose --env-file .env -f deployments/docker-compose.yml up -d --no-build --force-recreate traffic-limiter
```

For migration from the earlier patched edition, make its own private backup first, preserve the old checkout/image, stop the old container in a maintenance window, copy config/data to the reviewed new directory, add `REMNAWAVE_NETWORK` and independent `STATE_API_TOKEN` if missing, remove only the stopped old limiter container, then run `install.sh` and explicitly confirm reusing data. Do not migrate old UUID keys blindly or reuse state against a different panel. Existing working installations do not need to migrate just to prepare a fork.

For subsequent Release Edition upgrades, save the old source revision before checking out the reviewed candidate. Run `sudo bash update.sh`. It backs up the old image and SQLite, tests candidate sources in a separate container, builds and recreates only the limiter, and attempts image rollback on startup/probe failure. It does not automatically undo database/panel mutations; the source snapshot may reflect the candidate, so preserve your old commit separately. Validate the full test cycle after an upgrade.

Before `sudo bash uninstall.sh`, back up and plan recovery of paid quotas and redirect/disable the webhook as appropriate. Confirm REMOVE; only the limiter container is removed. Configuration, data, image and panel are retained. Uninstall does not restore user quotas.

For additional details see the [Russian guide](INSTALL-RU.md) and [security policy](../SECURITY.md).
