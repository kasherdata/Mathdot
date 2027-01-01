#!/bin/bash
# shot.sh ENGINE OUT_FOLDER key=value...   RES=480x270 sets the size. SET="name=value;..." adds project settings under [rendering].
HERE="$(cd "$(dirname "$0")" && pwd)"; E="$(realpath "$1")"; O="$(realpath -m "$2")"; shift 2
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$HERE"/main.gd "$HERE"/boxes.json "$P"/; { cat "$HERE"/project.godot; echo "${SET:-}" | tr ';' '\n'; } > "$P"/project.godot
if [ -e /usr/share/vulkan/icd.d/lvp_icd.json ]; then export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json GALLIVM_PERF=no_aos_sampling; fi
xvfb-run -a -s "-screen 0 1920x1080x24" "$E" --path "$P" --rendering-driver vulkan --audio-driver Dummy --fixed-fps 60 --resolution "${RES:-480x270}" $DBG -s main.gd -- out="$O" "$@" 2>&1 | grep -E 'ERROR|Error|at:|done|MD' | grep -v 'XKB\|cursor' | head -${LINES_MAX:-12}
