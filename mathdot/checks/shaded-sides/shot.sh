#!/bin/bash
# shot.sh ENGINE SETTINGS(file or -) SOFTWARE_DRIVER_FIX(1/0) key=value...   e.g. RES=960x648 ./shot.sh ENGINE detail.cfg 1 mode=low out=new fb=1 ssao=0 ssil=0
E=$1; X=$2; G=$3; shift 3; P=$(mktemp -d); cp /tmp/w/project.godot.txt $P/project.godot; [ "$X" != - ] && cat $X >> $P/project.godot; cp /tmp/w/render.gd $P/
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json; [ $G = 1 ] && export GALLIVM_PERF=no_aos_sampling
xvfb-run -a -s "-screen 0 1920x1080x24" $E --path $P --rendering-driver vulkan --audio-driver Dummy --resolution ${RES:-480x324} -s render.gd -- "$@" 2>&1 | grep -v -E "^(Godot|Vulkan|WARNING: lavap|$)" | grep -v shader_cache | grep -E "ERROR|out|Error| 0 |Parse" | head -8; rm -rf $P
