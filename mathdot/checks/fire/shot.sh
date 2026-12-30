#!/bin/bash
# ./shot.sh ENGINE SIZE -- arguments of main.gd. Works without a graphics card.
engine=$1; size=$2; shift 3
# Mesa's software driver rounds filtered textures without this.
export GALLIVM_PERF=no_aos_sampling
xvfb-run -a "$engine" --path "$(dirname "$0")" --rendering-driver vulkan --audio-driver Dummy --resolution "$size" --fixed-fps 60 -- "$@" 2>&1 | grep -vE '^$|Godot Engine|Vulkan 1|ALSA|XDG|dbus'
