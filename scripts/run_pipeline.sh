#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
id="${1:?provide a pipeline UUID}"
[[ "$id" =~ ^[a-f0-9-]{36}$ ]] || exit 2
internal /jobs -H "Idempotency-Key: ${RUN_KEY:-$(date +%s%N)}" -H 'Content-Type: application/json' -d "{\"pipeline_id\":\"$id\"}"
