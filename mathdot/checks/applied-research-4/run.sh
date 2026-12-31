#!/bin/sh
# All checks of the fourth batch:  sh run.sh path/to/engine [vulkan|d3d12]     needs numpy, scipy and pillow
# Only the times of the trees:     sh run.sh path/to/engine d3d12 time
set -e
E=$1; D=${2:-vulkan}; cd "$(dirname "$0")"; mkdir -p out; touch out/.gdignore
if [ "$3" = time ]; then
	for i in 1 2 3; do for m in rest shader; do echo "mode $m"; "$E" --path . --audio-driver Dummy --rendering-driver $D -- case=forest mode=$m time=1000 | grep gpu_ms; done; done
	exit
fi
"$E" --headless --path . -s res://cutouts.gd; python3 measure.py
python3 tree_reference.py "$E"
show() { "$E" --path . --audio-driver Dummy --rendering-driver $D $3 -- case=$1 mode=$2 out=res://out/$1_$2.png; }
for m in shader cpu rest; do show tree $m; done
for m in plain godot mathdot; do show far $m; done
show far true "--resolution 7680x4320"
python3 pictures.py
