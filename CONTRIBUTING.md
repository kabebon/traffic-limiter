# Contributing

Keep upstream attribution and comply with the applicable permissions. Open a focused pull request against the reviewed fork revision. Explain the API version, test coverage and any state/schema implications.

```bash
python3 scripts/check-public.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
for script in *.sh scripts/*.sh; do bash -n "$script"; done
CGO_ENABLED=0 go test -timeout 120s ./...
go vet ./...
```

Use disposable users and mock APIs. Do not test with a production token or upload real database/log files. No changes to quota logic should be merged without block/reset/reblock and disabled/expired regression checks. Optional features must be tested separately before expanding the supported profile. See [SECURITY.md](SECURITY.md).
