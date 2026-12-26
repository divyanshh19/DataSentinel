#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
df -h "$ROOT"
du -sh "$ROOT"/datasets
usage=$(df -P "$ROOT"|awk 'NR==2{gsub("%","",$5);print $5}')
check "$usage" "${DISK_LIMIT:-85}"
