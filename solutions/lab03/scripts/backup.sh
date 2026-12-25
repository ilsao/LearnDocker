#!/bin/sh
# Preserve complete dumps only, never replace an existing backup.
set -eu
[ "$#" -eq 1 ] || { echo 'Usage: sh scripts/backup.sh new.dump' >&2; exit 2; }
case $1 in -*|''|*/) exit 2 ;; esac
[ ! -e "$1" ] && [ ! -L "$1" ] || { echo 'Destination exists' >&2; exit 1; }
umask 077
temp=$(mktemp "$1.tmp.XXXXXX")
trap 'rm -f "$temp"' EXIT
trap 'exit 1' INT TERM
docker compose exec -T db pg_dump -U notes -d notes -Fc --no-owner --no-privileges > "$temp"
docker compose exec -T db pg_restore --list < "$temp" >/dev/null
ln "$temp" "$1"
echo "Saved $1"
