"""Original folded costume-drape visual fixture; actual Blender Cycles CPU, no private asset.
blender -b -t 4 --python-exit-code 1 --python scene.py -- OUT [SPP]
"""
import bpy,sys,os,math,json,time,numpy as np
from mathutils import Vector
from math import sin,cos,pi
OUT=sys.argv[sys.argv.index('--')+1];os.makedirs(OUT,exist_ok=True)
SPP=int(sys.argv[sys.argv.index('--')+2]) if len(sys.argv)>sys.argv.index('--')+2 else 48
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
def mat(name,c,r,m=0,em=0):
    a=bpy.data.materials.new(name);a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
    if em:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em
    return a
BASE=(.135,.013,.023);ROUGH=.66;SPEC=.35;SHEEN=(.72,.105,.17);SW=.65;SR=.45
modes=['pbr','artist','sheen','lambert']
def clothmat(mode):
    m=mat('burgundy drape '+mode,BASE,ROUGH);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');p.inputs['Specular IOR Level'].default_value=SPEC
    # Artist-tuned ordinary PBR: stronger directional anisotropy and broad facing tint,
    # a deliberately strong artistic approximation, not exact Godot native rim term.
    if mode=='artist':
        p.inputs['Roughness'].default_value=.54;p.inputs['Specular IOR Level'].default_value=.44
        p.inputs['Anisotropic IOR Level'].default_value=.38
        # Facing is zero near front and increases toward rim; use normal·view directly instead.
        geo=n.new('ShaderNodeNewGeometry');dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';l.new(geo.outputs['Normal'],dot.inputs[0]);l.new(geo.outputs['Incoming'],dot.inputs[1])
        powr=n.new('ShaderNodeMath');powr.operation='ABSOLUTE';l.new(dot.outputs['Value'],powr.inputs[0])
        inv=n.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;l.new(powr.outputs[0],inv.inputs[1])
        sq=n.new('ShaderNodeMath');sq.operation='POWER';sq.inputs[1].default_value=.80;l.new(inv.outputs[0],sq.inputs[0])
        mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[1].default_value=(*BASE,1);mix.inputs[2].default_value=(.32,.045,.065,1);l.new(sq.outputs[0],mix.inputs[0]);l.new(mix.outputs[0],p.inputs['Base Color'])
    if mode=='sheen':
        p.inputs['Sheen Weight'].default_value=SW;p.inputs['Sheen Roughness'].default_value=SR;p.inputs['Sheen Tint'].default_value=(*SHEEN,1)
    if mode=='lambert':
        diff=n.new('ShaderNodeBsdfDiffuse');diff.inputs['Color'].default_value=(1,1,1,1);diff.inputs['Roughness'].default_value=0
        l.new(diff.outputs['BSDF'],n.get('Material Output').inputs['Surface'])
    # Actual AOV world position encoded by built-in pass; explicit N/T and coverage in shader.
    geo=n.new('ShaderNodeNewGeometry');tan=n.new('ShaderNodeTangent');tan.direction_type='UV_MAP';tan.uv_map='cloth_uv'
    for name,socket in [('cloth_normal',geo.outputs['Normal']),('cloth_tangent',tan.outputs['Tangent'])]:
        scale=n.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=.5;l.new(socket,scale.inputs[0])
        off=n.new('ShaderNodeVectorMath');off.operation='ADD';off.inputs[1].default_value=(.5,.5,.5);l.new(scale.outputs[0],off.inputs[0])
        a=n.new('ShaderNodeOutputAOV');a.name=name;a.aov_name=name;l.new(off.outputs[0],a.inputs['Color'])
    a=n.new('ShaderNodeOutputAOV');a.name='cloth_coverage';a.aov_name='cloth_coverage';a.inputs['Value'].default_value=1.
    return m
mats=[clothmat(m) for m in modes]
# Author drape in meters: small hanging panel, broad coherent folds, not a cloth simulation.
# x horizontal, z vertical, camera looks along +Y. Smooth exact same geometry each mode.
def surf(u,v):
    width=.50*(.86+.14*sin(pi*v/2))
    x=(u-.5)*width+.018*sin(2*pi*v)*(.2+.8*abs(2*u-1))
    z=1.82-.68*v+.020*cos(2*pi*u)*v*v+.012*sin(6*pi*u+.5)*v
    amp=.014+.035*sin(pi*v/2)
    y=.05+amp*(sin(7*pi*u+(.75+v)*sin(2*pi*v))+.20*sin(13*pi*u-2*v))+.010*sin(2*pi*v+1.4*u)
    return (x,y,z)
