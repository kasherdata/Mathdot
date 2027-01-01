# Exports a Blender file as one .glb, without opening Blender's window:
#   blender -b crate.blend --python-exit-code 1 --python export_glb.py -- <drop folder>/crate.glb
import os
import sys

import bpy

target = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
if not target.lower().endswith(".glb"):
    raise SystemExit("The target must end in .glb")
half = target[:-4] + ".part.glb"
# The part file keeps an asset tool from picking up a half-written model.
bpy.ops.export_scene.gltf(filepath=half, export_format="GLB", export_apply=True, export_yup=True)
os.replace(half, target)
print("Exported", target)
