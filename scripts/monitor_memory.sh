#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
usage=$(free -m | awk '/^Mem:/{print 100*($2-$7)/$2}')
check "$usage" "${MEMORY_LIMIT:-85}"
