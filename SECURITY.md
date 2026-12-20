# Security policy

## Supported profile

Only the standalone, same-host Remnawave 3.4.5 profile is targeted. This is a release candidate, not an audited security product. Do not use the inherited bot relay, separate Basic poller, admin repay or subscription proxy until independently validated.

## Reporting

Use GitHub's private vulnerability reporting if the repository owner enables it; otherwise contact the fork maintainer privately. Never post credentials or exploitable details in a public issue. Include versions, a redacted description, and reproduction on a disposable test instance. Do not send live `.env`, subscriptions, databases, panel domain or user records.

## Deployment safeguards

- Keep the panel and limiter on a trusted shared Docker network. Host publishing is loopback-only. Do not route limiter endpoints to a public proxy.
- Use distinct high-entropy webhook and state API secrets and a dedicated Users API token. The underlying core allows an open state endpoint if the token is empty; the installer rejects that setup.
- Protect Docker daemon access (root-equivalent) and `.env`/backups (mode 600). Do not publish private backups, Docker exports or build caches.
- Keep the panel token scoped to required user reads/writes; the proven deployment used all Users permissions, not full-panel access. Review actual scopes before production.
- The inner HTTP request is not TLS encrypted; it relies on network isolation. Forwarded headers are only added by the retained client for the exact local endpoint. Never repurpose this to expose the panel or bypass someone else's access controls.
- Review dependencies, Actions and base images, pin audited digests/commit SHAs for your production release. The supplied workflows use major Actions tags and base image tags. Dependabot suggestions are not automatic deployment approvals.

## Known limitations

1. HMAC verification authenticates the body but does not add replay protection. Do not allow arbitrary access to the webhook listener.
2. Webhooks acknowledge before engine work finishes; failures may be logged without a retry from the panel. Reconciliation covers only recorded users. Monitor errors and user state; no durable queue is implemented.
3. API writes and SQLite commits are not a distributed transaction. An interruption can leave state inconsistent. The reconciler is not a substitute for preserving original quotas and checking the panel.
4. A blocked user is deliberately assigned `NO_RESET` and unlimited panel quota until a reset/restore signal. This service is not an automatic billing scheduler. Existing disabled/expired safeguards are not a comprehensive authorization audit; test lifecycle events and avoid manual conflicting changes.
5. The update script attempts to restore an old image on failed startup, but cannot undo API writes made by a newer image or guarantee schema compatibility. Restore SQLite only with a consistent corresponding panel state.
6. The scanner only checks a few filename/content patterns, not every secret type or Git history. Enable GitHub secret scanning/push protection where available and review all commits.
