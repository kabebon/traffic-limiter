# Validation report — v1.0.0-rc.1

## Checks executed during release preparation

- Source provenance: `internal/`, `cmd/`, `go.mod`, `go.sum`, and `Dockerfile` compared byte-for-byte to the provided previously patched backup, no differences. New work is packaging, configuration, tooling and documentation only.
- `bash -n`: all top-level and `scripts/` shell scripts passed syntax checks.
- Python deployment helpers: 4 unittest cases passed (network selection, validation, private `.env` creation/no overwrite, signed non-mutating webhook probe).
- YAML: Compose, CI, Docker publishing and Dependabot files parsed successfully. Parsing is not execution or a guarantee of valid platform semantics.
- Go: `internal/remnawave` and `internal/webhook` unit tests passed using Go 1.23.2 in a temporary module with the same source files; `internal/config` compiled. This was a subset, not the full Go 1.26 build.
- Public tree: filename/credential-pattern scan passed (70 files); staged private .env and staged token-like string negative tests passed, including a separate search for known deployment-specific identifiers from the private source context. No `.env`, private DB, live backup, logs, server domain or real squad UUIDs intentionally included. This is not a comprehensive secret/history/security audit.

## Evidence from the earlier real deployment

The operator supplied logs of successfully parsed `user.created` and `user.modified`, a reset handler reporting restored squads, and a `user.limited` handler reporting successful WhiteList block. The core was running on Remnawave 3.4.5 / Ubuntu 24.04 / eGames. This evidence does not establish a repeated block/reset cycle on the same user, full client connectivity, or general compatibility with other versions.

## Not executed here — required before stable release

- Full Go 1.26 dependency-resolved tests, especially SQLite/engine tests, `go vet`, and Docker image build/run for the release package. The preparation environment has Go 1.23 and no Docker daemon or access to the required Go module/toolchain downloads.
- Actual GitHub Actions / GHCR runs, AMD64 and ARM64 builds and architecture-specific runtime validation.
- Installation, upgrade, backup/restore and rollback scripts on a real host; actual end-to-end user lifecycle and negative tests with a separate panel.
- Upstream rights clearance, review of the diff against the chosen upstream commit, review of dependency obligations and Git history secret scanning.

Use the release as a candidate, not as evidence of stable or universally supported software. See the acceptance procedure in INSTALL.md / INSTALL-RU.md and the release gates in PUBLISHING.md.
