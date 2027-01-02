#!/usr/bin/env bash
# Hosted-only stage, called after existing linked native still baseline/repair
# acceptance. D=already pinned/materialized licensed harbor; S=module demo path.
# Run locally only if the parent explicitly approves a native cloud runner.
set -euo pipefail
: "${DOTS_ENGINE:?}" "${HARBOR_DEMO:?}" "${RUNNER_TEMP:?}" "${GITHUB_SHA:?}"
D="$HARBOR_DEMO"
S=modules/mathdot_spells/demo
R="$PWD/artifacts/spell-motion"
mkdir -p "$R"
cp "$S/harbor_baseline/"{spell_harbor_motion.gd,spell_harbor_motion.tscn} "$D/"
OLD=b43d188b46bd3d0208a157bc6b157ddd45067c35
# Fixed prior old adapter fetched by still baseline; verify exact source.
git show "$OLD:$S/spell_fx.gd" > "$RUNNER_TEMP/spell-old-adapter.gd"
test "$(git hash-object "$RUNNER_TEMP/spell-old-adapter.gd")" = 2cfc38646fac3ebde079dfb8b11ac358c9fe3fb7
sha256sum -c artifacts/engine-binary.sha256
export XDG_RUNTIME_DIR="$RUNNER_TEMP/dots-spell-xdg"
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
icd=''
for f in /usr/share/vulkan/icd.d/lvp_icd.x86_64.json /usr/share/vulkan/icd.d/lvp_icd.json; do
  if [ -r "$f" ]; then icd="$f"; break; fi
done
test -n "$icd"
cmp "$icd" artifacts/software-icd.json
export VK_DRIVER_FILES="$icd" VK_ICD_FILENAMES="$icd" LIBGL_ALWAYS_SOFTWARE=1
unset VK_ADD_DRIVER_FILES
kinds=(arcane_orb_fire_slot ice_bloom holy_light shockwave)
if [[ -n "${DOTS_MOTION_KIND:-}" ]]; then
  case "$DOTS_MOTION_KIND" in
    arcane_orb_fire_slot|ice_bloom|holy_light|shockwave) kinds=("$DOTS_MOTION_KIND");;
    *) echo "invalid DOTS_MOTION_KIND" >&2; exit 2;;
  esac
fi
lights=(night)
case "${DOTS_MOTION_LIGHT:-night}" in
  night) ;;
  low_sun) lights=(low_sun);;
  all) lights=(low_sun night);;
  *) echo "invalid DOTS_MOTION_LIGHT" >&2; exit 2;;
esac
pair_index=0
for kind in "${kinds[@]}"; do
  for view in gameplay14m close3p2m; do
    for light in "${lights[@]}"; do
      tag="$kind-$view-$light"
      pair_started=$SECONDS
      pair="$(mktemp -d "$RUNNER_TEMP/spell-motion-pair.XXXXXX")"
      for mode in original polish; do
        if [[ "$mode" == original ]]; then
          cp "$RUNNER_TEMP/spell-old-adapter.gd" "$D/spell_baseline/spell_fx.gd"
        else
          cp "$S/"{spell_fx.gd,spell_authored_four.gd,spell_soft_sprite.gdshader,spell_ice_facets.gdshader} "$D/spell_baseline/"
        fi
        export DOTS_ARTIFACT_DIR="$pair/$mode"
        xvfb-run -a -s "-screen 0 960x540x24 -nolisten tcp" timeout 900 "$DOTS_ENGINE" --path "$D" res://spell_harbor_motion.tscn --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --resolution 960x540 -- --spell-motion "$mode" "$kind" "$view" "$light" 2>&1 | tee "$R/$tag-$mode.log"
        grep -F "SPELL_MOTION_NATIVE variant=$mode spell=$kind view=$view light=$light frames=91 failures=0" "$R/$tag-$mode.log"
        ! grep -Eq 'SCRIPT ERROR|^ERROR:' "$R/$tag-$mode.log"
      done
      python "$S/harbor_baseline/audit_motion_pair.py" "$pair/original" "$pair/polish" --engine-sha "$GITHUB_SHA" --output "$R/$tag"
      # Delete only temporary raw frame files after both hashes and the encoded
      # frame count are checked; all source timestamps/hashes and selected raw
      # PNGs are retained in bounded artifact directories.
      rm -rf -- "$pair"
      pair_seconds=$((SECONDS-pair_started))
      printf '%s %s seconds (software hosted wall time, not FPS)\n' "$tag" "$pair_seconds" | tee -a "$R/pair-wall-time.log"
      pair_index=$((pair_index+1))
      if [[ "$pair_index" -eq 1 && "$pair_seconds" -gt 1000 ]]; then
        echo "First pair exceeded 1000s budget: retained actual first pair, remaining motion not accepted." >&2
        exit 3
      fi
    done
  done
done
expected=$((2*${#lights[@]}*${#kinds[@]}))
test "$(find "$R" -name original_left_polish_right.mp4 | wc -l)" -eq "$expected"
test "$(find "$R" -name motion-pair-audit.json | wc -l)" -eq "$expected"
