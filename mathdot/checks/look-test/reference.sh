#!/bin/bash
# reference.sh CAMERA OUT.png [samples]: the same view from Blender's path tracer, shown with Godot's own tonemapping.
set -e
cd "$(dirname "$0")"; C=$1; OUT="$(realpath -m "$2")"; W=${RES:-640x360}; T="$(realpath work)"
[ -e work/scene.glb ] || ./shot.sh work/godot-4.8 plain hall plain 1 /dev/null export="$T/scene.glb"
work/venv/bin/python cyc.py work/scene.glb $C "$T/ref_$C.exr" ${3:-48} ${W%x*} ${W#*x} > /dev/null 2>&1
work/venv/bin/python -c "import numpy as np,sys; np.load(sys.argv[1]).astype('f4').tofile(sys.argv[2])" "$T/ref_$C.npy" "$T/ref_$C.raw"
./shot.sh work/godot-4.8 plain $C plain 1 "$OUT" raw="$T/ref_$C.raw"
