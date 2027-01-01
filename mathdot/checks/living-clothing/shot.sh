#!/bin/bash
# shot.sh ENGINE [key=value...]   RES=1280x720 sets the size. The keys are listed in project/main.gd.
# FPS sets the frames in a second, LIMIT the seconds after which it is stopped. Extra project settings go into SET, for example SET=$'anti_aliasing/quality/msaa_3d=2'.
HERE="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$(realpath "$1")"; shift
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp "$HERE"/project/* "$P"/
[ -n "$SET" ] && echo "$SET" >> "$P"/project.godot
export XDG_DATA_HOME="$P" XDG_CONFIG_HOME="$P" XDG_CACHE_HOME="$P"
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json GALLIVM_PERF=no_aos_sampling
timeout "${LIMIT:-600}" xvfb-run -a -s "-screen 0 1920x1080x24" "$ENGINE" --path "$P" --rendering-driver vulkan --audio-driver Dummy --fixed-fps "${FPS:-60}" --resolution "${RES:-1280x720}" -- "$@" 2>&1 | grep -vE '^$|Godot Engine|Vulkan |Using Dev|XDG|TextServer' | head -${LINES_MAX:-20}
