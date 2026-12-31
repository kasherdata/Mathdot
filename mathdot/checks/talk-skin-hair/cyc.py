import bpy,sys,math,json,numpy as np
from mathutils import Vector,Matrix
a=dict(hair='strands',sss=1,eyes='real',spp=48,res=1,t=4); a.update(json.loads(sys.argv[1]))
bpy.ops.wm.open_mainfile(filepath='/tmp/w/char.blend'); s=bpy.context.scene; P=json.load(open('/tmp/w/params.json')); L=P[a['light']]
if a.get('only')=='sun': L['sky']=0
if a.get('only')=='sky': L['sun']=0; L['lamps']=[]
s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=a['spp']; c.use_denoising=True; c.use_adaptive_sampling=False
c.max_bounces=c.diffuse_bounces=c.transmission_bounces=c.glossy_bounces=a.get('b',16); c.transparent_max_bounces=32; c.sample_clamp_indirect=a.get("clamp",10); c.pixel_filter_type='BLACKMAN_HARRIS'; c.filter_width=1.2; s.cycles_curves.shape='THICK' if a.get('thick') else 'RIBBONS'
s.render.threads_mode='FIXED'; s.render.threads=a['t']; s.render.resolution_x,s.render.resolution_y=1920,1080; s.render.resolution_percentage=int(100*a['res'])
if 'border' in a: s.render.use_border=True; s.render.border_min_x,s.render.border_max_x,s.render.border_min_y,s.render.border_max_y=a['border']
P['cam'].update(a.get('cam',{})); K=P['cam']; y,p=math.radians(K['yaw']),math.radians(K['pitch']); d=Vector((math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p))); T=Vector(K['t'])
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera=cam; cam.data.sensor_fit='VERTICAL'; cam.data.angle_y=math.radians(K['fov']); cam.data.clip_start=.02; cam.location=T+d*K['dist']; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree; tx=nt.nodes.new('ShaderNodeTexEnvironment'); tx.image=bpy.data.images.load('/tmp/w/sky.exr'); tx.image.colorspace_settings.name='Linear Rec.709'
bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]; nt.links.new(tx.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=L['sky']
if L['sun']>0:
    l=bpy.data.lights.new('sun','SUN'); l.energy=L['sun']*math.pi; l.angle=math.radians(a.get('sunsize',.53)); l.color=L['suncol']; o=bpy.data.objects.new('sun',l); s.collection.objects.link(o); o.rotation_euler=Vector(L['sundir']).to_track_quat('Z','Y').to_euler()
for q in L['lamps']:
    l=bpy.data.lights.new('p','POINT'); l.energy=q['e']*math.pi*4*math.pi; l.color=q['c']; l.shadow_soft_size=q['r']; o=bpy.data.objects.new('p',l); s.collection.objects.link(o); o.location=q['p']
O=bpy.data.objects; bs=lambda n:[q for q in bpy.data.materials[n].node_tree.nodes if q.type=='BSDF_PRINCIPLED'][0]
for n in ('cloth','hair','cards','lash','pearl','inner'): bs(n).inputs['Roughness'].default_value=dict(cloth=.75,pearl=.2,inner=.4).get(n,.45)
if a['sss']:
    b=bs('skin'); b.subsurface_method='RANDOM_WALK'; b.inputs['Subsurface Weight'].default_value=1; b.inputs['Subsurface Radius'].default_value=tuple(a.get('mm',(3.67,1.37,.68))); b.inputs['Subsurface Scale'].default_value=.001
if a['hair']=='strands':
    O['hair'].hide_render=False; O['cards'].hide_render=True
    # what is left of the painted shape: dark core, 11 mm further in
    me=O['hair'].data; V=np.array([v.co[:] for v in me.vertices],'f'); VN=np.array([v.normal[:] for v in me.vertices],'f'); V-=VN*.011; me.vertices.foreach_set('co',V.ravel()); me.update(); m=bpy.data.materials.new('core'); m.use_nodes=True; b=[q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value=(.05,.028,.015,1); b.inputs['Roughness'].default_value=.9; b.inputs['Specular IOR Level'].default_value=.1; me.materials.clear(); me.materials.append(m)
    z=np.load('/tmp/w/strands.npz'); S,C=z['S'],z['C']; n,k=S.shape[:2]; cu=bpy.data.hair_curves.new('h'); cu.add_curves([k]*n); cu.position_data.foreach_set('vector',S.ravel()); t=np.linspace(0,1,k); r=np.tile(a.get('rad',.00005)*np.clip(np.minimum(t/.08+.3,(1-t)/.3+.25),0,1),n).astype('f'); cu.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',r)
    lin=np.where(C<=.04045,C/12.92,((C+.055)/1.055)**2.4); ca=cu.attributes.new('col','FLOAT_COLOR','CURVE'); ca.data.foreach_set('color',np.concatenate([lin,np.ones((n,1))],1).astype('f').ravel())
    m=bpy.data.materials.new('strand'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); h=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.model='CHIANG'; h.parametrization='COLOR'; at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='col'; nt.links.new(at.outputs['Color'],h.inputs['Color']); h.inputs['Roughness'].default_value=.3; h.inputs['Radial Roughness'].default_value=.3; h.inputs['Random Roughness'].default_value=0; h.inputs['Coat'].default_value=0; nt.links.new(h.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0]); cu.materials.append(m); s.collection.objects.link(O.new('strands',cu))
if a['hair']=='none': O['hair'].hide_render=O['cards'].hide_render=True
if a['eyes']=='real':
    O['eyepaint'].hide_render=True; exec(open("/tmp/w/eye.py").read(),dict(globals()))
if a.get('mask'):
    w.node_tree.nodes['Background'].inputs[1].default_value=0
    for m in bpy.data.materials:
        if not m.node_tree: continue
        k=m.name; e=(1,0,0) if k=='skin' else (0,1,0) if k in('strand','hair','cards','core') else (0,0,1) if k in('eyepaint','iris','white','glass','dark') else (0,0,0); nt=m.node_tree; nt.nodes.clear(); q=nt.nodes.new('ShaderNodeEmission'); q.inputs[0].default_value=(*e,1); nt.links.new(q.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    for o in list(O):
        if o.type=='LIGHT': o.hide_render=True
    c.use_denoising=False
s.view_settings.view_transform='Raw'; s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='16'; s.render.filepath='/tmp/w/out/'+a['out']; bpy.ops.render.render(write_still=True)
