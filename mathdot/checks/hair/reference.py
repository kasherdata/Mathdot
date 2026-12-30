"""The same picture with a real strand for each strand on the cards, from
Blender's path tracer. Needs `pip install bpy numpy`.

python reference.py strands.bin near|talk|game front|side|back black|brown|blond out.png [samples] [width height]
strands.bin comes from the project: -- export=folder
"""
import math, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

source, cam, side, tone, out = sys.argv[1:6]
samples, width, height = (list(map(int, sys.argv[6:])) + [64, 1280, 720][len(sys.argv) - 6:])[:3]
CAMS = {"near": ((0.35, 0.12, 0.62), (0.0, -0.03, 0.0), 26.0), "talk": ((1.2, 0.5, 2.1), (0.0, -0.05, 0.0), 26.0), "game": ((7.2, 9.9, 7.2), (0.0, 0.0, 0.0), 40.0)}
COLORS = {"black": (0.13, 0.10, 0.09), "brown": (0.42, 0.25, 0.15), "blond": (0.80, 0.62, 0.38)}
LIGHTS = {"front": (-35, 15), "side": (-30, 95), "back": (-25, -155), "none": (0, 0)}
SKY = (0.42, 0.45, 0.5)
THICK = 0.00022


def linear(v):
    return ((v + 0.055) / 1.055) ** 2.4


def turn(p):  # From y up to z up.
    return Vector((p[0], -p[2], p[1]))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = scene.cycles.glossy_bounces = scene.cycles.transmission_bounces = 24
scene.render.resolution_x, scene.render.resolution_y = width, height
scene.cycles_curves.shape = "THICK"

count, points = np.fromfile(source, np.uint32, 2)
p = np.fromfile(source, np.float32, offset=8).reshape(-1, 3)
p = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)
curves = bpy.data.hair_curves.new("hair")
curves.add_curves([int(points)] * int(count))
curves.position_data.foreach_set("vector", p.ravel())
t = np.tile(np.linspace(0, 1, points), count)
s = np.clip((t - 0.7) / 0.3, 0, 1)
curves.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", (THICK * 0.5 * (1 - 0.6 * s * s * (3 - 2 * s))).astype(np.float32))
hair = bpy.data.materials.new("hair")
hair.use_nodes = True
nodes = hair.node_tree.nodes
nodes.clear()
bsdf = nodes.new("ShaderNodeBsdfHairPrincipled")
bsdf.model = "CHIANG"
bsdf.parametrization = "COLOR"
bsdf.inputs["Color"].default_value = [linear(v) for v in COLORS[tone]] + [1.0]
bsdf.inputs["Roughness"].default_value = 0.3
bsdf.inputs["Radial Roughness"].default_value = 0.3
bsdf.inputs["Random Roughness"].default_value = 0.0
bsdf.inputs["Coat"].default_value = 0.0
hair.node_tree.links.new(bsdf.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
curves.materials.append(hair)
scene.collection.objects.link(bpy.data.objects.new("hair", curves))

bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1.0)
head = bpy.context.object
head.scale = (0.078, 0.095, 0.105)
bpy.ops.object.shade_smooth()
skin = bpy.data.materials.new("skin")
skin.use_nodes = True
node = next(n for n in skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
node.inputs["Base Color"].default_value = [linear(v) for v in (0.62, 0.43, 0.34)] + [1.0]
node.inputs["Roughness"].default_value = 0.6
head.data.materials.append(skin)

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

data = bpy.data.lights.new("sun", "SUN")
data.energy = 2.5 * math.pi if side != "none" else 0.0
data.angle = math.radians(1.0)
sun = bpy.data.objects.new("sun", data)
pitch, yaw = LIGHTS[side]
way = Matrix.Rotation(math.radians(yaw), 3, "Y") @ Matrix.Rotation(math.radians(pitch), 3, "X") @ Vector((0, 0, -1))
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
