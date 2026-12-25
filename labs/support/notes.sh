#!/bin/sh
# Write one unique test note and verify both versions through the public API.
check_notes() {
  prefix=$1
  live=$(http "$prefix/live")
  ready=$(http "$prefix/ready")
  key="smoke-$(date +%s)-$$"
  note="$prefix/notes/$key"
  put() { http "$note" -X PUT -H 'Content-Type: application/json' -d "$1"; }
  created=$(put '{"content":"Hello Compose"}')
  first=$(http "$note")
  updated=$(put '{"content":"Docker 更新"}')
  second=$(http "$note")
  printf '%s\0' "$live" "$ready" "$created" "$first" "$updated" "$second" | check_json '
import json, sys
live, ready, *rows = map(json.loads, sys.stdin.buffer.read().split(b"\0")[:-1])
assert live["status"] == "ok" and ready["status"] == "ready"
for actual, text in zip(rows, ["Hello Compose"]*2 + ["Docker 更新"]*2, strict=True):
    assert actual == {"key":sys.argv[1], "content":text}, actual
print("PASS live, ready, PUT, GET, update, readback:", sys.argv[1])
' "$key"
}
