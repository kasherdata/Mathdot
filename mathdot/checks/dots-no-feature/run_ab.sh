#!/usr/bin/env bash
set -euo pipefail
# A/B test driver for two actual linked native executables, never a stock/reference substitute.
if [ "$#" -ne 3 ]; then echo "usage: run_ab.sh ABS_BASE ABS_COMBINED ABS_OUT" >&2; exit 2; fi
BASE_ENGINE="$(realpath "$1")"
COMBINED_ENGINE="$(realpath "$2")"
OUT="$(realpath -m "$3")"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${RUNNER_TEMP:?RUNNER_TEMP must identify a writable runner directory}"
test -x "$BASE_ENGINE"; test -x "$COMBINED_ENGINE"
test ! -e "$OUT" || test -z "$(ls -A "$OUT")"
mkdir -p "$OUT/base" "$OUT/combined" "$OUT/pilot"
sha256sum "$BASE_ENGINE" "$COMBINED_ENGINE" > "$OUT/binary-sha256.txt"
"$BASE_ENGINE" --headless --version > "$OUT/base-version.txt"
"$COMBINED_ENGINE" --headless --version > "$OUT/combined-version.txt"
vulkaninfo --summary > "$OUT/vulkan-summary.txt" 2>&1
sha256sum "$HERE/project.godot" "$HERE/probe.gd" > "$OUT/fixture-sha256.txt"
function run_probe() {
  local label="$1" scene="$2" mode="$3" number="$4" frames="$5" prefix="$6"
  local engine="$BASE_ENGINE"; if [ "$label" = combined ]; then engine="$COMBINED_ENGINE"; fi
  local copy
  copy="$(mktemp -d "$RUNNER_TEMP/no-feature-XXXXXXXX")"
  cp "$HERE/project.godot" "$HERE/probe.gd" "$copy/"
  mkdir -p "$copy/data" "$copy/config" "$copy/cache" "$copy/runtime"
  chmod 700 "$copy/runtime"
  local name="$prefix/$scene-$mode-$number"
  if [ "$mode" = cpu ]; then
    env XDG_DATA_HOME="$copy/data" XDG_CONFIG_HOME="$copy/config" XDG_CACHE_HOME="$copy/cache" XDG_RUNTIME_DIR="$copy/runtime" \
      /usr/bin/time -f 'elapsed=%e user=%U system=%S rss_peak_kib=%M' -o "$name.time" \
      timeout 600 "$engine" --headless --max-fps 0 --fixed-fps 60 --path "$copy" --script res://probe.gd -- "$scene" cpu "$frames" > "$name.log" 2>&1
  else
    env XDG_DATA_HOME="$copy/data" XDG_CONFIG_HOME="$copy/config" XDG_CACHE_HOME="$copy/cache" XDG_RUNTIME_DIR="$copy/runtime" \
      xvfb-run -a -s '-screen 0 960x540x24' timeout 600 "$engine" --path "$copy" --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --disable-vsync --max-fps 0 --fixed-fps 60 --resolution 960x540 --script res://probe.gd -- "$scene" pixels "$name.png" > "$name.log" 2>&1
    # Report parser expects pix naming.
    mv "$name.log" "$prefix/$scene-pix-$number.log"
    mv "$name.png" "$prefix/$scene-pix-$number.png"
  fi
  # Delete only the exact temporary fixture created by mktemp.
  python3 - "$copy" "$RUNNER_TEMP" <<'PY'
import pathlib, shutil, sys
p=pathlib.Path(sys.argv[1]).resolve(); parent=pathlib.Path(sys.argv[2]).resolve()
assert p.parent==parent and p.name.startswith("no-feature-")
shutil.rmtree(p)
PY
}
# Pilots are excluded from final measurements; one common block size both scenes/engines.
mkdir -p "$OUT/pilot/base" "$OUT/pilot/combined"
for scene in empty simple; do
  for label in base combined; do
    run_probe "$label" "$scene" cpu 0 600 "$OUT/pilot/$label" 
  done
done
FRAMES="$(python3 - "$OUT/pilot" <<'PY'
import pathlib,json,sys
p=pathlib.Path(sys.argv[1]); times=[]
for L in ["base","combined"]:
 for s in ["empty","simple"]:
  text=(p/L/(s+"-cpu-0.log")).read_text()
  records=[json.loads(l[len("NO_FEATURE_CPU "):]) for l in text.splitlines() if l.startswith("NO_FEATURE_CPU ")]
  assert len(records)==1
  d=records[0]
  assert d["frames_per_block"]==600 and len(d["block_usec"])==5
  times.append(sum(d["block_usec"]))
print(6000 if min(times)<250000 else 600)
PY
)"
echo "$FRAMES" > "$OUT/frames_per_block.txt"
for scene in empty simple; do
  for number in 1 2 3 4 5 6; do
    if [ $((number%2)) -eq 1 ]; then order=(base combined); else order=(combined base); fi
    for label in "${order[@]}"; do run_probe "$label" "$scene" cpu "$number" "$FRAMES" "$OUT/$label"; done
  done
  for number in 1 2; do
    if [ "$number" -eq 1 ]; then order=(base combined); else order=(combined base); fi
    for label in "${order[@]}"; do run_probe "$label" "$scene" pixels "$number" "$FRAMES" "$OUT/$label"; done
  done
done
set +e
python3 "$HERE/compare.py" "$OUT" "$FRAMES" > "$OUT/report.json"
status=$?
set -e
if [ "$status" -eq 3 ]; then
  echo "::warning::No-feature equality/no-regression gate not proven. Evidence is complete; see report.json."
elif [ "$status" -ne 0 ]; then
  echo "Malformed or incomplete no-feature evidence" >&2
  exit "$status"
fi
python3 - "$OUT/report.json" <<'PY'
import json,sys
data=json.load(open(sys.argv[1]))
print("NO_FEATURE_MEASUREMENT_COMPLETE", "gate_pass",data["passed"])
for name,row in data["scenes"].items():
 print(name,"repeatable",row["repeatable_pixels"],"exact",row["exact_pixels"],"paired CPU",row["cpu"],"RSS differences KiB",row["rss_peak_differences_kib"],"static diff bytes",row["static_differences_bytes"])
PY
