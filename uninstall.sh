#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/scripts/common.sh"
require_host
printf '%s\n' 'Removal stops quota enforcement. First back up, plan how to handle blocked users, and reconfigure the panel webhook. The data directory and .env will be retained.'
read -r -p 'Type REMOVE to stop and remove only traffic-limiter: ' answer
[[ $answer == REMOVE ]] || exit 1
compose stop -t 30 traffic-limiter
compose rm -f traffic-limiter
printf '%s\n' 'Service removed. No panel, shared network, image or database was deleted.'
