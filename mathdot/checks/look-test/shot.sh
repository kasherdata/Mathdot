#!/bin/bash
# shot.sh ENGINE SETTINGS CAMERA PRESET FRAMES OUT.png [key=value...]
# SETTINGS is a name in settings/, for example plain, best or mathdot. RES=640x360 sets the size.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$(realpath "$1")"; SET=$2; CAM=$3; PRESET=$4; FRAMES=$5; OUT="$(realpath -m "$6")"; shift 6
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$HERE"/project/*.gd "$HERE"/project/*.tscn "$P"/
ln -s "$HERE"/project/tex "$HERE"/project/assets "$P"/
cat "$HERE"/project/project.godot "$HERE"/settings/"$SET".cfg > "$P"/project.godot
# Mesa's software driver needs two workarounds, or SDFGI looks worse here than on a graphics card. See README.md.
if [ -e /usr/share/vulkan/icd.d/lvp_icd.json ]; then
	export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json GALLIVM_PERF=no_aos_sampling
	set -- occ=0 "$@"
fi
xvfb-run -a -s "-screen 0 1920x1080x24" "$ENGINE" --path "$P" --rendering-driver vulkan --audio-driver Dummy --resolution "${RES:-640x360}" -- cam=$CAM preset=$PRESET frames=$FRAMES out="$OUT" "$@" 2>&1 | grep -E 'SCRIPT ERROR|Parse Error|ms per frame' || true
