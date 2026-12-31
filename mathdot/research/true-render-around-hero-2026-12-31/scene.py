import bpy,sys,math,json,os
from mathutils import Vector,Matrix
M='/tmp/w/m/'
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(f,scale=1,loc=(0,0,0),rot=0,frame=None,action=None,height=None,tint=None):
    old=set(bpy.data.objects); olda=set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=M+f)
    new=[o for o in bpy.data.objects if o not in old]
    acts=[a for a in bpy.data.actions if a not in olda]
    for o in new:
        if o.type=='ARMATURE' and action:
            a=[a for a in acts if action.lower() in a.name.lower()] or acts
            print('actions',[x.name for x in acts]); 
            if a:
                o.animation_data_create(); 
                for t in o.animation_data.nla_tracks: t.mute=True
                o.animation_data.action=a[0]
                if getattr(a[0],'slots',None): o.animation_data.action_slot=a[0].slots[0]
    if frame is not None: bpy.context.scene.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    out=[]
    for o in new:
        if o.type=='MESH' and not o.name.startswith('Icosphere'):
            e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg)
            n=bpy.data.objects.new(f.split('.')[0]+'_'+o.name,me); n.matrix_world=e.matrix_world.copy(); out.append(n)
    for o in new: bpy.data.objects.remove(o,do_unlink=True)
    for n in out: bpy.context.scene.collection.objects.link(n)
    bpy.context.view_layer.update()
    if f.startswith('sponza'): T=Matrix.Scale(scale,4)
    else:
        P=[n.matrix_world@v.co for n in out for v in n.data.vertices]
        lo=Vector([min(p[i] for p in P) for i in range(3)]);hi=Vector([max(p[i] for p in P) for i in range(3)])
        s=scale if height is None else height/(hi.z-lo.z)
        c=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
        T=Matrix.Translation(loc)@Matrix.Rotation(math.radians(rot),4,'Z')@Matrix.Scale(s,4)@Matrix.Translation(-c)
    for n in out: n.matrix_world=T@n.matrix_world
    return out
def bake(objs):
    for o in objs:
        me=o.data; me.transform(o.matrix_world); o.matrix_world=Matrix()
        if o.matrix_world.is_negative: me.flip_normals()
SC=1.7
def build():
    reset(); s=bpy.context.scene
    allo=imp('sponza/Sponza.gltf',SC)
    import bmesh
    for o in allo:
        bake([o]); bm=bmesh.new(); bm.from_mesh(o.data)
        ma=[m.name for m in o.data.materials]
        bad=[f for f in bm.faces if ma[f.material_index]=='Material_13' or (ma[f.material_index] in('Material_14','Material_15','Material_16')) or max(v.co.z for v in f.verts)>3.6*SC or min(v.co.z for v in f.verts)<-.5*SC]
        bmesh.ops.delete(bm,geom=bad,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.transform(Matrix.Translation((0,-.3*SC,0)))
    hero=imp('Soldier.glb',loc=(0,.5,0),rot=HR,height=1.8,frame=8,action='walk')
    en=imp('Michelle.glb',loc=(1.6,-.3,0),rot=-120,height=1.72,frame=30,action='samba')
    en2=imp('Xbot.glb',loc=(-2.0,1.5,0),rot=60,height=1.8,frame=10,action='run')
    pr=imp('Lantern.glb',loc=(1.2,2.6,0),rot=200,height=2.3)
    pr+=imp('Lantern.glb',loc=(-3.2,-2.5,0),rot=20,height=2.3)
    pr+=imp('Corset.glb',loc=(2.9,1.5,0),rot=30,height=1.1)
    pr+=imp('BoomBox.glb',loc=(-.9,-1.2,0),rot=30,height=.35)
    pr+=imp('BarramundiFish.glb',loc=(-.4,-1.45,0),rot=80,height=.25)
    bake(allo+hero+en+en2+pr)
    # double sided off mismatch: make all double sided
    for m in bpy.data.materials: m.use_backface_culling=False
    return allo,hero
HR=35
if __name__=='__main__':
    build(); bpy.ops.wm.save_as_mainfile(filepath='/tmp/w/scene.blend')
    bpy.ops.export_scene.gltf(filepath='/tmp/w/scene.glb',export_format='GLB',export_tangents=True,export_yup=True,export_animations=False)
    print('tris',sum(len(p.vertices)-2 for o in bpy.data.objects for p in o.data.polygons), len(bpy.data.objects))
