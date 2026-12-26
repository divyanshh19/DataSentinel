#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
internal "/jobs/${1:?provide a run UUID}" | python3 -c 'import sys,json;v=json.load(sys.stdin)["result"]["freshness"];print("Age at validation (hours)",v);sys.exit(v is None or v>float(sys.argv[1]))' "${FRESHNESS_HOURS:-24}"
