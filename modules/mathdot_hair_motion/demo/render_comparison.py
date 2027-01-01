"""CPU pictures of exported actual Godot ribbon meshes; not native screenshots."""
import bpy, json, pathlib
from mathutils import Vector
base=pathlib.Path(__file__).resolve().parent/'visual_data'
frames=json.loads((base/'frames.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def coord(v): return (v[0],-v[2],v[1])
def mesh(row):
    vs=list(map(coord,row['verts']));ix=row['indices']
    faces=[(ix[i],ix[i+2],ix[i+1]) for i in range(0,len(ix),3)]
    m=bpy.data.meshes.new('Godot actual');m.from_pydata(vs,[],faces);m.update()
    o=bpy.data.objects.new('actual',m);bpy.context.collection.objects.link(o)
    mat=bpy.data.materials.new('author color');mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*row['color'],1)
    bs.inputs['Roughness'].default_value=.65
    m.materials.append(mat)
    if len(vs)>200:
        for p in m.polygons:p.use_smooth=True
    return o
scene=bpy.context.scene
bpy.ops.object.camera_add(location=coord([1.7,.45,2.45]));cam=bpy.context.object
cam.rotation_euler=(Vector(coord([0,-.16,0]))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=43;scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(1.6,-2.2,2.5));light=bpy.context.object;light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=180;light.data.size=2.0
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.19,.25,.35,1);bg.inputs[1].default_value=.6
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=24;scene.cycles.use_denoising=False
scene.render.resolution_x=480;scene.render.resolution_y=360;scene.render.resolution_percentage=100
for i,frame in enumerate(frames):
    body=[mesh(r) for r in frame['body']]
    for kind in ['static','animated']:
        cards=[mesh(r) for r in frame[kind]]
        scene.render.filepath=str(base/f'frame_{i}_{kind}.png')
        bpy.ops.render.render(write_still=True)
        for obj in cards:bpy.data.objects.remove(obj,do_unlink=True)
    for obj in body:bpy.data.objects.remove(obj,do_unlink=True)
