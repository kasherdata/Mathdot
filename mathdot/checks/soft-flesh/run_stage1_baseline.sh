#!/usr/bin/env bash
# Linked-engine baseline only. No new solver algorithm or graphical result asserted.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$(realpath "$1")"
OUT="$(realpath -m "$2")"
test -x "$ENGINE"
mkdir -p "$OUT" "$OUT/neutral" "$OUT/legacy"
export GALLIVM_PERF=no_aos_sampling LIBGL_ALWAYS_SOFTWARE=1
export XDG_RUNTIME_DIR="${RUNNER_TEMP:?}/soft-body-runtime"
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
export XDG_DATA_HOME="$RUNNER_TEMP/soft-body-data"
export XDG_CONFIG_HOME="$RUNNER_TEMP/soft-body-config"
export XDG_CACHE_HOME="$RUNNER_TEMP/soft-body-cache"
mkdir -p "$XDG_DATA_HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
PROJECT="$ROOT/project"
M="$PROJECT/soft_body_stage1_metrics.py"
FAILED=0
function record_failure() { echo "$1" >> "$OUT/failed-cases.txt"; FAILED=1; }

function run_case() {
    local name="$1" scenario="$2" pads="$3" radius="$4" weight="$5" fps="$6" fine="$7" plate="$8" steps="$9" fat="${10}" film="${11}" diagnostic="${12}"
    local d="$OUT/neutral/$name"; mkdir -p "$d"
    local a=()
    if [ "$diagnostic" = yes ]; then a+=(diagnostics="$d/snapshot.json"); fi
    if ! xvfb-run -a -s '-screen 0 960x540x24' timeout 600 "$ENGINE" --path "$PROJECT" --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --fixed-fps "$fps" --resolution 960x540 res://soft_body_stage1_native.tscn -- \
        scenario="$scenario" pads="$pads" radius="$radius" weight="$weight" fps="$fps" cell=.0252 fine="$fine" plate_thickness="$plate" steps="$steps" body_fat="$fat" out="$d" film_every="$film" "${a[@]}" > "$d/native.log" 2>&1; then
        record_failure "$name native"; return
    fi
    if ! grep -q "SOFT_BODY_STAGE1_RUN .* failures=0" "$d/native.log" || grep -q "SCRIPT ERROR" "$d/native.log"; then record_failure "$name native log"; return; fi
    if ! python "$M" "$d" > "$d/metrics.log" 2>&1; then record_failure "$name metrics"; else
        if ! python "$M" "$d" --lag 2 > "$d/metrics-lag2.log" 2>&1; then record_failure "$name lag sensitivity"; fi
    fi
    if [ "$diagnostic" = yes ]; then
        if ! python "$ROOT/diagnostics/analyze_snapshot.py" "$d/snapshot.json" > "$d/force-report.json" 2> "$d/force-report.err"; then record_failure "$name force analysis"; fi
        if [ -f "$d/snapshot.json" ]; then gzip -1 "$d/snapshot.json"; fi
    fi
    if [ "$film" -gt 0 ]; then
        if ffmpeg -v error -framerate "$((fps/film))" -pattern_type glob -i "$d/film/*.jpg" -c:v libx264 -pix_fmt yuv420p -movflags +faststart -an "$d/motion.mp4"; then
            :
        else record_failure "$name motion encoding"; fi
    fi
    if [ -f "$d/moves.f32" ]; then sha256sum "$d/moves.f32" > "$d/moves.sha256"; gzip -1 "$d/moves.f32"; fi
}

function legacy() {
    local name="$1"; shift
    local d="$OUT/legacy/$name"; mkdir -p "$d"
    if ! xvfb-run -a -s '-screen 0 960x540x24' timeout 600 "$ENGINE" --path "$PROJECT" --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --fixed-fps 60 --resolution 960x540 -- show=soft soft=1 moves="$d/legacy.mv" "$@" > "$d/native.log" 2>&1; then record_failure "legacy-$name native"; return; fi
    if grep -q "SCRIPT ERROR" "$d/native.log"; then record_failure "legacy-$name script"; return; fi
    if ! python "$ROOT/legacy_moves.py" "$d/legacy.mv" "$d/metrics.json" --min-frames 60 > "$d/metrics.log" 2>&1; then record_failure "legacy-$name readback"; return; fi
    # Exact input/rest/frame digests and numerical summaries are retained, not a duplicate of the large raw dressed-fixture data.
    rm "$d/legacy.mv"
}

# Fixed 2-pad 65mm weak case: all six original and four added motion/pressure cases plus teleport.
run_case standing standing 2 .065 weak 60 0 .30 1 .5 4 yes
if grep -q 'SOFT_BODY_STAGE1_RUN .* failures=0' "$OUT/neutral/standing/native.log"; then
for scenario in lean75 inverted front_press side_press sudden_stop backward_tilt facing_down release cylinders teleport; do
    diagnostic=no
    case "$scenario" in standing|lean75|inverted) diagnostic=yes;; esac
    run_case "$scenario" "$scenario" 2 .065 weak 60 0 .30 1 .5 4 "$diagnostic"
done
# A priori isolated step/cage/hold sensitivity; no changes to simulation factors yet.
for step in 2 4 8; do run_case "lean75-steps$step" lean75 2 .065 weak 60 0 .30 "$step" .5 0 yes; done
run_case lean75-strong lean75 2 .065 strong 60 0 .30 1 .5 0 yes
run_case inverted-strong inverted 2 .065 strong 60 0 .30 1 .5 0 yes
run_case lean75-single lean75 1 .065 weak 60 0 .30 1 .5 0 yes
run_case facing-down-large facing_down 2 .10 weak 60 0 .30 1 1.0 4 yes
run_case side-press-thin side_press 2 .065 weak 60 0 .02 1 .5 0 no
run_case front-press-thin front_press 2 .065 weak 60 0 .02 1 .5 0 no
run_case front-press-fine front_press 2 .065 weak 60 .0084 .30 1 .5 0 no
run_case side-press-fine side_press 2 .065 weak 60 .0084 .30 1 .5 0 no
for rate in 20 30 120; do run_case "stop-${rate}fps" sudden_stop 2 .065 weak "$rate" 0 .30 1 .5 0 no; done
else
  record_failure "standing native preflight failed; independent legacy checks only, remaining neutral scenarios not repeated"
fi
# Existing repository's clothed test fixture, numbers only; no new character assets or pictures.
legacy stomp clip=stomp to=3
legacy shake clip=shake to=3
legacy squeezed-forearm clip=press fine=.0084 to=3
legacy ball figure=ball fine=.0084 to=5
legacy lean-fast-gesture clip=gesture fat=0 muscles=1 to=3
if [ "$FAILED" -ne 0 ]; then echo "Baseline evidence incomplete: see failed-cases.txt"; exit 3; fi
echo "SOFT_BODY_STAGE1_BASELINE_RUNS_COMPLETE (not a repair/reference gate)"
