#!/bin/bash
# gd.sh REAL(true|false) key=value...
P=$(mktemp -d); cp /tmp/w/g/* $P/; sed -i "s/real_size=.*/real_size=$1/" $P/project.godot; shift
export XDG_DATA_HOME=$P XDG_CONFIG_HOME=$P XDG_CACHE_HOME=$P VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json GALLIVM_PERF=no_aos_sampling
xvfb-run -a -s "-screen 0 1920x1080x24" ${BIN:-/home/user/mathdot/bin/godot.linuxbsd.editor.x86_64} --path $P --rendering-driver vulkan --audio-driver Dummy --resolution ${RES:-1920x1080} -s r.gd -- "$@" 2>&1 | grep -vE '^$|Godot Engine|Vulkan |Using Dev|XDG|TextServer' | head -${N:-14}; rm -rf $P