nu,nv=120,150;v=[surf(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]
f=[(j*(nu+1)+i,(j+1)*(nu+1)+i,(j+1)*(nu+1)+i+1,j*(nu+1)+i+1) for j in range(nv) for i in range(nu)]
me=bpy.data.meshes.new('folded drape');me.from_pydata(v,[],f);me.update();ob=bpy.data.objects.new('authored burgundy drape',me);bpy.context.collection.objects.link(ob);me.materials.append(mats[0]);uv=me.uv_layers.new(name='cloth_uv')
for p in me.polygons:
    p.use_smooth=True
    for li in p.loop_indices:
      k=me.loops[li].vertex_index;uv.data[li].uv=(k%(nu+1)/nu,1-(k//(nu+1))/nv)
# border thickness actual thin hem, same across conditions; not part of AOV test surface.
hem=mat('matching dark hem',(.060,.009,.014),.7)
def curve(name,pts,r,ma):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.resolution_u=2;c.bevel_resolution=2
    sp=c.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,x in zip(sp.points,pts):p.co=(*x,1)
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);c.materials.append(ma)
for u in [0,1]:curve('thin selvage',[surf(u,i/150) for i in range(151)],.0018,hem)
curve('thin curved lower hem',[surf(i/120,1) for i in range(121)],.0027,hem)
brass=mat('muted bronze fixture',(.27,.14,.055),.48,.8)
def cube(name,loc,scale,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(m);return o
rod=cube('hanging bar',(0,.065,1.84),(.58,.021,.026),brass)
for x in [-.305,.305]:cube('bar end',(x,.065,1.84),(.022,.037,.045),brass)
# neutral backdrop with low luminance and no detailed competing texture.
wall=mat('neutral charcoal chamber',(.067,.075,.079),.8,em=.20);cube('back wall',(0,.60,1.48),(3,.06,2.4),wall)
frame=mat('subtle dark frame',(.10,.10,.095),.75,em=.04)
for x in [-.72,.72]:cube('background architectural bar',(x,.56,1.48),(.033,.03,1.7),frame)
# Camera: small panel ~180–240px tall in true 640x480 display.
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.lens=50;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=32
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
sun=bpy.data.lights.new('single key','SUN');sun.energy=2.5;sun.angle=math.radians(4);sun.color=(1.,.95,.89);light=bpy.data.objects.new('single key',sun);bpy.context.collection.objects.link(light)
world=bpy.data.worlds.new('minimal ambient');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.15,.17,.20,1);world.node_tree.nodes['Background'].inputs[1].default_value=.035
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=SPP;scene.cycles.seed=119;scene.cycles.use_denoising=False;scene.cycles.max_bounces=3;scene.cycles.diffuse_bounces=1;scene.cycles.glossy_bounces=1
scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX'
vl=bpy.context.view_layer;vl.use_pass_z=True;vl.use_pass_position=True;vl.use_pass_diffuse_direct=True
for name,typ in [('cloth_normal','COLOR'),('cloth_tangent','COLOR'),('cloth_coverage','VALUE')]:
 a=vl.aovs.add();a.name=name;a.type=typ
scene.use_nodes=True;nodes=scene.node_tree.nodes;nodes.clear();rl=nodes.new('CompositorNodeRLayers');co=nodes.new('CompositorNodeComposite');scene.node_tree.links.new(rl.outputs['Image'],co.inputs[0])
passnames=['Depth','Position','cloth_normal','cloth_tangent','cloth_coverage','DiffDir'];files={}
for name in passnames:
    node=nodes.new('CompositorNodeOutputFile');node.base_path=OUT;node.format.file_format='OPEN_EXR';node.format.color_mode='RGB' if name not in ['Depth','cloth_coverage'] else 'BW';node.format.color_depth='32';scene.node_tree.links.new(rl.outputs[name],node.inputs[0]);files[name]=node
def setup(camx,lightdir):
    cam.location=(camx,-2.03,1.55);aim(cam,(0,.05,1.48))
    L=Vector(lightdir).normalized();light.location=L*3;aim(light,(0,0,0));bpy.context.view_layer.update()
    return {'camera_origin':list(cam.location),'camera_world_matrix':[list(r) for r in cam.matrix_world],'light_to_source':list(L),'sun_energy':sun.energy,'sun_rgb':list(sun.color),'sun_angle_deg':math.degrees(sun.angle)}
def render(label,mode):
    ob.data.materials[0]=mats[modes.index(mode)]
    # pass AOVs identical geometry for all modes; retain only PBR data.
    for name,node in files.items():node.mute=mode!='lambert' if name=='DiffDir' else mode!='pbr';node.file_slots[0].path=label+'_'+name+'_'
    s=scene.render.image_settings;s.file_format='OPEN_EXR';s.color_mode='RGBA';s.color_depth='32';scene.render.filepath=os.path.join(OUT,label+'_'+mode+'.exr')
    start=time.monotonic();bpy.ops.render.render(write_still=True)
    s.file_format='PNG';s.color_mode='RGBA';s.color_depth='8';bpy.data.images['Render Result'].save_render(os.path.join(OUT,label+'_'+mode+'.png'),scene=scene)
    print('RESULT',label,mode,round(time.monotonic()-start,3),flush=True)
meta={'size':[640,480],'lens_mm':50,'sensor_height_mm':32,'vertical_fov_deg':math.degrees(2*math.atan(32/100)),'base_rgb':BASE,'base_roughness':ROUGH,'specular_ior_level':SPEC,'base_ior':1.5,'sheen_weight':SW,'sheen_roughness':SR,'sheen_tint':SHEEN,'spp':SPP,'seed':119,'artist_roughness':.54,'artist_spec':.44,'artist_anisotropy':.38,'world_strength':.035,'world_rgb':[.15,.17,.20],'photos':{},'geometry':'authored fixed drape 0.50x0.68m, no dynamics'}
for label,cx,ld in [('front_left',.035,(-.50,-.75,.43)),('opposite',.035,(.73,-.47,.46)),('grazing',.39,(-.86,-.21,.45))]:
    meta['photos'][label]=setup(cx,ld);open(os.path.join(OUT,'metadata.json'),'w').write(json.dumps(meta,indent=2))
    for mode in modes:render(label,mode)
print('META',json.dumps(meta),flush=True)
