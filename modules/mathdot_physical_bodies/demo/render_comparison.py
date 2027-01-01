"""CPU visualization of actual exported stock Godot toy physics shapes."""
import bpy,json,pathlib
from mathutils import Vector
p=pathlib.Path(__file__).resolve().parent/'visual_data'
data=json.loads((p/'frames.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def coord(x):return (x[0],-x[2],x[1])
def mesh(row):
    xyz=list(map(coord,row['verts']));ix=row['indices'];faces=[(ix[i],ix[i+2],ix[i+1]) for i in range(0,len(ix),3)]
    m=bpy.data.meshes.new('native debug shape');m.from_pydata(xyz,[],faces);m.update()
    o=bpy.data.objects.new('native body',m);bpy.context.collection.objects.link(o)
    mat=bpy.data.materials.new('original toy');mat.use_nodes=True;bs=mat.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(*row['color'],1);bs.inputs['Roughness'].default_value=.72;m.materials.append(mat)
    if len(xyz)>100:
        for f in m.polygons:f.use_smooth=True
    return o
def look(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
stage=[mesh(r) for r in data['stage']]
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=28;cam.location=coord([6,12,14]);look(cam,coord([0,.7,-1.2]))
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.render.resolution_x=960;scene.render.resolution_y=420;scene.render.resolution_percentage=100
bpy.ops.object.light_add(type='SUN',location=(3,-5,7));sun=bpy.context.object;look(sun,(0,0,0));sun.data.energy=2.2;sun.data.angle=.05
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.22,.28,.39,1);bg.inputs[1].default_value=.45
for i,frame in enumerate(data['frames']):
    bodies=[mesh(r) for r in frame['shapes']]
    cam.data.ortho_scale=28;cam.location=coord([6,12,14]);look(cam,coord([0,.7,-1.2]))
    scene.render.filepath=str(p/f'wide_{i}.png');bpy.ops.render.render(write_still=True)
    if i in [1,3]:
        cam.data.ortho_scale=6;cam.location=coord([3,4,6]);look(cam,coord([0,1.1,-2.05]))
        scene.render.resolution_x=640;scene.render.resolution_y=400
        scene.render.filepath=str(p/f'close_{i}.png');bpy.ops.render.render(write_still=True)
        scene.render.resolution_x=960;scene.render.resolution_y=420
    for body in bodies:bpy.data.objects.remove(body,do_unlink=True)
