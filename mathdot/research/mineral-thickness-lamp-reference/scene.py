"""Original graded mineral window lamp. Actual CPU Cycles, known planar thickness.
Bulk-only volume target with index-matched straight transparency + common weak gloss,
not an exact refractive marble material. Owner gameplay first; default one backlit condition.
blender -b -t 4 --python-exit-code 1 --python scene.py -- OUT [SPP] [all]
"""
import bpy,sys,os,math,json,time,numpy as np
from mathutils import Vector
OUT=sys.argv[sys.argv.index('--')+1];os.makedirs(OUT,exist_ok=True)
SPP=int(sys.argv[sys.argv.index('--')+2]) if len(sys.argv)>sys.argv.index('--')+2 else 32
ALL='all' in sys.argv; bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
# Jensen et al. 2001 Figure 5(b), reduced scattering and absorption /mm.
# Set g=0 so reduced scattering is actual scattering, explicit similarity assumption;
# no measured phase function. Convert to m^-1 for identity-scale geometry in world m.
SIGS=np.array([2.19,2.62,3.00])*1000;SIGA=np.array([.0021,.0041,.0071])*1000
R_INF=np.array([.83,.79,.75]);DMFP=np.sqrt(1/(3*SIGA*(SIGA+SIGS))) # m diffuse attenuation length
THICK_MM=[2.,4.,6.,8.]
# Positive finite layer 2-flux ordinary authored static diffuse reflectance/transmittance.
# Conventional approximate transport coefficients K=σa,S=σs'/2; not fitted physical truth.
def sheet(d):
 K=SIGA;S=.5*SIGS;a=1+K/S;b=np.sqrt(a*a-1);h=b*S*d
 den=a*np.sinh(h)+b*np.cosh(h)
 return np.sinh(h)/den,b/den
