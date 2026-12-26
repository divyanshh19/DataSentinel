#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
usage=$(ps -eo pcpu= | awk -v n="$(getconf _NPROCESSORS_ONLN)" '{s+=$1} END{print s/n}')
check "$usage" "${CPU_LIMIT:-85}"
