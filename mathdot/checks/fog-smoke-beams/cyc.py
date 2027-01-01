"""The same room path traced with Blender's Cycles (pip install bpy).
python cyc.py OUT.png [air=fog+gas] [cam=eye] [gas=a.bin] [gain=2.8] [spp=256] [res=960x540] [spell=1]
gas= is what main.gd wrote. gain= makes smoke brighter: MathdotFire3D adds light that has bounced in the smoke."""
import json, math, os, struct, sys
import numpy as np
import bpy
from mathutils import Vector
sys.path.append(os.path.join(os.path.dirname(bpy.__file__), f"../../../python/lib/python{sys.version_info[0]}.{sys.version_info[1]}/site-packages"))
import openvdb
here = os.path.dirname(os.path.abspath(__file__))
a = dict(x.split("=", 1) for x in sys.argv[2:])
room = json.load(open(here + "/project/room.json"))
air = a.get("air", "fog").split("+")
g = lambda x, y, z: Vector((x, -z, y))  # Godot's axes to Blender's
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = int(a.get("spp", 256)); s.cycles.use_denoising = True
s.cycles.max_bounces = 0 if a.get("bounce", "0") == "0" else 8
s.cycles.volume_bounces = int(a.get("bounce", "0")); s.cycles.diffuse_bounces = 0
s.cycles.transparent_max_bounces = 32
w, h = map(int, a.get("res", "960x540").split("x"))
s.render.resolution_x, s.render.resolution_y = w, h
s.view_settings.view_transform = a.get("view", "AgX") if "linear" not in a else "Standard"
s.view_settings.exposure = math.log2(float(a.get("exposure", 1)))
world = bpy.data.worlds.new("w"); s.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[1].default_value = 0

def link(o):
    s.collection.objects.link(o); return o

