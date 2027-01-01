#!/usr/bin/env bash
# Neutral measurement-only controls; not physical acceptance.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENGINE="$(realpath "$1")"; OUT="$(realpath -m "$2")"; MODE="$3"
test -x "$ENGINE"; test "$MODE" = candidate || test "$MODE" = legacy
mkdir -p "$OUT/$MODE"
export GALLIVM_PERF=no_aos_sampling LIBGL_ALWAYS_SOFTWARE=1
export XDG_RUNTIME_DIR="${RUNNER_TEMP:?}/soft-stage2diag-runtime"
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
export XDG_DATA_HOME="$RUNNER_TEMP/soft-stage2diag-data-$MODE" XDG_CONFIG_HOME="$RUNNER_TEMP/soft-stage2diag-config-$MODE" XDG_CACHE_HOME="$RUNNER_TEMP/soft-stage2diag-cache-$MODE"
mkdir -p "$XDG_DATA_HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
PROJECT="$ROOT/project"
FAILED=0
function failed() { echo "$MODE $*" >> "$OUT/failed-cases.txt"; FAILED=1; }
function engine() { xvfb-run -a -s '-screen 0 960x540x24' timeout 600 "$ENGINE" --path "$PROJECT" --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --fixed-fps 60 --resolution 960x540 "$@"; }
# Small known-value asynchronous copy control before running traces.
if ! engine --script res://tagged_copy_control.gd > "$OUT/$MODE/copy-control.log" 2>&1 || ! grep -q 'TAGGED_COPY_CONTROL received=8 expected=8 errors=0 complete=true' "$OUT/$MODE/copy-control.log"; then
    failed 'known-value copy control'
    exit 0 # Preserve failure and don't claim origin validation.
fi
for scene in standing lean75 inverted front_press side_press sudden_stop; do
    reps=1
    if [ "$scene" = lean75 ] || [ "$scene" = sudden_stop ]; then reps=2; fi
    for rep in $(seq 1 "$reps"); do
        d="$OUT/$MODE/$scene-$rep"; mkdir -p "$d"
        if ! engine res://soft_body_stage1_native.tscn -- stage2=1 trace=1 scenario="$scene" pads=2 radius=.065 weight=weak fps=60 cell=.0252 fine=0 plate_thickness=.30 steps=1 body_fat=.5 glide=0 glide_neck=-1 glide_meta=valid glide_expect=off out="$d" film_every=0 > "$d/native.log" 2>&1; then failed "$scene-$rep native"; continue; fi
        if ! grep -q 'SOFT_BODY_STAGE1_RUN .* failures=0' "$d/native.log" || grep -q 'SCRIPT ERROR' "$d/native.log"; then failed "$scene-$rep log"; continue; fi
        test -s "$d/tagged-setup.json" && test -s "$d/tagged-readback.jsonl" && test -s "$d/tagged-status.json" || failed "$scene-$rep missing tagged data"
    done
done
if [ "$MODE" = candidate ]; then
    # Native initial-state geometry eligibility without changing admission.
    for scene in front_press side_press; do
        for fine in 0 .0084; do
            d="$OUT/$MODE/grid-$scene-$fine"; mkdir -p "$d"
            if ! engine res://soft_body_stage1_native.tscn -- stage2=1 grid_preflight=1 scenario="$scene" pads=2 radius=.065 weight=weak fps=60 cell=.0252 fine="$fine" plate_thickness=.30 steps=1 body_fat=.5 glide=1 glide_neck=-1 glide_meta=valid glide_expect=observe out="$d" film_every=0 > "$d/native.log" 2>&1 || ! test -s "$d/grid_preflight.json"; then failed "grid-$scene-$fine"; fi
        done
    done
fi
echo "$FAILED" > "$OUT/$MODE/status.txt"
exit 0
