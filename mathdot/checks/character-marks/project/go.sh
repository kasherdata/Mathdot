#!/bin/bash
# go.sh key=value...
export GALLIVM_PERF=no_aos_sampling VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
timeout ${T:-110} xvfb-run -a -s "-screen 0 1920x1080x24" ${G:-/home/user/mathdot/bin/godot.linuxbsd.editor.x86_64} --path ${P:-/tmp/rc} --rendering-driver vulkan --audio-driver Dummy --fixed-fps 30 --resolution ${RES:-900x900} -s real.gd -- "$@" 2>&1 | grep -vE '^$|Loaded resource as image|load_from_file|backtrace|^ +\[[0-9]\]|Mathdot v|Vulkan |Bip01' | grep -vE "leak|PagedAlloc|cleanup|at: ~|still in use|clear \(" | grep -v "^ *[0-9]* |" | head -${N:-12}
