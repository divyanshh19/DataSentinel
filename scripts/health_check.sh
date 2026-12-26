#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
curl -fsS "$GATEWAY/health"
curl -fsS "$DATA/health"
