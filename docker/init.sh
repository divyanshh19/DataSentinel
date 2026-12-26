#!/usr/bin/env bash
set -euo pipefail
MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot <<SQL
CREATE DATABASE sentinel_app;
CREATE DATABASE sentinel_data;
CREATE USER 'sentinel_app'@'%' IDENTIFIED BY '$APP_PASSWORD';
CREATE USER 'sentinel_data'@'%' IDENTIFIED BY '$DATA_PASSWORD';
GRANT ALL ON sentinel_app.* TO 'sentinel_app'@'%';
GRANT ALL ON sentinel_data.* TO 'sentinel_data'@'%';
SQL
