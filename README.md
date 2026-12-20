# Remnawave Traffic Limiter · v3 compatibility edition

[Русский README](README_RU.md) · [Installation (EN)](docs/INSTALL.md) · [Установка (RU)](docs/INSTALL-RU.md) · [Publishing checklist](docs/PUBLISHING.md)

Standalone Go service for **separate WhiteList traffic quotas and unlimited Basic VPN traffic** on Remnawave. This is an unofficial compatibility adaptation of [kabebon/traffic-limiter](https://github.com/kabebon/traffic-limiter), not an official Remnawave or eGames product.

**Release candidate: v1.0.0-rc.1** · Validated core scenario: Remnawave **3.4.5**, Ubuntu 24.04, same-host Docker, eGames deployment, no bot. New release scripts and GitHub workflows require validation on a real host / GitHub runner before marking a stable release.

## What it does

Basic nodes must use a user traffic consumption multiplier of `0`, WhiteList nodes `1`. Configure two distinct internal squads. When Remnawave marks a user `LIMITED`, the limiter verifies the event, fetches the user, stores the original quota/strategy in SQLite, removes the WhiteList squad, retains/adds Basic, sets an unlimited panel quota (`0`, `NO_RESET`), and reactivates the user. On an eligible traffic reset, the saved quota and WhiteList access can be restored.

```mermaid
flowchart LR
    P[Remnawave] -->|Signed webhook| L[Traffic Limiter]
    L -->|Bearer API on shared Docker network| P
    L <--> DB[(SQLite)]
    P --> B[Basic: unlimited]
    P --> W[WhiteList: quota]
```

A short interruption can occur while the panel changes status and propagates node configuration. This is not a hard per-packet limiter or a billing system. The panel quota is temporarily changed to unlimited; preserve SQLite to recover original limits.

## Quick start

On the existing panel host, with Docker Engine and Compose v2 already installed, obtain the source from your reviewed checkout. Do **not** run installation over an existing limiter; see the migration guide first.

```bash
cd /opt/traffic-limiter
sudo bash install.sh
```

The installer detects the shared Docker network, prompts for a Users API token and two squad UUIDs, copies the panel's webhook secret privately, generates a separate state API token, runs a read-only API preflight, builds the local image and checks the local HTTP server. It never changes the panel automatically. Configure the panel webhook yourself if required:

```dotenv
WEBHOOK_ENABLED=true
WEBHOOK_URL=http://traffic-limiter:8080/webhook
# Keep the existing WEBHOOK_SECRET_HEADER in the panel.
```

Use the panel's actual deployment procedure when changing its environment. Then test a disposable user as described in the [installation guide](docs/INSTALL.md).

## Operations

| Command | Purpose |
| --- | --- |
| `sudo bash backup.sh` | Private backup of current image, .env, source snapshot and SQLite; briefly stops only the limiter |
| `sudo bash update.sh` | Test/build reviewed sources from this checkout; back up first; attempt image rollback on startup failure |
| `sudo bash uninstall.sh` | Remove limiter container only, preserve data and configuration |
| `sudo python3 scripts/preflight.py check` | Read-only panel API and configuration checks |
| `curl -fsS http://127.0.0.1:8088/healthz` | Local liveness (not end-to-end readiness) |

## Compatibility and security

| Scenario | Status |
| --- | --- |
| Remnawave 3.4.5, Ubuntu 24.04, eGames, standalone | Core block and reset events observed on a real deployment; client connectivity/full repeated cycle still requires operator verification |
| Other Remnawave releases, other architectures | Unverified |
| Basic quota polling, bot relay, subscription proxy, admin repay | Inherited optional code; outside the supported release profile, disabled by default |
| New installer/update/backup scripts | Local syntax and unit checks; not run on a live Docker host in this preparation |
| CI / GHCR multiarch | Workflows provided, not executed or published |

The HTTP API is bound to loopback on the host. Webhooks use HMAC-SHA256. Keep the shared Docker network trusted. The state API needs its own bearer token. Do not expose port 8080/8088 to the public Internet. See [SECURITY.md](SECURITY.md) for known limitations, including asynchronous acknowledgment and non-atomic panel/SQLite updates.

## Upstream and rights

Original implementation: **kabebon/traffic-limiter**. See [attribution and rights](NOTICE.md) and [historical upstream README](docs/UPSTREAM-README.md). This package is a local preparation for a GitHub fork, not a grant of redistribution rights. Obtain upstream permission before distributing archives/images. The publishing workflow is manual and gated; no GHCR images are currently published.

[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Publishing](docs/PUBLISHING.md)
