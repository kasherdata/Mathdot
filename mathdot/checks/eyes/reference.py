"""The same eyes from Blender's path tracer. Needs `pip install bpy numpy`.

python reference.py near|side|talk front|side|lamp out.png [look] [samples] [width height]
"""
import math, pathlib, sys
import bpy
from mathutils import Matrix, Vector

cam, light, out = sys.argv[1:4]
look, samples, width, height = (list(map(float, sys.argv[4:])) + [0, 1200, 450, 300][len(sys.argv) - 4:])[:4]
RADIUS, IRIS, DEPTH, BULGE, WATER = 0.012, 0.49, 0.08, 0.65, 1.336
EDGE = math.sqrt(1 - IRIS**2)
CENTER = EDGE - math.sqrt(BULGE**2 - IRIS**2)
CAMS = {"near": ((0.032, 0.0, 0.16), (0.032, 0, 0), 12.0), "side": ((0.032 - 0.11, 0.02, 0.115), (0.032, 0, 0.004), 12.0), "talk": ((0.1, 0.04, 0.8), (0, 0, 0), 12.0)}
SKY = (0.5, 0.53, 0.58)


def linear(v):
    return ((v + 0.055) / 1.055) ** 2.4


def turn(p):  # From y up to z up.
    return Vector((p[0], -p[2], p[1]))


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(samples)
scene.cycles.use_denoising = True
# Light through the lens has to stay sharp.
scene.cycles.blur_glossy = 0.0
scene.cycles.sample_clamp_indirect = 0.0
scene.cycles.max_bounces = scene.cycles.diffuse_bounces = scene.cycles.transmission_bounces = 12
scene.render.resolution_x, scene.render.resolution_y = int(width), int(height)


