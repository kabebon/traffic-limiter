# v1.0.0-rc.1 — Remnawave 3.4.5 compatibility

Unofficial compatibility edition of kabebon/traffic-limiter. Standalone WhiteList quotas with unlimited Basic VPN traffic, without a Telegram bot.

## Highlights
- Remnawave v3 numeric user IDs and API request compatibility.
- Direct same-host Docker API connection, including documented local HTTP headers.
- Improved webhook diagnostics, SQLite reconciliation and guarded quota restoration.
- Bilingual guides, interactive setup and read-only preflight, private backup/update/uninstall scripts.
- Automated Go/Python/Docker CI and optional manually gated multiarchitecture GHCR workflow.

## Validation and limitations
The core scenario was observed working on Remnawave 3.4.5 with eGames on Ubuntu 24.04. A real panel logged successful user-limited blocking and reset handling. Full repeated end-to-end connectivity, new scripts, other versions and architectures must be verified before stable. Bot relay, subscription proxy and separate Basic quota are not supported by this release profile. Retain the SQLite database: it contains original quotas. Review SECURITY.md and install/migration instructions before deploying.

## Installation
See README and docs/INSTALL.md (English), docs/INSTALL-RU.md (Russian).

## Attribution
Original project: https://github.com/kabebon/traffic-limiter. Distribution is subject to upstream rights clearance. This text is a release draft, not proof of permission, published images or green GitHub CI. Update validation status only after actual checks.
