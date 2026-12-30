#!/bin/bash
# shot.sh ENGINE OUT.png [key=value...]   For example: shot.sh ../../../bin/godot out.png cam=vista sky=atmo sun=8
# RES=640x360 sets the size, HAZE=false leaves the scene shader as Godot has it.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$(realpath "$1")"; OUT="$(realpath -m "$2")"; shift 2
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$HERE"/project/* "$P"/
echo "mathdot/atmosphere/haze_and_cloud_shadows=${HAZE:-true}" >> "$P"/project.godot
[ -e /usr/share/vulkan/icd.d/lvp_icd.json ] && export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
xvfb-run -a -s "-screen 0 1920x1080x24" "$ENGINE" --path "$P" --rendering-driver vulkan --audio-driver Dummy --resolution "${RES:-640x360}" -- out="$OUT" "$@" 2>&1 | grep -v -E '^$|^Godot Engine|^Vulkan |^Xlib|^OpenGL' || true
