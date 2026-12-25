#!/bin/sh
# Run from the Lab 2 workspace after building the stack and running "down".
set -eu
case ${1-} in
  started|healthy) mode=$1 ;;
  *) echo 'Usage: sh tests/measure.sh started|healthy' >&2; exit 2 ;;
esac
[ -f compose.yaml ] && [ -f .env ] || { echo 'Missing compose.yaml or .env' >&2; exit 1; }
file=$(mktemp)
log=$(mktemp)
trap 'rm -f "$file" "$log"' EXIT
trap 'exit 1' INT TERM
cat > "$file" <<YAML
services:
  db:
    entrypoint: ["/bin/sh", "-c", "sleep 10; exec docker-entrypoint.sh postgres"]
  api:
    depends_on:
      db:
        condition: service_$mode
YAML
dc() { docker compose -f compose.yaml -f "$file" "$@"; }
dc config -q
existing=$(dc ps -aq)
[ -z "$existing" ] || { echo 'Use compose down first. Keep the volume.' >&2; exit 1; }
port=${LAB_PORT:-$(sed -n 's/^LAB_PORT=//p' .env)}
port=${port:-8080}
case $port in *[!0-9]*) exit 2 ;; esac
echo 'condition,trial,db_start,sql_ok,api_start,ready_ok,saw_503'
for trial in 1 2 3; do
  db='' sql='' api='' ready='' outage=no
  start=$(date +%s)
  dc up -d --no-build >"$log" 2>&1 &
  pid=$!
  while [ -z "$ready" ] || [ -z "$sql" ] || [ -z "$api" ]; do
    now=$(date +%s)
    if [ "$((now-start))" -gt 65 ]; then
      kill "$pid" 2>/dev/null || true
      wait "$pid" || true
      tail -n 10 "$log" >&2
      echo 'Timeout. Inspect compose ps and logs, then run compose down.' >&2
      exit 1
    fi
    if [ -z "$db" ]; then
      id=$(dc ps -q --status running db)
      if [ -n "$id" ]; then db=$(date +%s); fi
    fi
    if [ -z "$api" ] && [ -n "$(dc ps -q --status running api)" ]; then api=$(date +%s); fi
    if [ -n "$db" ] && [ -z "$sql" ] && docker exec "$id" sh -c \
       'PGPASSWORD="$POSTGRES_PASSWORD" psql -h 127.0.0.1 -U notes -d notes -v ON_ERROR_STOP=1 -c "SELECT key, content FROM notes LIMIT 0"' >/dev/null 2>&1; then
      sql=$(date +%s)
    fi
    if [ -n "$api" ] && [ -z "$ready" ]; then
      code=$(curl -q --noproxy '*' --max-time 4 -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/ready" || true)
      case $code in 503) outage=yes ;; 200) ready=$(date +%s) ;; esac
    fi
    sleep 0.4
  done
  wait "$pid" || { tail -n 10 "$log" >&2; exit 1; }
  printf '%s,%s,%s,%s,%s,%s,%s\n' "$mode" "$trial" "$db" "$sql" "$api" "$ready" "$outage"
  dc down >&2
done
