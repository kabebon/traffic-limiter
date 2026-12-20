#!/usr/bin/env python3
"""Local Docker setup and read-only checks. Never print environment values or API bodies."""
import argparse
import getpass
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / '.env'
COMPOSE = ROOT / 'deployments/docker-compose.yml'


def docker(*args):
    return subprocess.check_output(['docker', *args], stderr=subprocess.DEVNULL, text=True)


def inspect(name):
    return json.loads(docker('inspect', name))[0]


def container_env(c):
    return dict(x.split('=', 1) for x in c['Config']['Env'] if '=' in x)


def config():
    cfg = json.loads(docker('compose', '--env-file', str(ENV), '-f', str(COMPOSE), 'config', '--format', 'json'))
    service = cfg['services']['traffic-limiter']
    return service['environment'], cfg['networks']['remnawave-net']['name']


def fail(msg):
    raise SystemExit(msg)


def valid_uuid(value):
    try:
        return str(uuid.UUID(value)) == value.lower() and uuid.UUID(value).int != 0
    except (ValueError, AttributeError, TypeError):
        return False


def network_options(panel):
    return sorted(name for name, net in panel['NetworkSettings']['Networks'].items()
                  if name not in {'host', 'bridge', 'none'} and 'remnawave' in (net.get('Aliases') or []) + (net.get('DNSNames') or []))


def safe_value(value):
    # Docker Compose interpolation and shell metacharacters are not accepted by this installer.
    return bool(re.fullmatch(r'[A-Za-z0-9._~+/:=-]+', value or '')) and not value.startswith('REPLACE_')