def material(name, color, rough, specular=0.5, scatter=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = specular
    if scatter:
        p.subsurface_method = "RANDOM_WALK"
        p.inputs["Subsurface Weight"].default_value = 1.0
        p.inputs["Subsurface Radius"].default_value = (1.0, 0.5, 0.3)
        p.inputs["Subsurface Scale"].default_value = scatter
    return m


def add(name, verts, faces, mats, which=None, smooth=True, at=(0, 0, 0), spin=0.0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([turn(v) for v in verts], [], faces)
    for m in mats:
        mesh.materials.append(m)
    if which:
        mesh.polygons.foreach_set("material_index", which)
    mesh.shade_smooth() if smooth else None
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    o.matrix_world = Matrix.Translation(turn(at)) @ Matrix.Rotation(math.radians(spin), 4, "Z")
    scene.collection.objects.link(o)
    return o


skin = material("skin", [linear(v) for v in (0.72, 0.52, 0.43)], 0.6)
# The white scatters light over a millimeter or less.
# Its color is made up for what gets lost inside, so that it looks as given with the light in front.
white = material("white", [linear(v) / w for v, w in zip((0.82, 0.78, 0.74), (0.80, 0.91, 0.92))], 0.05, 0.5, 0.001)
white.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = WATER

glass = bpy.data.materials.new("glass")
glass.use_nodes = True
tree = glass.node_tree
tree.nodes.clear()
g = tree.nodes.new("ShaderNodeBsdfGlass")
g.inputs["IOR"].default_value = WATER
g.inputs["Roughness"].default_value = 0.0025
tree.links.new(g.outputs[0], tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])

iris = bpy.data.materials.new("iris")
iris.use_nodes = True
tree = iris.node_tree
tree.nodes.clear()
picture = tree.nodes.new("ShaderNodeTexImage")
picture.image = bpy.data.images.load(str(pathlib.Path(__file__).resolve().parent / "project" / "iris.png"))
place = tree.nodes.new("ShaderNodeTexCoord")
map_node = tree.nodes.new("ShaderNodeMapping")
# Object space is z up here: x stays, -z of the picture is y.
s = 0.5 / (IRIS * RADIUS)
swap = tree.nodes.new("ShaderNodeSeparateXYZ")
join = tree.nodes.new("ShaderNodeCombineXYZ")
tree.links.new(place.outputs["Object"], swap.inputs[0])
for i, source in enumerate(("X", "Z")):
    a = tree.nodes.new("ShaderNodeMath")
    a.operation = "MULTIPLY_ADD"
    a.inputs[1].default_value = s
    a.inputs[2].default_value = 0.5
    tree.links.new(swap.outputs[source], a.inputs[0])
    tree.links.new(a.outputs[0], join.inputs[i])
tree.links.new(join.outputs[0], picture.inputs[0])
# The color is meant as seen through the cornea with the light in front. Light that leaves water spreads out: WATER squared.
front = 1 - (CENTER + BULGE - EDGE + DEPTH) * (WATER - 1) / (BULGE * WATER)
length = tree.nodes.new("ShaderNodeVectorMath")
length.operation = "LENGTH"
flat = tree.nodes.new("ShaderNodeCombineXYZ")
tree.links.new(swap.outputs["X"], flat.inputs[0])
tree.links.new(swap.outputs["Z"], flat.inputs[1])
tree.links.new(flat.outputs[0], length.inputs[0])
ramp = tree.nodes.new("ShaderNodeMapRange")
ramp.interpolation_type = "SMOOTHSTEP"
for name, v in (("From Min", 0.3233), ("From Max", 0.3633), ("To Min", 0.0), ("To Max", 1.0)):
    ramp.inputs[name].default_value = v * (IRIS * RADIUS if name.startswith("From") else 1)
tree.links.new(length.outputs["Value"], ramp.inputs["Value"])
rim = tree.nodes.new("ShaderNodeMapRange")
rim.interpolation_type = "SMOOTHSTEP"
for name, v in (("From Min", 0.76), ("From Max", 1.0), ("To Min", 1.0), ("To Max", 0.4)):
    rim.inputs[name].default_value = v * (IRIS * RADIUS if name.startswith("From") else 1)
tree.links.new(length.outputs["Value"], rim.inputs["Value"])
mul = tree.nodes.new("ShaderNodeMath")
mul.operation = "MULTIPLY"
tree.links.new(ramp.outputs[0], mul.inputs[0])
tree.links.new(rim.outputs[0], mul.inputs[1])
gain = tree.nodes.new("ShaderNodeVectorMath")
gain.operation = "SCALE"
tree.links.new(picture.outputs[0], gain.inputs[0])
tree.links.new(mul.outputs[0], gain.inputs["Scale"])
known = tree.nodes.new("ShaderNodeVectorMath")
known.operation = "SCALE"
known.inputs["Scale"].default_value = (front * WATER / 0.979) ** 2
tree.links.new(gain.outputs[0], known.inputs[0])
diffuse = tree.nodes.new("ShaderNodeBsdfDiffuse")
tree.links.new(known.outputs[0], diffuse.inputs[0])
tree.links.new(diffuse.outputs[0], tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
dark = material("dark", (0.01, 0.01, 0.01), 0.9, 0.0)


def eye(at):
    around, rows = 256, 200
    # Fine rings over the front, one of them exactly on the edge of the cornea.
    edge = math.asin(IRIS)
    angles = [edge * i / 100 for i in range(101)] + [edge + (math.pi - edge) * i / (rows - 100) for i in range(1, rows - 99)]
    verts, faces, which = [], [], []
    for a in angles:
        z = math.cos(a)
        far = CENTER * z + math.sqrt(BULGE**2 - CENTER**2 * (1 - z * z)) if a < edge else 1.0
        verts += [(math.sin(a) * math.cos(t) * far * RADIUS, math.sin(a) * math.sin(t) * far * RADIUS, z * far * RADIUS) for t in (i / around * math.tau for i in range(around))]
    for row in range(len(angles) - 1):
        for i in range(around):
            j = (i + 1) % around
            faces.append((row * around + i, (row + 1) * around + i, (row + 1) * around + j, row * around + j))
            which.append(0 if row < 100 else 1)
    # Two pieces, because the lens is glass and the white isn't.
    lens_faces = [f for f, w in zip(faces, which) if w == 0]
    ball_faces = [f for f, w in zip(faces, which) if w == 1]
    add("lens", verts, lens_faces, [glass], at=at, spin=look)
    z = (EDGE - DEPTH) * RADIUS
    # The white is solid, with a hollow for the iris.
    first = 100 * around
    cup = len(verts)
    verts += [(math.cos(i / around * math.tau) * IRIS * RADIUS * 1.003, math.sin(i / around * math.tau) * IRIS * RADIUS * 1.003, z * 0.995) for i in range(around)] + [(0.0, 0.0, z * 0.995)]
    ball_faces += [(first + (i + 1) % around, cup + (i + 1) % around, cup + i, first + i) for i in range(around)]
    ball_faces += [(cup + (i + 1) % around, cup + around, cup + i) for i in range(around)]
    add("ball", verts, ball_faces, [white], at=at, spin=look)
    # The iris, and behind it nothing but dark.
    n = 128
    disc = [(0.0, 0.0, z)] + [(math.cos(i / n * math.tau) * IRIS * RADIUS, math.sin(i / n * math.tau) * IRIS * RADIUS, z) for i in range(n)]
    add("iris", disc, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], [iris], smooth=False, at=at, spin=look)
    wall = disc[1:] + [(x, y, EDGE * RADIUS) for x, y, _ in disc[1:]]
    add("wall", wall, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], [dark], at=at, spin=look)


