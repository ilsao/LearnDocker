#!/bin/sh
. "$(dirname "$0")/http.sh"
live=$(http /live)
identity=$(http /)
printf '%s\0%s' "$live" "$identity" | check_json '
import json, sys
live, obj = map(json.loads, sys.stdin.buffer.read().split(b"\0"))
assert live == {"status":"ok"}, live
assert obj["message"] == sys.argv[1], obj
assert isinstance(obj["hostname"], str) and obj["hostname"], obj
assert type(obj["pid"]) == int and obj["pid"] > 0, obj
print("PASS /live + identity", obj)
' "${EXPECTED_MESSAGE-Hello Docker}"
