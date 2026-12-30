"""The same picture from Blender's path tracer. Needs `pip install bpy numpy`.

python reference.py scene.glb face|talk|game side|back out.png [samples] [width height]
scene.glb comes from the project: -- export=scene.glb
"""
import math, sys
import bpy
from mathutils import Matrix, Vector

glb, cam, side, out = sys.argv[1:5]
samples, width, height = (list(map(int, sys.argv[5:])) + [64, 1280, 720][len(sys.argv) - 5:])[:3]
CAMS = {"face": ((0.16, 0.02, 0.62), (0.0, -0.01, 0.02), 25.0), "talk": ((0.7, 0.35, 2.2), (0.0, -0.08, 0.0), 25.0), "game": ((5.0, 9.0, 9.0), (0.0, -0.1, 0.0), 40.0)}
SKY = (0.25, 0.28, 0.33)


def linear(v):
    return ((v + 0.055) / 1.055) ** 2.4


def turn(p):  # From y up to z up.
    return Vector((p[0], -p[2], p[1]))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = scene.cycles.transmission_bounces = 12
scene.render.resolution_x, scene.render.resolution_y = width, height

for material in bpy.data.materials:
    if material.name.startswith("skin"):
        # Light travels this far in skin, in millimeters: Jensen and others, 2001.
        node = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        node.subsurface_method = "RANDOM_WALK"
        node.inputs["Subsurface Weight"].default_value = 1.0
        node.inputs["Subsurface Radius"].default_value = (3.67, 1.37, 0.68)
        node.inputs["Subsurface Scale"].default_value = 0.001

eye, target, fov = CAMS[cam]
data = bpy.data.cameras.new("camera")
data.sensor_fit = "VERTICAL"
data.angle_y = math.radians(fov)
data.clip_start = 0.05
camera = bpy.data.objects.new("camera", data)
camera.location = turn(eye)
camera.rotation_euler = (turn(target) - turn(eye)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(camera)
scene.camera = camera

# A white wall under a light of energy E has the brightness E in Godot, and E / pi here.
data = bpy.data.lights.new("sun", "SUN")
data.energy = 2.2 * math.pi
data.angle = math.radians(1.0)
sun = bpy.data.objects.new("sun", data)
yaw = 65 if side == "side" else 150
way = Matrix.Rotation(math.radians(yaw), 3, "Y") @ Matrix.Rotation(math.radians(-25), 3, "X") @ Vector((0, 0, -1))
sun.rotation_euler = turn(way).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)

world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
sky.inputs[0].default_value = [linear(v) for v in SKY] + [1.0]
sky.inputs[1].default_value = 1.0
scene.view_settings.view_transform = "Standard"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