def lids(at):
    around, rows = 96, 14
    verts = []
    for row in range(rows + 1):
        for i in range(around + 1):
            a = i / around * math.tau
            x, y = math.cos(a) * 1.1, math.sin(a) * (0.52 if math.sin(a) > 0 else 0.42) * (1 - 0.25 * math.cos(a) ** 2)
            far = [1.0, 1.09, 1.12][row] if row < 3 else 1.105
            if row > 2:
                l = math.hypot(x, y)
                t = (row - 2) / (rows - 2)
                x, y = x + (x / l * 1.9 - x) * t, y + (y / l * 1.9 - y) * t
            elif row == 2:
                x, y = x * 1.06, y * 1.06
            l = math.hypot(x, y)
            verts.append(tuple(v * far * RADIUS for v in (x / l * math.sin(l), y / l * math.sin(l), math.cos(l))))
    faces = [(r * (around + 1) + i, r * (around + 1) + i + 1, (r + 1) * (around + 1) + i + 1, (r + 1) * (around + 1) + i) for r in range(rows) for i in range(around)]
    add("lids", verts, faces, [skin], at=at)


for x in (-0.032, 0.032):
    eye((x, 0, 0))
    lids((x, 0, 0))

where, target, fov = CAMS[cam]
data = bpy.data.cameras.new("camera")
data.sensor_fit = "VERTICAL"
data.angle_y = math.radians(fov)
data.clip_start = 0.01
camera = bpy.data.objects.new("camera", data)
camera.location = turn(where)
camera.rotation_euler = (turn(target) - turn(where)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(camera)
scene.camera = camera

if "lamp" in light:
    data = bpy.data.lights.new("lamp", "POINT")
    # Godot's lamp fades to nothing at its range; this one fades as in the real world, equal at the eyes.
    far = (Vector((0.12, 0.1, 0.12)) - Vector((0.032, 0, 0.012))).length
    data.energy = 0.03 * math.pi * 4 * math.pi * (1 - far**4) ** 2
    data.shadow_soft_size = 0.007
    lamp = bpy.data.objects.new("lamp", data)
    lamp.location = turn((0.12, 0.1, 0.12))
else:
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = 1.4 * math.pi
    data.angle = math.radians(6.0)
    lamp = bpy.data.objects.new("sun", data)
    yaw, pitch = (25, -25) if "front" in light else (68, -12)
    way = Matrix.Rotation(math.radians(yaw), 3, "Y") @ Matrix.Rotation(math.radians(pitch), 3, "X") @ Vector((0, 0, -1))
    lamp.rotation_euler = turn(way).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(lamp)
world = bpy.data.worlds.new("world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (*[linear(v) for v in SKY], 1)
if "nosky" in light:
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
if "nosun" in light:
    data.energy = 0.0
scene.world = world
scene.view_settings.view_transform = "Standard"
scene.render.filepath = str(pathlib.Path(out).resolve())
bpy.ops.render.render(write_still=True)
