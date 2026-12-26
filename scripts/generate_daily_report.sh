#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
job="${1:?provide a completed run UUID}"
[[ "$job" =~ ^[a-f0-9-]{36}$ ]] || exit 2
curl -fsS "$GATEWAY/api/reports" -H "Authorization: Bearer ${ACCESS_TOKEN:?}" -H "Content-Type: application/json" -d "{\"runId\":\"$job\",\"kind\":\"quality\"}"
