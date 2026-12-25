#!/bin/sh
# Read-only topology checks plus disposable HTTP notes. No stop or down here.
set -eu
docker compose config -q
for name in gateway api db; do
  id=$(docker compose ps -q "$name")
  [ -n "$id" ] && [ "$(docker inspect -f '{{.State.Health.Status}}' "$id")" = healthy ] || {
    echo "$name is not healthy" >&2; exit 1
  }
done
networks() {
  docker inspect -f '{{range $name, $n := .NetworkSettings.Networks}}{{println $name}}{{end}}' "$(docker compose ps -q "$1")"
}
front=$(networks gateway)
back=$(networks db)
both=$(networks api)
[ -n "$front" ] && [ -n "$back" ] && [ "$front" != "$back" ] || exit 1
[ "$(printf '%s\n' "$front" "$back" | sort)" = "$(printf '%s\n' "$both" | sort)" ] || exit 1
for name in api db; do
  id=$(docker compose ps -q "$name")
  published=$(docker port "$id")
  [ -z "$published" ] || { echo "$name exposes a host port" >&2; exit 1; }
  docker compose exec -T "$name" test -s /run/secrets/db_password
done
docker compose exec -T gateway test ! -e /run/secrets/db_password
docker compose exec -T gateway nc -z -w 2 api 8000
dbip=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$(docker compose ps -q db)")
for target in db "$dbip"; do
  if docker compose exec -T gateway nc -z -w 2 "$target" 5432; then
    echo 'Unexpected gateway → db connection' >&2
    exit 1
  fi
done
docker compose exec -T api python -c 'import socket; socket.create_connection(("db",5432),2).close()'
sh tests/smoke-test.sh "http://127.0.0.1:${LAB_PORT:-8080}"
echo 'PASS topology and HTTP. Review image layers, persistence, restore and handoff separately.'