def setup(panel):
    if ENV.exists():
        fail('Existing .env preserved. Edit it manually; no credentials overwritten.')
    nets = network_options(panel)
    if not nets:
        fail('No user-defined Docker network with the remnawave DNS alias found.')
    if len(nets) == 1:
        network = nets[0]
    else:
        for i, n in enumerate(nets, 1):
            print(f'{i}. {n}')
        selection = input('Select panel network number: ').strip()
        if not selection.isdigit() or not 1 <= int(selection) <= len(nets):
            fail('Invalid network selection.')
        network = nets[int(selection)-1]
    print('Selected shared Docker network:', network)
    pe = container_env(panel)
    secret = pe.get('WEBHOOK_SECRET_HEADER') or pe.get('WEBHOOK_SECRET') or ''
    if not secret:
        fail('Panel webhook secret not found in container environment. Configure the panel first.')
    token = getpass.getpass('Remnawave Users API token (hidden): ').strip()
    basic = input('Basic internal squad UUID: ').strip().lower()
    wl = input('WhiteList internal squad UUID: ').strip().lower()
    if not valid_uuid(basic) or not valid_uuid(wl) or basic == wl:
        fail('Two different nonzero squad UUIDs required.')
    if not safe_value(token) or not safe_value(secret) or len(secret) < 32 or not safe_value(network):
        fail('Invalid token, webhook secret (<32 characters or unsupported characters), or network name.')
    values = {'REMNAWAVE_NETWORK': network, 'REMNAWAVE_API_TOKEN': token,
              'WEBHOOK_SECRET_VALUE': secret, 'BASIC_SQUAD_UUID': basic,
              'WHITELIST_SQUAD_UUID': wl, 'STATE_API_TOKEN': secrets.token_hex(32)}
    lines = (ROOT / '.env.example').read_text().splitlines()
    text = '\n'.join(f'{line.split("=", 1)[0]}={values[line.split("=", 1)[0]]}'
                     if line.split('=', 1)[0] in values else line for line in lines) + '\n'
    fd = os.open(ENV, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(text)
    print('Created private .env (mode 600).')


# Only read from the API. No PATCH, reset, enable or other write probes.
NODE = r'''
let input = "";
process.stdin.on("data", c => input += c);
process.stdin.on("end", async () => {
  try {
    const cfg = JSON.parse(input);
    const headers = {Authorization: "Bearer " + cfg.token, Accept: "application/json",
      "X-Forwarded-Proto": "https", "X-Forwarded-For": "127.0.0.1", "X-Real-IP": "127.0.0.1"};
    const r = await fetch("http://remnawave:3000/api/users?size=1", {headers,
      redirect: "manual", signal: AbortSignal.timeout(10000)});
    console.log("Users list: HTTP " + r.status);
    if (r.status !== 200) { process.exitCode = 1; return; }
    let body;
    try { body = await r.json(); } catch { console.log("Non-JSON API response"); process.exitCode = 1; return; }
    const candidates = Array.isArray(body) ? body : [body.response, body.data, body.users, body.response?.users, body.response?.data].find(Array.isArray);
    if (candidates?.length) {
      const id = candidates[0].id;
      if (!/^\d+$/.test(String(id))) { console.log("Warning: user ID shape differs from validated v3 profile."); return; }
      const u = await fetch("http://remnawave:3000/api/users/" + id, {headers,
        redirect: "manual", signal: AbortSignal.timeout(10000)});
      console.log("User by ID: HTTP " + u.status);
      if (u.status !== 200) process.exitCode = 1;
    } else console.log("User-by-ID check skipped (empty list or unknown envelope).");
  } catch (e) { console.log("API transport failure: " + (e.cause?.code || e.name)); process.exitCode = 1; }
});
'''


def check(panel):
    if not ENV.is_file() or ENV.is_symlink() or ENV.stat().st_mode & 0o077:
        fail('Expected a regular private .env (chmod 600).')
    e, net = config()
    if net not in network_options(panel):
        fail('Compose network does not contain panel alias remnawave.')
    pe = container_env(panel)
    if e.get('REMNAWAVE_PANEL_URL') != 'http://remnawave:3000' or pe.get('APP_PORT', '3000') != '3000':
        fail('Only the validated same-host remnawave:3000 profile is supported by this installer.')
    for key in ('REMNAWAVE_API_TOKEN', 'WEBHOOK_SECRET_VALUE', 'STATE_API_TOKEN'):
        if not safe_value(e.get(key)) or (key != 'REMNAWAVE_API_TOKEN' and len(e[key]) < 32):
            fail('Missing or invalid ' + key)
    if len({e['WEBHOOK_SECRET_VALUE'], e['STATE_API_TOKEN'], e['REMNAWAVE_API_TOKEN']}) != 3:
        fail('Use independent state token, API token and webhook secret.')
    panel_secret = pe.get('WEBHOOK_SECRET_HEADER') or pe.get('WEBHOOK_SECRET') or ''
    if not hmac.compare_digest(e['WEBHOOK_SECRET_VALUE'], panel_secret):
        fail('Webhook secret mismatch; no values printed.')
    a, b = e.get('BASIC_SQUAD_UUID'), e.get('WHITELIST_SQUAD_UUID')
    if not valid_uuid(a) or not valid_uuid(b) or a.lower() == b.lower():
        fail('Invalid or identical squad UUIDs.')
    for key in ('BASIC_NODE_UUIDS', 'BOT_WEBHOOK_URL', 'ADMIN_TOKEN', 'FAILOVER_CONFIG'):
        if e.get(key):
            fail('Unsupported nonempty setting for standalone release profile: ' + key)
    if str(e.get('SUBPROXY_ENABLED', '')).lower() not in ('false', '0'):
        fail('Set SUBPROXY_ENABLED=false for this profile.')
    if e.get('DB_PATH') != '/data/state.sqlite' or e.get('HTTP_LISTEN') != ':8080':
        fail('Unexpected DB_PATH or HTTP_LISTEN.')
    for key in ('RECONCILE_INTERVAL_SEC', 'HTTP_TIMEOUT_SEC'):
        if not str(e.get(key, '')).isdigit() or int(e[key]) <= 0:
            fail('Expected positive integer: ' + key)
    if pe.get('WEBHOOK_ENABLED', '').lower() != 'true' or pe.get('WEBHOOK_URL') != 'http://traffic-limiter:8080/webhook':
        print('ACTION REQUIRED: configure panel WEBHOOK_ENABLED=true and WEBHOOK_URL=http://traffic-limiter:8080/webhook; recreate panel using its own deployment instructions.')
    else:
        print('Panel webhook configuration matches.')
    # Image tags may be floating; this is only an advisory version hint.
    print('Panel image:', panel['Config']['Image'])
    try:
        logs = subprocess.check_output(['docker', 'logs', '--tail', '2000', 'remnawave'], stderr=subprocess.STDOUT, text=True)
        versions = re.findall(r'Remnawave Backend v(\d+\.\d+\.\d+)', logs)
        print('Panel version (startup log):', versions[-1] if versions else 'unknown; verify in panel UI')
        if versions and versions[-1] != '3.4.5':
            fail('Unvalidated panel version. Review compatibility before running the installer.')
    except subprocess.CalledProcessError:
        print('Panel version unknown; verify 3.4.5 manually.')
    result = subprocess.run(['docker', 'exec', '-i', 'remnawave', 'node', '-e', NODE],
                            input=json.dumps({'token': e['REMNAWAVE_API_TOKEN']}), text=True, timeout=30)
    if result.returncode:
        fail('API read preflight failed. Check Users scopes and transport.')
    print('Read-only preflight OK. Squad membership, PATCH permission and real webhook delivery still need a functional test.')


def verify_webhook():
    e, _ = config()
    # {} cannot cause any mutation: handler requires an event name.
    body = b'{}'
    secret = e['WEBHOOK_SECRET_VALUE'].encode()
    sig = hmac.new(secret, body, hashlib.sha256).hexdigest()
    for signature, expected, message in [(None, 401, 'missing signature'), (sig, 400, 'missing event type')]:
        headers = {'Content-Type': 'application/json'}
        if signature:
            headers['X-Remnawave-Signature'] = signature
        req = urllib.request.Request('http://127.0.0.1:8088/webhook', data=body, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                code, text = r.status, r.read(1024).decode()
        except urllib.error.HTTPError as ex:
            code, text = ex.code, ex.read(1024).decode()
        if code != expected or message not in text:
            fail('Local webhook validation did not match expected behavior.')
    print('Local webhook signature validation OK (no user event sent).')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['setup', 'check', 'verify-webhook'])
    args = parser.parse_args()
    if args.action == 'verify-webhook':
        verify_webhook()
        return
    panel = inspect('remnawave')
    if not panel['State']['Running']:
        fail('Panel container is not running.')
    if args.action == 'setup':
        setup(panel)
    else:
        check(panel)


if __name__ == '__main__':
    try:
        main()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError, ValueError, KeyError) as e:
        # Do not echo subprocess outputs or potentially credential-bearing arguments.
        fail('Preflight failed: ' + type(e).__name__)
