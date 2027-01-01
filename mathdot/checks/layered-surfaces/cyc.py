# The same scene from Blender's path tracer (Cycles), with real layers: shells of water and varnish that bend the light,
# and a cloud of dust around the ball. Needs the Python package bpy.
# python cyc.py OUT.png [samples] [WIDTHxHEIGHT] [camera]
import math, os, sys
import bpy, numpy as np
from mathutils import Vector
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, "project", "tex")
out = os.path.abspath(sys.argv[1]); spp = int(sys.argv[2]) if len(sys.argv) > 2 else 512
W, H = (int(v) for v in (sys.argv[3] if len(sys.argv) > 3 else "960x430").split("x")); cam = sys.argv[4] if len(sys.argv) > 4 else "all"
BALLS = ["water", "varnish", "dust", "leaf", "gilded"]
g2b = lambda p: Vector((p[0], -p[2], p[1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = spp; cy.use_adaptive_sampling = False
cy.max_bounces = 24; cy.diffuse_bounces = 8; cy.glossy_bounces = 12; cy.transmission_bounces = 20; cy.volume_bounces = 16; cy.transparent_max_bounces = 16
cy.caustics_reflective = cy.caustics_refractive = True; cy.blur_glossy = 0.0; cy.sample_clamp_direct = 0; cy.sample_clamp_indirect = 0
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"

class Mat:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.t.nodes.clear(); self.o = self.n("OutputMaterial")
    def n(self, kind, **values):
        node = self.t.nodes.new("ShaderNode" + kind)
        for k, v in values.items():
            k = k.replace("_", " ")
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, node.inputs[k])
            else: node.inputs[k].default_value = v
        return node
    def image(self, name, color=False):
        i = self.n("TexImage"); i.image = bpy.data.images.load(os.path.join(TEX, name + ".png"), check_existing=True); i.image.colorspace_settings.name = "sRGB" if color else "Non-Color"; return i.outputs[0]
    def surface(self, s): self.t.links.new(s, self.o.inputs["Surface"])
    def volume(self, s): self.t.links.new(s, self.o.inputs["Volume"])
    def mix(self, f, a, b):
        x = self.t.nodes.new("ShaderNodeMixShader")
        if isinstance(f, bpy.types.NodeSocket): self.t.links.new(f, x.inputs[0])
        else: x.inputs[0].default_value = f
        self.t.links.new(a, x.inputs[1]); self.t.links.new(b, x.inputs[2]); return x.outputs[0]

rgba = lambda c: (*c, 1.0)
def base(name, color, normal, rough, ior):
    m = Mat(name); kw = {}
    if normal:
        kw["Normal"] = m.n("NormalMap", Color=m.image(normal)).outputs[0]
    c = m.image(color, True) if isinstance(color, str) else rgba(color)
    return m, m.n("BsdfPrincipled", Base_Color=c, Roughness=rough, IOR=ior, **kw).outputs[0]
def shell(name, ior, rough, clear, thick):
    m = Mat(name); m.surface(m.n("BsdfGlass", Color=(1, 1, 1, 1), IOR=ior, Roughness=rough).outputs[0])
    lose = -np.log(np.array(clear)) / thick
    if lose.max() > 0: m.volume(m.n("VolumeAbsorption", Color=rgba(1 - lose / lose.max()), Density=lose.max()).outputs[0])
    return m
GOLD = tuple(((v + .055) / 1.055) ** 2.4 for v in (1.0, 0.9, 0.62))
def leaf(m, under, rough=0.3, color=GOLD):
    return m.mix(m.image("leaf"), under, m.n("BsdfPrincipled", Base_Color=rgba(color), Roughness=rough, Metallic=1.0).outputs[0])

def grid(name, size, at, upright, m, uv):
    w, h = size[0] / 2, size[1] / 2
    v = [(-w, 0, h), (w, 0, h), (w, 0, -h), (-w, 0, -h)] if not upright else [(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata([g2b(Vector(p) + Vector(at)) for p in v], [], [(0, 1, 2, 3)]); l = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): l.data[i].uv = (c[0] * uv[0], c[1] * uv[1])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m.m); return o
def ball(name, r, at, m, uv):
    # Godot's own SphereMesh, with its texture coordinates.
    S, R = 192, 96; v, f, t = [], [], []
    for j in range(R + 1):
        for i in range(S + 1):
            a, b = i / S, j / R; w = math.sin(math.pi * b); v.append(g2b(Vector((math.sin(a * math.tau) * w, math.cos(math.pi * b), math.cos(a * math.tau) * w)) * r + Vector(at))); t.append((a * uv[0], (1 - b) * uv[1]))
    for j in range(R):
        for i in range(S): k = j * (S + 1) + i; f.append((k, k + S + 1, k + S + 2, k + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); l = me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth = True
        for c in p.loop_indices: l.data[c].uv = t[me.loops[c].vertex_index]
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m.m); return o

# Ground with puddles. What lies under water reflects less: its index counts against that of the water.
m, _ = base("ground", "cobble_color", "cobble_normal", 0.75, 1.5)
wet = m.image("puddle"); p = next(n for n in m.t.nodes if n.type == "BSDF_PRINCIPLED")
r = m.t.nodes.new("ShaderNodeMapRange"); m.t.links.new(wet, r.inputs[0]); r.inputs[3].default_value = 1.5; r.inputs[4].default_value = 1.5 / 1.333; m.t.links.new(r.outputs[0], p.inputs["IOR"]); m.surface(p.outputs[0])
grid("ground", (12, 8), (0, 0, 0), False, m, (6, 4))
m = Mat("puddles"); m.surface(m.mix(m.image("puddle"), m.n("BsdfTransparent").outputs[0], m.n("BsdfGlass", Color=(1, 1, 1, 1), IOR=1.333, Roughness=0.03 ** 1).outputs[0]))
grid("puddles", (12, 8), (0, .004, 0), False, m, (6, 4))
m, s = base("wall", (.5, .3, .2), None, .9, 1.5); m.surface(s); grid("wall", (12, 4), (0, 2, -2.4), True, m, (1, 1))

D = np.array((0.6, 0.52, 0.4)); b = 1.139 + 1.17 * D; grain = 1 - ((b - np.sqrt(b * b - .556 * (1 - D))) / .278) ** 2 # From a pile's color to a grain's.
for i, what in enumerate(BALLS):
    at = ((i - 2) * 1.35, .55, -.7); uv = (2, 1); R = .55
    if what == "water":
        m, s = base(what, "stone_color", "stone_normal", .7, 1.5 / 1.333); m.surface(s); ball("film", R + .003, at, shell("film1", 1.333, .03, (1, 1, 1), .003), uv)
    elif what == "varnish":
        m, s = base(what, "wood_color", "wood_normal", .5, 1.0001); m.surface(s); ball("film", R + .003, at, shell("film2", 1.5, .1, (.9, .7, .42), .003), uv)
    elif what == "dust":
        m, s = base(what, (.04, .06, .14), None, .12, 1.5); m.surface(s)
        c = Mat("cloud"); a = c.t.nodes.new("ShaderNodeAddShader"); thick = .006; d = .25 / thick
        c.t.links.new(c.n("VolumeScatter", Color=rgba(grain), Density=d).outputs[0], a.inputs[0]); c.t.links.new(c.n("VolumeAbsorption", Color=rgba(grain), Density=d).outputs[0], a.inputs[1]); c.volume(a.outputs[0])
        ball("cloud", R + thick, at, c, uv)
    elif what == "leaf":
        m, s = base(what, (.33, .07, .04), None, .8, 1.5); m.surface(leaf(m, s))
    else:
        m, s = base(what, (.33, .07, .04), None, .8, 1.0001)
        k2 = 4 * np.array(GOLD) / (1 - np.minimum(GOLD, .98)); g = (.25 + k2) / (6.25 + k2) # Gold in varnish.
        m.surface(leaf(m, s, .3, tuple(g))); ball("film", R + .003, at, shell("film3", 1.5, .05, (.97, .85, .6), .003), uv)
    ball(what, R, at, m, uv)

# Sky and sun in one picture. Godot's sun of energy E gives a white wall the brightness E.
h, w = 1024, 2048; y = np.sin(((np.arange(h) + .5) / h - .5) * np.pi); x = ((np.arange(w) + .5) / w - .5) * 2 * np.pi
sky = np.where((y > 0)[:, None], np.array([.62, .72, .9]) + (np.array([.16, .3, .68]) - [.62, .72, .9]) * np.sqrt(np.clip(y, 0, 1))[:, None], [.24, .2, .16])
px = np.ones((h, w, 4), "f4"); px[..., :3] = sky[:, None, :]
ax, ay = math.radians(-42), math.radians(-38); s = Vector((math.sin(ay) * math.cos(ax), -math.sin(ax), math.cos(ay) * math.cos(ax))) # To the sun, in Godot's axes.
s = g2b(s); rad = math.radians(3.0); cy_ = np.cos(np.arcsin(y))
# Blender's sky pictures: the middle looks along +X... direction = (cos(u) cos(v), ...), see below.
dirs = np.stack([cy_[:, None] * np.cos(x)[None], cy_[:, None] * -np.sin(x)[None] * -1, np.repeat(y[:, None], w, 1)], -1); dirs[..., 1] *= -1
inside = dirs @ np.array(s) > math.cos(rad); weight = np.cos(np.arcsin(y))[:, None] * (np.pi / h) * (2 * np.pi / w)
solid = (inside * weight).sum(); lamp = sys.argv[5] if len(sys.argv) > 5 else "sun" # Or "area": a panel at night.
if lamp == "area":
    px[..., :3] *= .03
    q = bpy.data.lights.new("panel", "AREA"); q.shape = "SQUARE"; q.size = 1.6; q.energy = float(os.environ.get("POWER", 100)); j = bpy.data.objects.new("panel", q); j.location = g2b((-1.5, 2.6, 2.0)); j.rotation_euler = (g2b((0, .4, -.7)) - j.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(j)
else: px[..., :3] += inside[..., None] * (1.6 * np.pi / solid) * np.array([1, .86, .68])
im = bpy.data.images.new("sky", w, h, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(px.ravel()); im.update()
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); en = nt.nodes.new("ShaderNodeTexEnvironment"); en.image = im; nt.links.new(en.outputs[0], bg.inputs[0]); wd.cycles.sample_map_resolution = 2048

eye, to = (0, 1.75, 5.2), (0, .42, -.7)
if cam in BALLS: x = (BALLS.index(cam) - 2) * 1.35; eye, to = (x, 1.1, 2.0), (x, .5, -.7)
elif cam == "floor": eye, to = (.4, .8, 3.2), (.2, 0, .2)
c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); sc.camera = o; e, t = g2b(eye), g2b(to)
o.location = e; o.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); c.sensor_fit = "VERTICAL"; c.angle_y = math.radians(36)
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.filepath = out + ".exr"
bpy.ops.render.render(write_still=True)
r = bpy.data.images.load(out + ".exr"); a = np.empty(W * H * 4, "f4"); r.pixels.foreach_get(a); a = np.clip(a.reshape(H, W, 4)[::-1, :, :3], 0, 1)
Image.fromarray((np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, 1) ** (1 / 2.4) - .055) * 255 + .5).astype("uint8")).save(out); os.remove(out + ".exr")
