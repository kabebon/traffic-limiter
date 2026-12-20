# Changelog

## v1.0.0-rc.1 — Release candidate

### Previously deployed compatibility patch (runtime behavior retained)
- Numeric Remnawave v3 user IDs in incoming webhook shapes, API user decoding and PATCH bodies; squad/node UUIDs remain UUIDs.
- Same-host HTTP client headers for the exact `http://remnawave:3000` endpoint; existing Bearer authentication remains enabled.
- Diagnostic webhook event/handler logs without logging full payloads.
- SQLite reconciliation snapshot to avoid holding an open cursor during callbacks that need the sole connection.
- Avoid a second traffic reset in response to a panel reset webhook.
- Skip inappropriate WhiteList block/reset operations for nonmembers or disabled/expired users in the guarded paths.
- Dispatch `user.created` and `user.modified`; retain regression tests for numeric IDs, request shapes and mock block/reset flow.

### New release packaging (not deployed on the original server)
- English/Russian documentation and same-host standalone profile template.
- Interactive install, shared network selection, configuration and read-only API preflight, local signature probe.
- Parameterized Compose external network; default remains `remnawave-network`.
- Private backup wrapper, tested-source update workflow with image rollback attempt, uninstall preserving database.
- Public-tree check, deployment unit tests, GitHub Actions CI and manually gated GHCR multiarchitecture workflow.
- Security guidance, contribution templates and attribution/rights notice.

### Known gaps
- No migration of old UUID-keyed SQLite records, no support claim for older or newer panel versions.
- No automatic renewal scheduler replacing `NO_RESET`, no guarantee of exact byte limits or uninterrupted connection.
- Webhook acknowledgment is asynchronous; SQLite/panel writes are not atomic; reconciliation covers known users only. Optional upstream paths are out of release scope.
- Stable release pending full Go/Docker CI, deployment script validation, rights clearance and functional acceptance tests.
