# GitHub publishing guide

[Подробные шаги на русском](PUBLISHING-RU.md).

1. Create a GitHub **fork** of [kabebon/traffic-limiter](https://github.com/kabebon/traffic-limiter). Preserve attribution and obtain permission for derivative distribution, archives and images before publishing releases. See [NOTICE](../NOTICE.md).
2. Suggested name `remnawave-traffic-limiter-v3`; description: standalone Remnawave 3.x limiter with separate WhiteList quotas and unlimited Basic VPN traffic. First tag `v1.0.0-rc.1`, not stable. The supplied snapshot has no verified upstream commit SHA.
3. Clone your fork to a separate workstation, create a branch, compare the prepared tree against the actual upstream revision and merge reviewed changes. Stage files, run `python3 scripts/check-public.py`, review `git diff --cached` and all relevant history before committing. Never publish private state/config, tokens or backups.
4. Enable Actions on the fork and verify CI. Run the new deployment scripts and complete the acceptance tests on an isolated real panel. Review/pin third-party Actions and base image revisions. No workflow has run on GitHub in this preparation.
5. After permissions clearance and passing gates, tag the reviewed commit and create a GitHub prerelease using [RELEASE-NOTES.md](RELEASE-NOTES.md). GHCR publishing is manual, tag-only, explicitly gated on rights confirmation; `gh workflow run docker.yml --ref v1.0.0-rc.1 -f rights_confirmed=true` (after obtaining permission). Check package access/visibility. AMD64/ARM64 build is configured, not verified here. No images have been published and no `latest` tag is produced.
6. Mark stable only after full CI, real host deployment/restore/rollback tests, end-to-end client connectivity and repeated quota cycle, and upstream permission.
