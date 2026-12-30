"""The same picture from Blender's path tracer. Needs `pip install bpy numpy`.

python reference.py scene.glb light.png game|near back|front out.png [samples] [width height]
scene.glb and light.png come from the project: -- export=scene.glb light=light.png
"""
import math, sys
import bpy
from mathutils import Matrix, Vector

glb, light, cam, side, out = sys.argv[1:6]
samples, width, height = (list(map(int, sys.argv[6:])) + [64, 1280, 720][len(sys.argv) - 6:])[:3]
CAMS = {"game": ((7.2, 11.5, 7.2), (0.0, 1.6, 0.0), 40.0), "near": ((4.4, 3.2, 4.4), (1.6, 0.6, 1.6), 45.0)}
SKY = (0.62, 0.72, 0.88)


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
    if not material.name.startswith("plant"):
        continue
    # What the material reflects stays; the light picture goes through to the other side.
    tree = material.node_tree
    surface = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"]
    old = surface.links[0].from_socket
    picture = tree.nodes.new("ShaderNodeTexImage")
    picture.image = bpy.data.images.load(light)
    through = tree.nodes.new("ShaderNodeBsdfTranslucent")
    both = tree.nodes.new("ShaderNodeAddShader")
    tree.links.new(picture.outputs[0], through.inputs[0])
    tree.links.new(old, both.inputs[0])
    tree.links.new(through.outputs[0], both.inputs[1])
    tree.links.new(both.outputs[0], surface)

eye, target, fov = CAMS[cam]
data = bpy.data.cameras.new("camera")
data.sensor_fit = "VERTICAL"
data.angle_y = math.radians(fov)
camera = bpy.data.objects.new("camera", data)
camera.location = turn(eye)
camera.rotation_euler = (turn(target) - turn(eye)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(camera)
scene.camera = camera

# A white wall under a light of energy E has the brightness E in Godot, and E / pi here.
data = bpy.data.lights.new("sun", "SUN")
data.energy = 3.0 * math.pi
data.angle = math.radians(1.0)
data.color = [linear(v) for v in (1.0, 0.94, 0.84)]
sun = bpy.data.objects.new("sun", data)
yaw = -148 if side == "back" else 20
way = Matrix.Rotation(math.radians(yaw), 3, "Y") @ Matrix.Rotation(math.radians(-42), 3, "X") @ Vector((0, 0, -1))
sun.rotation_euler = turn(way).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)

world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
sky.inputs[0].default_value = [linear(v) for v in SKY] + [1.0]
sky.inputs[1].default_value = 0.55
scene.view_settings.view_transform = "Standard"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
