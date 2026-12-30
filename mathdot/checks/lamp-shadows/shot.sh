#!/bin/bash
# shot.sh ENGINE MODE OUT.png [key=value...]   MODE: none, maps or new. RES=1280x720 sets the size.
# Extra project settings go into SET, for example SET=$'mathdot/lamp_shadows/rays_per_pixel=1'.
HERE="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$(realpath "$1")"; MODE=$2; OUT="$(realpath -m "$3")"; shift 3
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$HERE"/project/* "$P"/
[ "$MODE" = new ] && echo "mathdot/lamp_shadows/enabled=true" >> "$P"/project.godot
[ -n "$SET" ] && echo "$SET" >> "$P"/project.godot
export XDG_DATA_HOME="$P" XDG_CONFIG_HOME="$P" XDG_CACHE_HOME="$P"
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json GALLIVM_PERF=no_aos_sampling
xvfb-run -a -s "-screen 0 1920x1080x24" "$ENGINE" --path "$P" --rendering-driver vulkan --audio-driver Dummy --resolution "${RES:-1280x720}" -- mode=$MODE out="$OUT" "$@" 2>&1 | grep -vE '^$|Godot Engine|Vulkan |Using Dev|XDG|TextServer' | head -${LINES_MAX:-20}
