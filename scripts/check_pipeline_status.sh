#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
internal "/jobs/${1:?provide a run UUID}" | python3 -c 'import sys,json;r=json.load(sys.stdin);print(r["status"],r["processed"]);sys.exit(r["status"]=="FAILED")'
