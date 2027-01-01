import bpy,sys,math,json,numpy as np
from mathutils import Vector
a=json.loads(sys.argv[1]) # mode cam spp res out border bounces
bpy.ops.wm.open_mainfile(filepath='/tmp/w/'+a.get('blend','scene')+'.blend'); s=bpy.context.scene
P=json.load(open('/tmp/w/params.json')); L=P[a['mode']]
s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=a.get('spp',64); c.use_denoising=a.get('dn',True); c.use_adaptive_sampling=False
c.max_bounces=a.get('b',8); c.diffuse_bounces=a.get('b',8); c.glossy_bounces=min(4,a.get('b',8)); c.sample_clamp_indirect=10; c.pixel_filter_type='BLACKMAN_HARRIS'; c.filter_width=1.1
c.seed=a.get('seed',0)
s.render.threads_mode='FIXED'; s.render.threads=a.get('t',4)
s.render.resolution_x=1920; s.render.resolution_y=1080; s.render.resolution_percentage=int(100*a.get('res',1))
if 'border' in a:
    s.render.use_border=True; s.render.use_crop_to_border=False
    s.render.border_min_x,s.render.border_max_x,s.render.border_min_y,s.render.border_max_y=a['border']
D,pit=P['cams'][a.get('cam','play')]; az=math.radians(P['az']); p=math.radians(pit); T=Vector((P['tx'],P['ty'],P['tz']))
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera=cam
cam.data.sensor_fit='VERTICAL'; cam.data.angle_y=math.radians(40); cam.data.clip_start=.05
d=Vector((math.cos(p)*math.cos(az),math.cos(p)*math.sin(az),math.sin(p))); cam.location=T+d*D
cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
if a.get('crop'):
    s.render.resolution_x=960; s.render.resolution_y=648; s.render.use_border=False; cam.data.angle_y=2*math.atan(math.tan(math.radians(20))*648/1080)
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree
tex=nt.nodes.new('ShaderNodeTexEnvironment'); tex.image=bpy.data.images.load('/tmp/w/sky.exr'); tex.image.colorspace_settings.name='Linear Rec.709'
bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]; nt.links.new(tex.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=L['sky']
if L['sun']>0:
    l=bpy.data.lights.new('sun','SUN'); l.energy=L['sun']*math.pi; l.angle=math.radians(.53); l.color=L['suncol']; o=bpy.data.objects.new('sun',l); s.collection.objects.link(o)
    o.rotation_euler=(Vector(L.get('sundir',P['sundir']))).to_track_quat('Z','Y').to_euler()
if 'floor' in L:
    b=[n for n in bpy.data.materials[P['floormat']].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    for k,v in(('Roughness',L['floor']),('Metallic',0)):
        i=b.inputs[k]
        for l in list(i.links): bpy.data.materials[P['floormat']].node_tree.links.remove(l)
        i.default_value=v
for q in L['lamps']:
    if q.get('mesh'):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=q['r'],location=q['p']); m=bpy.data.materials.new('em'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); a1=nt.nodes.new('ShaderNodeEmission'); a1.inputs[0].default_value=(*q['c'],1); a1.inputs[1].default_value=q['e']/q['r']**2; a2=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(a1.outputs[0],a2.inputs[0]); bpy.context.object.data.materials.append(m); continue
    l=bpy.data.lights.new('p','POINT'); l.energy=q['e']*math.pi*4*math.pi; l.color=q['c']; l.shadow_soft_size=q['r']; o=bpy.data.objects.new('p',l); s.collection.objects.link(o); o.location=q['p']
op=a.get('op','')
for o in s.objects:
    lampish=o.type=='LIGHT' or (o.type=='MESH' and o.name.startswith('Sphere'))
    if op=='nolampmirror' and lampish: o.visible_glossy=False
    if op=='onlylampmirror' and not lampish: o.visible_glossy=False
    if op=='nopeople' and o.name.split('_')[0] in('Soldier','Michelle','Xbot','Corset','BarramundiFish'): o.visible_glossy=False
if op=='flat':
    b=[n for n in bpy.data.materials[P['floormat']].node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    for l in list(b.inputs['Normal'].links): b.id_data.links.remove(l)
if op=='ids':
    w.node_tree.nodes['Background'].inputs[1].default_value=0
    for o in list(s.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o); continue
        if o.type!='MESH': continue
        n=o.name.split('_')[0]; col=(1,0,0) if n in('Soldier','Michelle','Xbot') else (0,1,0) if n=='Cobble' else (0,0,1)
        m=bpy.data.materials.new('id'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); e1=nt.nodes.new('ShaderNodeEmission'); e1.inputs[0].default_value=(*col,1); o1=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e1.outputs[0],o1.inputs[0])
        for i in range(len(o.data.materials)): o.data.materials[i]=m
if a.get('clay'):
    cl=bpy.data.materials.new('clay'); cl.use_nodes=True; nt=cl.node_tree; nt.nodes.clear(); e1=nt.nodes.new('ShaderNodeBsdfDiffuse'); e1.inputs[0].default_value=(.5,.5,.5,1); o1=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e1.outputs[0],o1.inputs[0])
    for o in s.objects:
        if o.type=='MESH':
            for i in range(len(o.data.materials)): o.data.materials[i]=cl
if op=='geo2':
    w.node_tree.nodes['Background'].inputs[1].default_value=0; c.use_denoising=False; c.filter_width=.01; c.samples=1
    for o in list(s.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o); continue
        if o.type!='MESH': continue
        per=1.0 if o.name.split('_')[0] in('Soldier','Michelle','Xbot') else 0.0
        m=bpy.data.materials.new('id'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); g=nt.nodes.new('ShaderNodeNewGeometry'); x=nt.nodes.new('ShaderNodeSeparateXYZ'); y=nt.nodes.new('ShaderNodeSeparateXYZ'); k=nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(g.outputs['Normal'],x.inputs[0]); nt.links.new(g.outputs['Position'],y.inputs[0]); k.inputs[0].default_value=per+.01; 
        q=nt.nodes.new('ShaderNodeMath'); q.operation='ADD'; q.inputs[1].default_value=2; nt.links.new(x.outputs[2],q.inputs[0]); nt.links.new(q.outputs[0],k.inputs[1])
        q=nt.nodes.new('ShaderNodeMath'); q.operation='ADD'; q.inputs[1].default_value=2; nt.links.new(y.outputs[2],q.inputs[0]); nt.links.new(q.outputs[0],k.inputs[2])
        e1=nt.nodes.new('ShaderNodeEmission'); nt.links.new(k.outputs[0],e1.inputs[0]); o1=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e1.outputs[0],o1.inputs[0])
        for i in range(len(o.data.materials)): o.data.materials[i]=m
s.view_settings.view_transform='Raw'; s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='16'
if a.get('geo'):
    sys.path.insert(0,'/tmp/w'); import geo; geo.apply(s,a['geo'])
s.render.filepath='/tmp/w/out/'+a['out']; bpy.ops.render.render(write_still=True)
