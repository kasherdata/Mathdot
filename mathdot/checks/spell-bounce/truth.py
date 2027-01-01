#!/usr/bin/env python3
"""The same hall from Blender's path tracer. truth.py OUT.npy CAMERA METERS WIDTH HEIGHT [samples] [bounces]
Needs `pip install bpy numpy`. Light leaves a tiny ball with the strength of Godot's lamp, surfaces are dull."""
import json
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

out, cam, meters, W, H = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
samples = int(sys.argv[6]) if len(sys.argv) > 6 else 256
bounces = int(sys.argv[7]) if len(sys.argv) > 7 else 24
here = os.path.dirname(os.path.abspath(__file__))
src = open(here + '/main.gd').read()
vec = lambda s: [float(x) for x in s.split(',')]
m = re.search(r'"%s": \[Vector3\((.*?)\), Vector3\((.*?)\), ([\d.]+)\]' % cam, src)
eye, target, fov = vec(m[1]), vec(m[2]), float(m[3])
start = Vector(vec(re.search(r'START := Vector3\((.*?)\)', src)[1]))
end = Vector(vec(re.search(r'END := Vector3\((.*?)\)', src)[1]))
place = start.lerp(end, min(1, meters / (end - start).length))
g2b = lambda v: Vector((v[0], -v[2], v[1]))

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
for b in json.load(open(here + '/boxes.json')):
    bpy.ops.mesh.primitive_cube_add(size=1, location=g2b(b['center']))
    o = bpy.context.object
    o.scale = (b['size'][0], b['size'][2], b['size'][1])
    o.rotation_euler = (0, 0, math.radians(b['turn']))
    mat = bpy.data.materials.new('m')
    mat.use_nodes = True
    n = mat.node_tree.nodes
    n.clear()
    d = n.new('ShaderNodeBsdfDiffuse')
    d.inputs[0].default_value = (*b['color'], 1)
    mat.node_tree.links.new(d.outputs[0], n.new('ShaderNodeOutputMaterial').inputs[0])
    o.data.materials.append(mat)
S.world = bpy.data.worlds.new('w')
S.world.color = (0, 0, 0)
L = bpy.data.lights.new('fire', 'POINT')
L.color = (1.0, .42, .12)
L.energy = float(os.environ.get('ENERGY', '4')) * 4 * math.pi ** 2  # A white wall at 1 m gets the brightness that Godot's energy gives.
L.shadow_soft_size = .01
lo = bpy.data.objects.new('fire', L)
lo.location = g2b(place)
S.collection.objects.link(lo)
c = bpy.data.cameras.new('c')
co = bpy.data.objects.new('c', c)
S.collection.objects.link(co)
c.sensor_fit = 'VERTICAL'
c.angle_y = math.radians(fov)
c.clip_start = .02
co.location = g2b(eye)
co.rotation_euler = (g2b(target) - g2b(eye)).to_track_quat('-Z', 'Y').to_euler()
S.camera = co
S.render.engine = 'CYCLES'
S.cycles.samples = samples
S.cycles.use_denoising = True
S.cycles.sample_clamp_indirect = 0
S.cycles.max_bounces = bounces
S.cycles.diffuse_bounces = bounces
S.cycles.caustics_reflective = False
S.render.resolution_x, S.render.resolution_y = W, H
S.render.image_settings.file_format = 'OPEN_EXR'
S.render.image_settings.color_depth = '32'
S.view_settings.view_transform = 'Raw'
S.render.filepath = out + '.exr'
bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(out + '.exr')
im.colorspace_settings.name = 'Non-Color'
a = np.array(im.pixels[:], 'f4').reshape(H, W, 4)[::-1, :, :3]
np.save(out, a)
os.remove(out + '.exr')
print('truth', out, a.mean())
