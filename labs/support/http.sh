#!/bin/sh
# Sourced by each public smoke test. Never follow redirects or use a proxy.
set -eu
usage() {
  echo "Usage: sh tests/smoke-test.sh [http://127.0.0.1:PORT]" >&2
  exit 2
}
[ "$#" -le 1 ] || usage
base=${1-http://127.0.0.1:8080}
case $base in
  http://127.0.0.1:*|http://localhost:*) port=${base##*:} ;;
  *) usage ;;
esac
case $port in ''|*[!0-9]*|??????*) usage ;; esac
[ "$port" -ge 1 ] && [ "$port" -le 65535 ] || usage
case $base in "http://127.0.0.1:$port"|"http://localhost:$port") ;; *) usage ;; esac

http() {
  route=$1
  shift
  result=$(curl -q -sS --noproxy '*' --connect-timeout 3 --max-time 8 \
    --max-filesize 1048576 -w '\n%{http_code}' "$@" "$base$route")
  code=$(printf '%s\n' "$result" | tail -n 1)
  if [ "$code" != 200 ]; then echo "$route → HTTP $code" >&2; return 1; fi
  printf '%s\n' "$result" | sed '$d'
}

# Parse JSON in a disposable sandbox. Learners need no Python on the host.
check_json() {
  docker run --rm -i --network none --read-only --memory=64m --cpus=0.5 \
    python:3.13.12-slim-bookworm python -I -c "$1" "$2"
}
