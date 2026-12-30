#!/bin/bash
# shot.sh ENGINE OUT.png key=value...   (the keys are explained at the top of project/main.gd)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; ENGINE="$(realpath "$1")"; OUT="$(realpath -m "$2")"; shift 2
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$HERE"/project/* "$P"/
[ -e /usr/share/vulkan/icd.d/lvp_icd.json ] && export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
export GALLIVM_PERF=no_aos_sampling # Without it the software driver makes bounced light too dark.
xvfb-run -a -s "-screen 0 1920x1080x24" "$ENGINE" --path "$P" --rendering-driver "${DRIVER:-vulkan}" --audio-driver Dummy --resolution "${RES:-1280x720}" --fixed-fps 30 -- out="$OUT" "$@" 2>&1 | grep -E 'ERROR|Parse Error|SWITCH|LEVELS' | grep -v 'shader cache dir\|X11\|xkb' | sort | uniq -c || true
