#!/bin/bash
# shot.sh ENGINE SETTINGS CAMERA OUT.png [key=value...]
# SETTINGS is a name in settings/. RES=960x540 sets the size. Run ../look-test/setup.sh once before.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; LOOK="$HERE/../look-test"
ENGINE="$(realpath "$1")"; SET=$2; CAM=$3; OUT="$(realpath -m "$4")"; shift 4
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$LOOK"/project/world.gd "$HERE"/project/*.gd "$HERE"/project/*.tscn "$P"/
ln -s "$LOOK"/project/tex "$P"/
cat "$LOOK"/project/project.godot "$HERE"/settings/"$SET".cfg > "$P"/project.godot
[ -e /usr/share/vulkan/icd.d/lvp_icd.json ] && export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
xvfb-run -a -s "-screen 0 1920x1080x24" "$ENGINE" --path "$P" --rendering-driver vulkan --audio-driver Dummy --resolution "${RES:-640x360}" -- cam=$CAM out="$OUT" "$@" 2>&1 | grep -E 'ERROR|WARNING|error|ms per frame|   at:' | grep -v "ObjectDB\|resources still" || true
