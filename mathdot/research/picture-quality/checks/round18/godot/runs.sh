export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
timeout 110 xvfb-run -a $1 --path /tmp/m18/g --rendering-driver vulkan --audio-driver Dummy --script sh.gd -- "${@:2}" 2>&1 | grep -E "ERROR|at:" | head -4
