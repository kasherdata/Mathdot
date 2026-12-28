#!/bin/bash
# Fixed trusted test project only. No service or arbitrary task execution.
set -euo pipefail
cd "$(dirname "$0")"
exe="$1"
scratch=$(mktemp -d "$PWD/test-runs.XXXXXX")
for session in A B; do mkdir -p "$scratch/$session/cache" "$scratch/$session/config" "$scratch/$session/data"; done
run() {
  local session="$1"
  XDG_CACHE_HOME="$scratch/$session/cache" XDG_CONFIG_HOME="$scratch/$session/config" XDG_DATA_HOME="$scratch/$session/data" "$exe" --headless --path . --script res://fixture_run.gd -- "$session" > "$scratch/$session.log" 2>&1
}
run A & a=$!
run B & b=$!
wait "$a"
test "$(cat "$scratch/A/data/godot/app_userdata/Mathdot Native Agent Prototype/test-session.txt")" = A
# A must complete while B is still alive; then B completes with separate data.
kill -0 "$b"
wait "$b"
test "$(cat "$scratch/B/data/godot/app_userdata/Mathdot Native Agent Prototype/test-session.txt")" = B
grep 'RUN_' "$scratch/A.log" "$scratch/B.log"
echo PARALLEL_FIXTURE_OK