def cube(name, at, size, mat, turn=0.0):
    me = bpy.data.meshes.new(name); x, y, z = size[0] / 2, size[2] / 2, size[1] / 2
    v = [(i * x, j * y, k * z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); o.location = g(*at); o.rotation_euler.z = turn
    return o

for i, b in enumerate(room["boxes"]):
    if b[1] > 4 and a.get("cam") == "above": continue  # the ceiling
    m = bpy.data.materials.new(f"m{i}"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    d = t.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*b[6:9], 1)
    o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(d.outputs[0], o.inputs[0])
    cube(f"b{i}", b[:3], b[3:6], m, b[9])

def volume_material(density, color, grid=None):
    m = bpy.data.materials.new("air"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    v = t.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = (*color, 1)
    v.inputs["Density"].default_value = density; v.inputs["Density Attribute"].default_value = grid or ""
    o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(v.outputs[0], o.inputs["Volume"])
    return m

def grid_volume(data, at, size, density, color, name):
    """data[x, y, z] in Godot's axes, 0 or more, in a box whose lowest corner is at."""
    flat = np.ascontiguousarray(np.flip(np.transpose(data, (0, 2, 1)), 1)).astype(np.float32)
    grid = openvdb.FloatGrid(); grid.copyFromArray(flat); grid.name = "density"; grid.gridClass = openvdb.GridClass.FOG_VOLUME
    step = [size[0] / data.shape[0], size[2] / data.shape[2], size[1] / data.shape[1]]
    grid.transform = openvdb.createLinearTransform([[step[0], 0, 0, 0], [0, step[1], 0, 0], [0, 0, step[2], 0],
        [at[0] + step[0] / 2, -(at[2] + size[2]) + step[1] / 2, at[1] + step[2] / 2, 1]])
    path = f"/tmp/{name}-{os.getpid()}.vdb"; openvdb.write(path, grids=[grid])
    v = bpy.data.volumes.new(name); v.filepath = path; v.materials.append(volume_material(density, color, "density"))
    link(bpy.data.objects.new(name, v))

if "fog" in air:
    high = 16 if a.get("cam") == "above" else 4
    cube("fog", (0.25, high / 2, 0) if high == 4 else (0, 8, 0), (8.5, 4, 13.9) if high == 4 else (40, 16, 40), volume_material(room["fog_density"], (1, 1, 1)))
if "gas" in air:
    raw = open(a["gas"], "rb").read(); nx, ny, nz, form = struct.unpack("<4i", raw[:16])
    kind = np.float16 if len(raw) - 16 == nx * ny * nz * 8 else np.float32
    smoke = np.frombuffer(raw[16:], kind).reshape(nz, ny, nx, 4)[..., 1].transpose(2, 1, 0).astype(np.float32)
    size = room["gas"]["box_size"]; at = room["gas_at"]
    u = [(np.arange(n) + .5) / n for n in (nx, ny, nz)]
    f = lambda d: np.clip(d / .12, 0, 1) ** 2 * (3 - 2 * np.clip(d / .12, 0, 1))
    rim = np.minimum(np.minimum(np.minimum(u[0], 1 - u[0])[:, None, None], np.minimum(u[2], 1 - u[2])[None, None, :]), (1 - u[1])[None, :, None])
    smoke = smoke * f(rim)
    grid_volume(smoke, (at[0] - size[0] / 2, at[1], at[2] - size[2] / 2), size, 1.0, room["gas"]["smoke_color"], "gas")
    print("smoke", smoke.shape, smoke.max(), smoke.mean())
if "cloud" in air:
    for i, c in enumerate(room["clouds"]):
        n = 48; q = (np.arange(n) + .5) / n * 2 - 1
        r = np.sqrt(q[:, None, None] ** 2 + q[None, :, None] ** 2 + q[None, None, :] ** 2)
        # FogMaterial's ellipsoid: soft over the outer part that edge_fade names.
        d = np.clip((1 - r) / .1, 0, 1) * (r < 1)
        grid_volume(d, [c[k] - c[3 + k] / 2 for k in range(3)], c[3:6], c[6], (.9, .9, .9), f"cloud{i}")

def lamp(at, color, energy, reach):
    l = bpy.data.lights.new("lamp", "POINT"); l.energy = energy * math.pi * 4 * math.pi; l.color = color; l.shadow_soft_size = .01
    # Godot's lamps end at their range: (1 - (d / range)^4)^2
    l.use_nodes = True; t = l.node_tree; e = next(n for n in t.nodes if n.type == "EMISSION")
    p = t.nodes.new("ShaderNodeLightPath"); d = t.nodes.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = reach
    f4 = t.nodes.new("ShaderNodeMath"); f4.operation = "POWER"; f4.inputs[1].default_value = 4
    one = t.nodes.new("ShaderNodeMath"); one.operation = "SUBTRACT"; one.inputs[0].default_value = 1; one.use_clamp = True
    two = t.nodes.new("ShaderNodeMath"); two.operation = "POWER"; two.inputs[1].default_value = 2
    t.links.new(p.outputs["Ray Length"], d.inputs[0]); t.links.new(d.outputs[0], f4.inputs[0]); t.links.new(f4.outputs[0], one.inputs[1])
    t.links.new(one.outputs[0], two.inputs[0]); t.links.new(two.outputs[0], e.inputs["Strength"])
    o = link(bpy.data.objects.new("lamp", l)); o.location = g(*at)

l = room["lamp"]; gain = float(a.get("gain", 1))
if "spell" in a:
    lamp((-.35, 1.55, -1.6), (.45 ** 2.2, .7 ** 2.2, 1), float(a.get("energy", 6)) * gain, 9)
else:
    lamp(l[:3], l[3:6], l[6] * gain, l[7])
c = room["cameras"][a.get("cam", "eye")]
cam = bpy.data.cameras.new("c"); cam.sensor_fit = "VERTICAL"; cam.angle = math.radians(c[6]); o = link(bpy.data.objects.new("c", cam)); s.camera = o
o.location = g(*c[:3]); o.rotation_euler = (g(*c[3:6]) - g(*c[:3])).to_track_quat("-Z", "Y").to_euler()
s.render.filepath = os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)
