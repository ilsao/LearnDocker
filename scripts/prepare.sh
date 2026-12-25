#!/bin/sh
# ARCH-2/3: only explicitly listed files can enter a learner download.
set -eu
usage() {
  echo "Usage: sh scripts/prepare.sh 1|2|3 NEW_DIRECTORY [--solution]" >&2
  exit 2
}
case $# in
  2) ;;
  3) [ "$3" = --solution ] || usage ;;
  *) usage ;;
esac
api=labs/lab02-multi-container/starter
case $1 in
  1) lab=labs/lab01-container-fundamentals ;;
  2) lab=labs/lab02-multi-container ;;
  3) lab=labs/lab03-reliable-deployment ;;
  *) usage ;;
esac
[ -n "$2" ] || usage
case $2 in
  /*) dest=$2 ;;
  *) dest="$PWD/$2" ;;
esac
cd "$(dirname "$0")/.."
mkdir -p "$(dirname "$dest")"
mkdir "$dest" || { echo "Choose a new, empty destination." >&2; exit 1; }

copy() {
  [ -f "$1" ] && [ ! -L "$1" ] || { echo "Missing or invalid: $1" >&2; exit 1; }
  mkdir -p "$dest/$(dirname "$2")"
  cp "$1" "$dest/$2"
}

copy "$lab/README.md" GUIDE.md
copy "$lab/worksheet.md" worksheet.md
copy "$lab/tests/smoke-test.sh" tests/smoke-test.sh
copy labs/support/http.sh tests/http.sh
copy labs/support/gitignore .gitignore
if [ "$1" = 1 ]; then
  copy "$lab/starter/app.py" app.py
  copy "$lab/starter/requirements.txt" requirements.txt
else
  for file in api/app.py api/requirements.txt; do copy "$api/$file" "$file"; done
  copy labs/support/notes.sh tests/notes.sh
  if [ "$1" = 2 ]; then
    for file in api/Dockerfile api/.dockerignore db/init.sql .env.example compose.yaml; do
      copy "$api/$file" "$file"
    done
    copy "$lab/tests/measure.sh" tests/measure.sh
  else
    copy "$api/db/init.sql" postgres/init.sql
    copy "$lab/starter/frontend/index.html" frontend/index.html
  fi
fi

if [ "$#" = 3 ]; then
  solution=solutions/lab0$1
  copy "$solution/README.md" README.md
  case $1 in
    1) files="Dockerfile Dockerfile.naive .dockerignore" ;;
    2) files="compose.yaml scripts/manual.sh" ;;
    3) files="compose.yaml compose.dev.yaml compose.deploy.yaml api/Dockerfile nginx/Dockerfile nginx/nginx.conf frontend/.dockerignore scripts/backup.sh scripts/restore.sh tests/acceptance.sh"
       copy "$api/api/.dockerignore" api/.dockerignore ;;
  esac
  for file in $files; do copy "$solution/$file" "$file"; done
fi
echo "Lab $1 → $dest"
