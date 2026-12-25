#!/bin/sh
# Run from the Lab 2 solution root. No Compose commands in this workflow.
set -eu
project=${LD_PROJECT:-ldmanual}
case $project in ''|[!a-z0-9]*|*[!a-z0-9-]*) exit 2 ;; esac
api=$project-api
db=$project-db
net=$project-net
vol=$project-data
image=$project-api:local
marker=.ld-owner-$project

load_owner() {
  [ -f "$marker" ] && [ ! -L "$marker" ] || { echo 'Missing workspace marker' >&2; exit 1; }
  owner=$(cat "$marker")
  case $owner in ''|*[!0-9a-f]*) echo 'Invalid workspace marker' >&2; exit 1 ;; esac
  [ "${#owner}" = 32 ] || exit 1
  label="org.learndocker.manual=$owner"
}

owned() {
  docker "$1" inspect "$2" --format "$3" 2>/dev/null | grep -Fxq "$owner"
}
owned_container() {
  owned container "$1" '{{index .Config.Labels "org.learndocker.manual"}}'
}
start_db() {
  docker run -d --name "$db" --label "$label" --memory=384m --cpus=1 \
    --network "$net" --network-alias db -e POSTGRES_USER=notes -e POSTGRES_DB=notes \
    -e POSTGRES_PASSWORD -v "$vol:/var/lib/postgresql/data" \
    -v "$PWD/db/init.sql:/docker-entrypoint-initdb.d/01.sql:ro" postgres:17.9-bookworm
}

case ${1-} in
  up|recreate)
    DB_PASSWORD=$(sed -n 's/^DB_PASSWORD=//p' .env)
    [ -n "$DB_PASSWORD" ] || { echo 'Missing DB_PASSWORD' >&2; exit 1; }
    export DB_PASSWORD POSTGRES_PASSWORD="$DB_PASSWORD"
    ;;
  down)
    [ -e "$marker" ] || { echo 'No local manual deployment to remove.' >&2; exit 0; }
    load_owner
    docker info >/dev/null
    for name in "$api" "$db"; do
      if owned_container "$name"; then docker rm -f "$name"; fi
    done
    if owned network "$net" '{{index .Labels "org.learndocker.manual"}}'; then docker network rm "$net"; fi
    if owned volume "$vol" '{{index .Labels "org.learndocker.manual"}}'; then docker volume rm "$vol"; fi
    if owned image "$image" '{{index .Config.Labels "org.learndocker.manual"}}'; then docker image rm "$image"; fi
    rm "$marker"
    exit 0 ;;
  *) echo "Usage: sh scripts/manual.sh up|recreate|down" >&2; exit 2 ;;
esac
if [ "$1" = recreate ]; then
  load_owner
  owned_container "$db" && owned volume "$vol" '{{index .Labels "org.learndocker.manual"}}' || exit 1
  docker stop "$db"
  docker rm "$db"
  start_db
  exit 0
fi
for pair in "container $api" "container $db" "network $net" "volume $vol" "image $image"; do
  if docker "${pair% *}" inspect "${pair#* }" >/dev/null 2>&1; then
    echo "Already exists: $pair" >&2
    exit 1
  fi
done
(umask 077; set -C; openssl rand -hex 16 > "$marker")
load_owner
docker network create --label "$label" "$net"
docker volume create --label "$label" "$vol"
start_db
docker build --label "$label" -t "$image" api
docker run -d --init --memory=192m --cpus=0.5 --name "$api" --label "$label" \
  --network "$net" -p "127.0.0.1:${LAB_PORT:-8080}:8000" -e DB_HOST=db -e DB_PORT=5432 \
  -e DB_NAME=notes -e DB_USER=notes -e DB_PASSWORD "$image"
