#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
umask 077
temp=$(mktemp)
trap 'rm -f -- "$temp"' EXIT
trap 'echo "$(date -u +%FT%TZ) $0 failed on line $LINENO" >&2' ERR
echo "$(date -u +%FT%TZ) $0 started" >&2
GATEWAY="${GATEWAY:-http://127.0.0.1:3000}"
DATA="${DATA:-http://127.0.0.1:8000}"
internal() {
 local path=$1
 shift
 curl --max-time 30 -fsS "$DATA$path" -H "x-service-key: ${SERVICE_KEY:?}" -H "x-org: ${ORG:?}" "$@"
}
check() {
 echo "$1% used, $2% threshold"
 awk -v used="$1" -v limit="$2" 'BEGIN {exit (used>=limit)}'
}
