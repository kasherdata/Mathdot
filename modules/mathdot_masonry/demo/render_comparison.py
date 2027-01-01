"""CPU Cycles comparison of the exact Godot-generated geometry, not a Godot screenshot.
Run after Godot --headless -- --export using blender -b -t 4 -P render_comparison.py.
"""
import bpy, json, math, pathlib
from mathutils import Vector
base=pathlib.Path(__file__).resolve().parent/'visual_data'
rows=json.loads((base/'mesh.json').read_text())
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def coord(p):
    return (p[0],-p[2],p[1])
for row in rows:
    v=[coord(p) for p in row['vertices']]
    inds=row['indices']
    # Godot front faces clockwise; Blender CCW.
    faces=[(inds[i],inds[i+2],inds[i+1]) for i in range(0,len(inds),3)]
    mesh=bpy.data.meshes.new(row['name']); mesh.from_pydata(v,[],faces); mesh.update()
    obj=bpy.data.objects.new(row['name'],mesh); bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new()
    for loop in mesh.loops:
        u,w=row['uv'][loop.vertex_index]; uv.data[loop.index].uv=(u,1-w)
    mat=bpy.data.materials.new(row['name']); mat.use_nodes=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links
    bs=nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value=.9
    image=nodes.new('ShaderNodeTexImage'); image.image=bpy.data.images.load(str(base/row['albedo']))
    links.new(image.outputs['Color'],bs.inputs['Base Color'])
    if row['normal']:
        image=nodes.new('ShaderNodeTexImage'); image.image=bpy.data.images.load(str(base/row['normal']))
        image.image.colorspace_settings.name='Non-Color'
        norm=nodes.new('ShaderNodeNormalMap')
        # V reflected for Godot -> Blender texture convention. Decode chart y in Blender's -V.
        sep=nodes.new('ShaderNodeSeparateColor'); combine=nodes.new('ShaderNodeCombineColor')
        invert=nodes.new('ShaderNodeMath'); invert.operation='SUBTRACT'; invert.inputs[0].default_value=1.0
        links.new(image.outputs['Color'],sep.inputs[0]); links.new(sep.outputs[0],combine.inputs[0]); links.new(sep.outputs[1],invert.inputs[1]); links.new(invert.outputs[0],combine.inputs[1]); links.new(sep.outputs[2],combine.inputs[2]); links.new(combine.outputs[0],norm.inputs['Color']); links.new(norm.outputs['Normal'],bs.inputs['Normal'])
    mesh.materials.append(mat)
    obj['kind']=row['kind']
def look(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene
bpy.ops.object.camera_add(location=coord([5.7,7.5,9.7])); cam=bpy.context.object; look(cam,coord([0,1,-1.5])); cam.data.lens=33; scene.camera=cam
scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=32; scene.cycles.use_denoising=False
scene.render.resolution_x=640; scene.render.resolution_y=360; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bpy.ops.object.light_add(type='SUN',location=(4,-6,2.62)); sun=bpy.context.object; look(sun,(0,0,0)); sun.data.energy=3; sun.data.color=(1,.78,.55); sun.data.angle=.04
lamps=[]
for x in [-2.5,2.5]:
    bpy.ops.object.light_add(type='POINT',location=coord([x,2.2,-3.8])); l=bpy.context.object; l.data.energy=380; l.data.color=(1,.49,.18); l.data.shadow_soft_size=.12; lamps.append(l)
for night in [False,True]:
    sun.hide_render=night
    for lamp in lamps: lamp.hide_render=not night
    bg.inputs[0].default_value=(.22,.29,.45,1); bg.inputs[1].default_value=.13 if night else .45
    for scale, suffix in ([(1.0,'')] if night else [(1.0,''),(.46,'_close'),(2.55,'_far')]):
        aim=Vector(coord([0,1,-1.5]))
        cam.location=aim+(Vector(coord([5.7,7.5,9.7]))-aim)*scale
        look(cam,aim)
        for kind in ['flat','high']:
            for obj in bpy.data.objects:
                if 'kind' in obj: obj.hide_render=obj['kind'] not in ['base',kind]
            scene.render.filepath=str(base/('night' if night else 'day'))+suffix+'_'+kind+'.png'
            bpy.ops.render.render(write_still=True)
