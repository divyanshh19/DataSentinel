#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
docker compose exec -T mysql sh -c 'MYSQL_PWD="$DATA_PASSWORD" mysql -usentinel_data sentinel_data -e "SELECT COUNT(*) AS batches FROM pipeline_runs"'
