#!/bin/sh
. "$(dirname "$0")/http.sh"
page=$(http /)
printf '%s' "$page" | grep -q '<form' || { echo 'Missing Notes form' >&2; exit 1; }
. "$(dirname "$0")/notes.sh"
check_notes /api
# TODO: extend the HTTP baseline with deployment checks and report manual evidence.
