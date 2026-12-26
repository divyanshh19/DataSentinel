#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
umask 077
mkdir -p .local/backups
docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -uroot --single-transaction --databases sentinel_app sentinel_data' | gzip > "$temp"
gzip -t "$temp"
cp "$temp" ".local/backups/$(date -u +%Y%m%dT%H%M%SZ).sql.gz"
