"""CPU visualization of actual Godot exported decorative terrain meshes."""
import json,pathlib,bpy
from mathutils import Vector
p=pathlib.Path(__file__).resolve().parent/'visual_data'
modes=json.loads((p/'modes.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def convert(p):return (p[0],-p[2],p[1])
def mesh(row, name, smooth):
    vs=list(map(convert,row['verts']));ix=row['indices'];faces=[(ix[i],ix[i+2],ix[i+1]) for i in range(0,len(ix),3)]
    m=bpy.data.meshes.new(name);m.from_pydata(vs,[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    colors=m.color_attributes.new(name='GroundColor',type='FLOAT_COLOR',domain='POINT')
    for i,c in enumerate(row['colors']): colors.data[i].color=(*c,1)
    mat=bpy.data.materials.new(name);mat.use_nodes=True;n=mat.node_tree.nodes;links=mat.node_tree.links
    bs=n.get('Principled BSDF');bs.inputs['Roughness'].default_value=.93
    attr=n.new('ShaderNodeVertexColor');attr.layer_name='GroundColor';links.new(attr.outputs['Color'],bs.inputs['Base Color'])
    m.materials.append(mat)
    if smooth:
        for poly in m.polygons:poly.use_smooth=True
    return o
def look(o,aim):o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene
bpy.ops.object.camera_add(location=convert([7,9,10]));cam=bpy.context.object;cam.data.lens=34;look(cam,convert([-1.5,.9,0]));scene.camera=cam
bpy.ops.object.light_add(type='SUN',location=(2,-5,3));sun=bpy.context.object;sun.data.energy=2.2;sun.data.angle=.065;sun.data.color=(1,.86,.65);look(sun,(0,0,0))
scene.world.use_nodes=True;bg=scene.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.27,.36,.52,1);bg.inputs[1].default_value=.45
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=28;scene.cycles.use_denoising=False;scene.render.resolution_x=640;scene.render.resolution_y=440;scene.render.resolution_percentage=100
for i,mode in enumerate(modes):
    objs=[mesh(mode['terrain'],'actual heightfield',True),mesh(mode['stones'],'actual authored stones',False)]
    cam.location=convert([7,9,10]);look(cam,convert([-1.5,.9,0]));cam.data.lens=34
    scene.render.filepath=str(p/f'wide_{i}.png');bpy.ops.render.render(write_still=True)
    if i:
        cam.location=convert([0.3,3.5,6.4]);look(cam,convert([-2.4,1.4,0]));cam.data.lens=34
        scene.render.filepath=str(p/f'close_{i}.png');bpy.ops.render.render(write_still=True)
    for o in objs:bpy.data.objects.remove(o,do_unlink=True)