modes=['pbr','sss','sheet','bulk']
def material(name,base=(.5,.5,.5),rough=.6,metal=0,em=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*base,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 if em:p.inputs['Emission Color'].default_value=(*base,1);p.inputs['Emission Strength'].default_value=em
 return m
def slabmat(thick,mode):
 m=material(f'mineral {thick}mm {mode}',R_INF,.52);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');out=n.get('Material Output')
 p.inputs['IOR'].default_value=1.5;p.inputs['Specular IOR Level'].default_value=0
 if mode=='sss':
    p.inputs['Subsurface Weight'].default_value=1
    # Common practical material mapping from measured diffuse attenuation length, not exact random-walk σ conversion.
    p.inputs['Subsurface Scale'].default_value=.01
    p.inputs['Subsurface Radius'].default_value=tuple(DMFP/.01)
    p.inputs['IOR'].default_value=1.01 # near-index-matched bulk comparator
    if p.inputs.get('Subsurface IOR') is not None:p.inputs['Subsurface IOR'].default_value=1.01
    p.inputs['Subsurface Anisotropy'].default_value=0
 if mode in ['pbr','sss']:base=p.outputs['BSDF']
 if mode=='sheet':
    R,T=sheet(thick*.001)
    diffuse=n.new('ShaderNodeBsdfDiffuse');diffuse.inputs['Color'].default_value=(*R,1);diffuse.inputs['Roughness'].default_value=0
    trans=n.new('ShaderNodeBsdfTranslucent');trans.inputs['Color'].default_value=(*T,1)
    add=n.new('ShaderNodeAddShader');l.new(diffuse.outputs['BSDF'],add.inputs[0]);l.new(trans.outputs['BSDF'],add.inputs[1]);base=add.outputs[0]
 if mode=='bulk':
    transparent=n.new('ShaderNodeBsdfTransparent');transparent.inputs['Color'].default_value=(1,1,1,1);base=transparent.outputs[0]
    scat=n.new('ShaderNodeVolumeScatter');scat.inputs['Color'].default_value=(*(SIGS/SIGS.max()),1);scat.inputs['Density'].default_value=float(SIGS.max());scat.inputs['Anisotropy'].default_value=0
    absorb=n.new('ShaderNodeVolumeAbsorption');absorb.inputs['Color'].default_value=(*(1-SIGA/SIGA.max()),1);absorb.inputs['Density'].default_value=float(SIGA.max())
    add=n.new('ShaderNodeAddShader');l.new(scat.outputs[0],add.inputs[0]);l.new(absorb.outputs[0],add.inputs[1]);l.new(add.outputs[0],out.inputs['Volume'])
 # Same approximate weak surface reflection on all four, not Snell boundary.
 g=n.new('ShaderNodeBsdfGlossy');g.inputs['Color'].default_value=(1,1,1,1);g.inputs['Roughness'].default_value=.18
 mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.04;l.new(base,mix.inputs[1]);l.new(g.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
 for name,value in [('slab_coverage',1.),('slab_thickness_mm',thick)]:
    a=n.new('ShaderNodeOutputAOV');a.aov_name=name;a.inputs['Value'].default_value=value
 return m
materials=[[slabmat(t,m) for m in modes] for t in THICK_MM]
bronze=material('bronze frame',(.20,.10,.026),.42,.75);wall=material('neutral wall',(.045,.060,.065),.78,em=.08)
def cube(name,center,scale,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.scale=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
# Four constant thickness rectangular panes. Front surface y=0, normal (0,-1,0).
w=.092;h=.385;z0=1.40;centers=[-.1485,-.0495,.0495,.1485];panes=[]
for i,(x,t) in enumerate(zip(centers,THICK_MM)):
 panes.append(cube('mineral pane '+str(t)+'mm',(x,t*.0005,z0),(w,t*.001,h),materials[i][0]))
for x in [-.202,-.099,0,.099,.202]:
 cube('thin frame upright',(x,.003,z0),(.007,.015,h+.022),bronze)
for z in [z0-h/2-.009,z0+h/2+.009]:
 cube('horizontal frame rail',(0,.003,z),(.416,.015,.015),bronze)
cube('neutral rear wall',(0,.75,z0),(3,.08,2),wall)
# rear wall would occlude infinite sun from rear; remove it in rear lighting via camera-only visibility.
# It remains visible to camera rays but does not cast shadows or indirect transport.
bw=bpy.context.object
bw.visible_shadow=False;bw.visible_diffuse=False;bw.visible_glossy=False;bw.visible_transmission=False;bw.visible_volume_scatter=False
bpy.ops.object.camera_add(location=(.055,-1.43,1.42));cam=bpy.context.object;scene.camera=cam;cam.data.lens=53;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=32
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
aim(cam,(0,.005,z0))
sd=bpy.data.lights.new('single directional light','SUN');sd.energy=6.;sd.angle=math.radians(3);light=bpy.data.objects.new('single directional light',sd);bpy.context.collection.objects.link(light)
world=bpy.data.worlds.new('dim neutral studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.13,.15,1);world.node_tree.nodes['Background'].inputs[1].default_value=.015
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=SPP;scene.cycles.seed=143;scene.cycles.use_denoising=False
scene.cycles.max_bounces=256;scene.cycles.volume_bounces=256;scene.cycles.diffuse_bounces=16;scene.cycles.glossy_bounces=8;scene.cycles.transparent_max_bounces=16
scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX'
vl=bpy.context.view_layer;vl.use_pass_z=True;vl.use_pass_position=True;vl.use_pass_normal=True
for name in ['slab_coverage','slab_thickness_mm']:
 a=vl.aovs.add();a.name=name;a.type='VALUE'
scene.use_nodes=True;n=scene.node_tree.nodes;n.clear();r=n.new('CompositorNodeRLayers');c=n.new('CompositorNodeComposite');scene.node_tree.links.new(r.outputs['Image'],c.inputs[0]);files={}
for name in ['Depth','Position','Normal','slab_coverage','slab_thickness_mm']:
 a=n.new('CompositorNodeOutputFile');a.base_path=OUT;a.format.file_format='OPEN_EXR';a.format.color_depth='32';a.format.color_mode='BW' if name not in ['Position','Normal'] else 'RGB';scene.node_tree.links.new(r.outputs[name],a.inputs[0]);files[name]=a
def setup(label,L,col):
 L=Vector(L).normalized();light.location=L*3;aim(light,(0,0,z0));sd.color=col
 # aim towards frame center using L relative to center, so exact ray light-to-source vector.
 light.location=Vector((0,0,z0))+L*3;aim(light,(0,0,z0));bpy.context.view_layer.update()
 return {'camera_origin':list(cam.location),'camera_world_matrix':[list(v) for v in cam.matrix_world],'light_to_source':list(L),'sun_energy':sd.energy,'sun_angle_deg':math.degrees(sd.angle),'sun_rgb':list(sd.color)}
def render(label,mode):
 i=modes.index(mode)
 for k,o in enumerate(panes):o.data.materials[0]=materials[k][i]
 for name,node in files.items():node.mute=mode!='pbr';node.file_slots[0].path=label+'_'+name+'_'
 s=scene.render.image_settings;s.file_format='OPEN_EXR';s.color_mode='RGBA';s.color_depth='32';scene.render.filepath=os.path.join(OUT,label+'_'+mode+'.exr')
 st=time.monotonic();bpy.ops.render.render(write_still=True)
 s.file_format='PNG';s.color_mode='RGBA';s.color_depth='8';bpy.data.images['Render Result'].save_render(os.path.join(OUT,label+'_'+mode+'.png'),scene=scene)
 print('RESULT',label,mode,time.monotonic()-st,flush=True)
meta={'resolution':[640,480],'sensor_height_mm':32,'lens_mm':53,'thick_mm':THICK_MM,'pane_centers_x_m':centers,'pane_width_m':w,'pane_height_m':h,'pane_z_center_m':z0,'camera_front_y_m':0.,'sigma_s_m_inverse':SIGS.tolist(),'sigma_a_m_inverse':SIGA.tolist(),'g_assumed':0,'reference_eta_boundary':'index-matched transparent + common 4% glossy; not true Fresnel/Snell','measured_diffuse_reflectance':R_INF.tolist(),'dmfp_m':DMFP.tolist(),'sheet_RT':[tuple(x.tolist() for x in sheet(d*.001)) for d in THICK_MM],'spp':SPP,'seed':143,'max_bounces':scene.cycles.max_bounces,'volume_bounces':scene.cycles.volume_bounces,'photos':{}}
ph=[('back',(.08,.99,.13),(1,.97,.91)),('front',(-.35,-.93,.1),(1,.97,.91)),('oblique_back',(-.60,.74,.30),(1,.77,.48))]
if not ALL:ph=ph[:1]
for label,L,col in ph:
 meta['photos'][label]=setup(label,L,col);open(os.path.join(OUT,'metadata.json'),'w').write(json.dumps(meta,indent=2))
 for mode in modes:render(label,mode)
print('META',json.dumps(meta),flush=True)
