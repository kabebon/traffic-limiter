#!/usr/bin/env python3
"""Conservative public-tree check, not a substitute for reviewing git history or a secret scanner."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
# In Git, inspect exactly the tracked and staged paths; in an archive, inspect all files.
in_git = (ROOT / '.git').exists()
if in_git:
    paths = [ROOT / x for x in subprocess.check_output(['git', '-C', str(ROOT), 'ls-files', '-z']).decode().split('\0') if x]
else:
    paths = [p for p in ROOT.rglob('*') if p.is_file()]
errors = []
for p in paths:
    name = p.relative_to(ROOT).as_posix()
    if p.is_symlink():
        errors.append((name, 'symlink')); continue
    if (p.name.startswith('.env') and p.name != '.env.example' or
        any(x in p.relative_to(ROOT).parts for x in ('data', 'backups', '__pycache__')) or
        re.search(r'\.(?:sqlite(?:-.*)?|db(?:-.*)?|bak(?:\..*)?|log|pem|key|p12|pfx|zip|tgz|tar(?:\.gz)?)$', name, re.I)):
        errors.append((name, 'private/generated file')); continue
    try:
        # Read the index as well as the working file: staged data can differ.
        indexed = subprocess.check_output(['git', '-C', str(ROOT), 'show', ':' + name], stderr=subprocess.DEVNULL).decode('utf-8') if in_git else ''
        working = p.read_text(encoding='utf-8') if p.is_file() else ''
        text = indexed + '\n' + working
    except (UnicodeError, subprocess.CalledProcessError, OSError):
        errors.append((name, 'unreadable index/file or binary requires manual review')); continue
    if re.search(r'-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----', text):
        errors.append((name, 'private key marker'))
    if re.search(r'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{12,})\b', text):
        errors.append((name, 'token-like value'))
    if p.name == '.env.example':
        for line in text.splitlines():
            if re.match(r'^(?:REMNAWAVE_API_TOKEN|WEBHOOK_SECRET_VALUE|STATE_API_TOKEN|ADMIN_TOKEN|BOT_WEBHOOK_SECRET|FAILOVER_CONFIG)=', line):
                value = line.split('=', 1)[1]
                if value and not value.startswith('REPLACE_'):
                    errors.append((name, 'non-placeholder credential'))
if errors:
    for name, why in errors:
        print(f'{name}: {why}', file=sys.stderr)
    sys.exit(1)
print(f'Public tree checks passed ({len(paths)} files); no guarantee about Git history or unknown secret formats.')
