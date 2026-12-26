#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
docker compose logs --no-color --tail "${LINES:-500}" gateway data worker > "$temp"
echo "Log lines $(wc -l < "$temp")"
grep -Ei 'processing_error|failure|unavailable|retry' "$temp" | sed -E 's/^.*"event":"?([^",]+).*/\1/' | sort | uniq -c | sort -rn | head -20 || true
