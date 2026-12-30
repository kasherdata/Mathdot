#!/bin/bash
# reference.sh CAMERA OUT.png [samples]: the same view from Blender's path tracer, shown with Godot's own tonemapping.
set -e
cd "$(dirname "$0")"; C=$1; OUT="$(realpath -m "$2")"; W=${RES:-640x360}; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
G=../look-test/work/godot-4.8
./shot.sh $G godot $C /dev/null export="$T/s.glb" info="$T/i.json"
../look-test/work/venv/bin/python cyc.py "$T/s.glb" "$T/i.json" $C "$T/r.raw" ${3:-64} ${W%x*} ${W#*x} > /dev/null 2>&1
./shot.sh $G godot $C "$OUT" raw="$T/r.raw"
