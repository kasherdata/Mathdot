#!/usr/bin/env bash
# Actual linked native neutral mechanical tests. Legacy checks numeric only.
# Stage2A is a narrow opt-in interface experiment, not full repair acceptance.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENGINE="$(realpath "$1")"; OUT="$(realpath -m "$2")"; MODE="$3"
test -x "$ENGINE"; test "$MODE" = candidate || test "$MODE" = legacy
mkdir -p "$OUT/$MODE/zero" "$OUT/$MODE/legacy"
export GALLIVM_PERF=no_aos_sampling LIBGL_ALWAYS_SOFTWARE=1
export XDG_RUNTIME_DIR="${RUNNER_TEMP:?}/soft-stage2-runtime"
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
export XDG_DATA_HOME="$RUNNER_TEMP/soft-stage2-data-$MODE" XDG_CONFIG_HOME="$RUNNER_TEMP/soft-stage2-config-$MODE" XDG_CACHE_HOME="$RUNNER_TEMP/soft-stage2-cache-$MODE"
mkdir -p "$XDG_DATA_HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
PROJECT="$ROOT/project"; M="$PROJECT/soft_body_stage1_metrics.py"
FAILED=0
function failed() { echo "$MODE $*" >> "$OUT/failed-cases.txt"; FAILED=1; }
function neutral() {
    local group="$1" name="$2" scenario="$3" pads="$4" radius="$5" weight="$6" rate="$7" fine="$8" fat="$9" g="${10}" neck="${11}" recipe="${12}" expect="${13}" film="${14}"
    local d="$OUT/$MODE/$group/$name"; mkdir -p "$d"
    if ! xvfb-run -a -s '-screen 0 960x540x24' timeout 600 "$ENGINE" --path "$PROJECT" --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --fixed-fps "$rate" --resolution 960x540 res://soft_body_stage1_native.tscn -- \
      stage2=1 scenario="$scenario" pads="$pads" radius="$radius" weight="$weight" fps="$rate" cell=.0252 fine="$fine" plate_thickness=.30 steps=1 body_fat="$fat" glide="$g" glide_neck="$neck" glide_meta="$recipe" glide_expect="$expect" out="$d" film_every="$film" > "$d/native.log" 2>&1; then
        failed "$group/$name native"; return 1
    fi
    if ! grep -q 'SOFT_BODY_STAGE1_RUN .* failures=0' "$d/native.log" || grep -q 'SCRIPT ERROR' "$d/native.log"; then failed "$group/$name log"; return 1; fi
    if ! python "$M" "$d" > "$d/metrics.log" 2>&1; then failed "$group/$name metrics"; return 1; fi
    if [ "$film" -gt 0 ]; then
        if ! ffmpeg -v error -framerate "$((rate/film))" -pattern_type glob -i "$d/film/*.jpg" -c:v libx264 -pix_fmt yuv420p -movflags +faststart -an "$d/motion.mp4"; then failed "$group/$name video"; return 1; fi
        rm -rf "$d/film"
    fi
    sha256sum "$d/moves.f32" > "$d/moves.sha256"
    return 0
}
function legacy_numeric() {
    local name="$1"; shift
    local d="$OUT/$MODE/legacy/$name"; mkdir -p "$d"
    if ! xvfb-run -a -s '-screen 0 960x540x24' timeout 600 "$ENGINE" --path "$PROJECT" --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --fixed-fps 60 --resolution 960x540 -- show=soft soft=1 moves="$d/legacy.mv" "$@" > "$d/native.log" 2>&1; then failed "legacy/$name native"; return; fi
    if grep -q 'SCRIPT ERROR' "$d/native.log"; then failed "legacy/$name script"; return; fi
    if ! python "$ROOT/legacy_moves.py" "$d/legacy.mv" "$d/metrics.json" --min-frames 60 > "$d/metrics.log" 2>&1; then failed "legacy/$name readback"; return; fi
    rm "$d/legacy.mv"
}
# Identical zero-glide inputs for old and new linked engines, always include.
for scene in standing lean75 inverted front_press side_press sudden_stop; do
    neutral zero "$scene" "$scene" 2 .065 weak 60 0 .5 0 -1 valid off 0 || true
done
if [ "$MODE" = candidate ]; then
    neutral zero-repeat lean75 lean75 2 .065 weak 60 0 .5 0 -1 valid off 0 || true
    # Do not launch the remaining expensive positive cases if no support
    # was selected or actual dispatch was not submitted in preflight.
    if neutral optin standing standing 2 .065 weak 60 0 .5 1 -1 valid active 0; then
        for scene in lean75 inverted front_press side_press sudden_stop backward_tilt release cylinders teleport; do
            neutral optin "$scene" "$scene" 2 .065 weak 60 0 .5 1 -1 valid active 4 || true
        done
        neutral optin facing-down-large facing_down 2 .10 weak 60 0 1 1 -1 valid active 4 || true
        neutral optin lean75-strong lean75 2 .065 strong 60 0 .5 1 -1 valid active 0 || true
        neutral optin lean75-half lean75 2 .065 weak 60 0 .5 .5 -1 valid active 0 || true
        neutral optin lean75-lean lean75 2 .065 weak 60 0 0 1 -1 valid observe 0 || true
        neutral optin lean75-single lean75 1 .065 weak 60 0 .5 1 -1 valid active 0 || true
        neutral optin front-fine front_press 2 .065 weak 60 .0084 .5 1 -1 valid active 4 || true
        neutral optin side-fine side_press 2 .065 weak 60 .0084 .5 1 -1 valid active 4 || true
        neutral optin part-on lean75 2 .065 weak 60 0 .5 0 1 valid active 0 || true
        neutral optin part-off lean75 2 .065 weak 60 0 .5 1 0 valid refused 0 || true
        neutral optin malformed lean75 2 .065 weak 60 0 .5 1 -1 malformed refused 0 || true
        neutral optin no-recipe lean75 2 .065 weak 60 0 .5 1 -1 none refused 0 || true
        neutral optin mismatch standing 2 .065 weak 60 0 .5 1 -1 pose_mismatch later_refused 0 || true
        for rate in 20 30 120; do neutral optin "stop-$rate" sudden_stop 2 .065 weak "$rate" 0 .5 1 -1 valid active 0 || true; done
    else
        failed 'positive neutral interface preflight failed; remaining positive cases intentionally skipped'
    fi
fi
# Existing clothed fixture: only numerical summaries retained, no screenshots.
legacy_numeric stomp clip=stomp to=3
legacy_numeric shake clip=shake to=3
legacy_numeric squeezed-forearm clip=press fine=.0084 to=3
legacy_numeric ball figure=ball fine=.0084 to=5
legacy_numeric lean-fast-gesture clip=gesture fat=0 muscles=1 to=3
printf '%s\n' "$FAILED" > "$OUT/$MODE/status.txt"
# Keep the positive/negative execution evidence and allow the independent
# legacy build and comparisons to complete even when an opt-in case failed.
exit 0
