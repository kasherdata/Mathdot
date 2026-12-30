#!/bin/bash
# Gets everything the pictures need into ./work: official Godot 4.8, the free models, and a Python with Blender's renderer.
set -e
cd "$(dirname "$0")"; mkdir -p work project/tex project/assets
COMMIT=main
BASE=https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/$COMMIT/Models
[ -d work/venv ] || python3 -m venv work/venv
work/venv/bin/pip -q install numpy pillow bpy scons zstandard
(cd project/.. && work/venv/bin/python maketex.py project/tex)
for m in FlightHelmet Lantern SheenChair ScatteringSkull GlamVelvetSofa DiffuseTransmissionPlant; do
	mkdir -p project/assets/$m
	curl -sfL "$BASE/$m/glTF/$m.gltf" -o project/assets/$m/$m.gltf
	python3 -I - "project/assets/$m/$m.gltf" <<'P' | while read -r f; do mkdir -p "project/assets/$m/$(dirname "$f")"; curl -sfL "$BASE/$m/glTF/$f" -o "project/assets/$m/$f"; done
import json, sys, urllib.parse
d = json.load(open(sys.argv[1]))
for x in d.get("buffers", []) + d.get("images", []):
    u = x.get("uri", "")
    if u and not u.startswith("data:") and ".." not in u and not u.startswith("/"):
        print(urllib.parse.unquote(u))
P
done
if [ ! -x work/godot-4.8 ]; then
	curl -sfL https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip -o work/g.zip
	unzip -oq work/g.zip -d work && mv work/Godot_v4.8-stable_linux.x86_64 work/godot-4.8 && rm work/g.zip
fi
echo ready
