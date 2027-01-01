#!/bin/bash
# shot.sh ENGINE OUT.png [key=value...]   RES=960x430 sets the size, project/main.gd lists the keys.
# Extra project settings go into SET, with ; between them. Works without a graphics card.
HERE="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$(realpath "$1")"; OUT="$(realpath -m "$2")"; shift 2
P="$(mktemp -d)"; trap 'rm -rf "$P"' EXIT
cp -r "$HERE"/project/* "$P"/
[ -n "$SET" ] && tr ";" "\n" <<< "$SET" >> "$P"/project.godot
export XDG_DATA_HOME="$P" XDG_CONFIG_HOME="$P" GALLIVM_PERF=no_aos_sampling
xvfb-run -a -s "-screen 0 1920x1080x24" timeout ${LIMIT:-150} "$ENGINE" --path "$P" --rendering-driver vulkan --audio-driver Dummy --fixed-fps 60 --resolution "${RES:-960x430}" $EXTRA -- out="$OUT" "$@" 2>&1 | grep -vE '^$|Godot Engine|Mathdot v|Vulkan |Using Dev|XDG|TextServer|dbus|ALSA' | head -${LINES_MAX:-20}
