#!/bin/bash
# shot.sh ENGINE OUTFOLDER key=value...   draws one row; WORK is a folder for the project copy.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; ENGINE="$(realpath "$1")"; OUT="$2"; shift 2
mkdir -p "$OUT"; OUT="$(realpath "$OUT")"
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$HERE"/project/* "$P"/; cp "$HERE"/../hair/project/main.gd "$P"/hair.gd
[ -n "$SETTINGS" ] && printf '%b' "$SETTINGS" >> "$P"/project.godot
CACHE="${CACHE:-/tmp/clean-edges-cache}"; mkdir -p "$CACHE"
if [ -e /usr/share/vulkan/icd.d/lvp_icd.json ]; then export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json GALLIVM_PERF=no_aos_sampling; fi
xvfb-run -a -s "-screen 0 640x360x24" "$ENGINE" --fixed-fps 60 --path "$P" --rendering-driver vulkan --audio-driver Dummy -- cache="$CACHE" out="$OUT" "$@" > "$OUT/log.txt" 2>&1 || true
grep -E 'SCRIPT ERROR|Parse Error|SHADER ERROR|ERROR:|ms per frame' "$OUT/log.txt" | sort | uniq -c | head -8 || true
