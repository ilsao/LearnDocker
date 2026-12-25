#!/bin/sh
# Only load a trusted archive into a new, isolated Compose database.
set -eu
[ "$#" -eq 2 ] || { echo 'Usage: sh scripts/restore.sh file.dump ldrestore-NAME' >&2; exit 2; }
[ -s "$1" ] && [ -f "$1" ] || { echo 'Missing archive' >&2; exit 1; }
target=$2
case $target in
  *[!a-z0-9-]*) exit 2 ;;
  ldrestore-?*) ;;
  *) echo 'Use a fresh ldrestore- prefix' >&2; exit 2 ;;
esac
restore() { docker compose -f compose.yaml -p "$target" "$@"; }
containers=$(restore ps -aq)
volumes=$(docker volume ls -q --filter "label=com.docker.compose.project=$target")
networks=$(docker network ls -q --filter "label=com.docker.compose.project=$target")
existing=$(docker volume ls -q --filter "name=^${target}_pgdata$")
[ -z "$containers$volumes$networks$existing" ] || { echo 'Target already in use' >&2; exit 1; }
restore up -d --wait --wait-timeout 90 db
restore exec -T db pg_restore -U notes -d notes --clean --if-exists --no-owner \
  --no-privileges --exit-on-error --single-transaction < "$1"
restore exec -T db psql -U notes -d notes -v ON_ERROR_STOP=1 -c 'SELECT count(*) FROM notes'
echo "Restored into $target. Compare all values before cleanup."
