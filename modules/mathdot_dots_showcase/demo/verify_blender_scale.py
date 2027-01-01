import bpy
from mathutils import Vector
from pathlib import Path
root=Path(__file__).parent/'rocketbox_source'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(root/'Export/Female_Adult_15_facial.fbx'),use_image_search=False)
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE');mesh=next(o for o in bpy.data.objects if o.type=='MESH')
def state():
 bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();eo=mesh.evaluated_get(deps);m=eo.to_mesh();pts=[eo.matrix_world@v.co for v in m.vertices];eo.to_mesh_clear();bones=[arm.matrix_world@b.head_local for b in arm.data.bones];return pts,bones
print('ACTIONS',[(o.name,o.animation_data.action.name if o.animation_data and o.animation_data.action else None) for o in [arm,mesh]])
for o in [arm,mesh]:o.animation_data_clear()
before,b1=state();print('before',arm.scale[:],mesh.matrix_world, min(v.z for v in before),max(v.z for v in before))
bpy.ops.object.select_all(action='DESELECT');arm.select_set(True);bpy.context.view_layer.objects.active=arm;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.context.scene.frame_set(1)
after,b2=state();print('after',arm.scale[:],mesh.matrix_world, min(v.z for v in after),max(v.z for v in after))
print('ARM MATRIX',arm.matrix_world)
print('delta',max((a-b).length for a,b in zip(before,after)),max((a-b).length for a,b in zip(b1,b2)))
