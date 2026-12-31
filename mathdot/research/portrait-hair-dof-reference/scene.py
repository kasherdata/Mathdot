"""Original clothed neutral mannequin + separate backdrop for DoF reference.
blender -b -t 4 --python-exit-code 1 --python scene.py -- OUT [samples]
"""
import bpy, math, sys, os, time, json, random
import numpy as np
from mathutils import Vector
from math import sin,cos,pi,sqrt,exp
OUT=sys.argv[sys.argv.index('--')+1];os.makedirs(OUT,exist_ok=True)
SPP=int(sys.argv[sys.argv.index('--')+2]) if len(sys.argv)>sys.argv.index('--')+2 else 96
rng=np.random.default_rng(94)
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
fg=[];bg=[]
def mat(name,c,r=.5,m=0,sss=0,em=0):
    a=bpy.data.materials.new(name);a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
    if sss:p.inputs['Subsurface Weight'].default_value=sss;p.inputs['Subsurface Radius'].default_value=(1,.45,.2);p.inputs['Subsurface Scale'].default_value=.002
    if em:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em
    return a
skin=mat('neutral sandstone/skin tone',(.36,.19,.11),.55,sss=.035);earmat=mat('ear inset',(.24,.105,.067),.59)
lip=mat('subtle lip',(.26,.086,.058),.58);dark=mat('mouth and lid line',(.07,.023,.018),.65)
white=mat('sclera',(.71,.63,.56),.32);iris=mat('hazel iris',(.11,.072,.033),.39);pupil=mat('pupil',(.005,.004,.003),.29)
hairmats=[mat('chestnut %s'%i,c,.38) for i,c in enumerate([(.024,.011,.006),(.038,.017,.009),(.055,.022,.010),(.079,.033,.013)])]
cloth=mat('teal high collar garment',(.035,.091,.096),.68);shirt=mat('warm collar',(.11,.073,.039),.72);gold=mat('brass braid',(.55,.30,.065),.38,.8)
def mesh(name,v,f,ma,group,smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(ma);group.append(o)
    if smooth:
      for p in me.polygons:p.use_smooth=True
    return o
def uv(name,loc,scale,ma,grp,rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(ma);grp.append(o)
    if rot:o.rotation_euler=rot
    for p in o.data.polygons:p.use_smooth=True
    return o
def cubes(name,loc,scale,ma,grp):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(ma);grp.append(o);return o
def curves(name,paths,rad,ma,grp,res=2):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=2;c.bevel_depth=rad;c.bevel_resolution=res;c.use_fill_caps=True
    for pts in paths:
      s=c.splines.new('POLY');s.points.add(len(pts)-1)
      for p,t in zip(s.points,pts):p.co=(*t[:3],1);p.radius=t[3] if len(t)>3 else 1
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);c.materials.append(ma);grp.append(o);return o
# face shape controlled by a continuous horizontal cross-section; front is -Y.
# z profile from chin to scalp, asymmetrical feature relief on front.
zs=np.array([1.405,1.424,1.45,1.48,1.51,1.54,1.566,1.595,1.625,1.665,1.705,1.75,1.778,1.795])
ws=np.array([.003,.035,.057,.069,.079,.087,.090,.089,.086,.087,.083,.062,.031,.002])
ds=np.array([.007,.045,.064,.078,.091,.097,.103,.108,.107,.105,.097,.080,.049,.005])
def face_z(x,z): # front negative y relief; subtract outward feature heights
    # central nose bridge, tip and wings; cheeks, mouth, upper forehead.
    def g(a,b,sx,sz):return exp(-((x-a)/sx)**2-((z-b)/sz)**2)
    return .020*g(0,1.574,.016,.040)+.031*g(0,1.548,.020,.016)+.010*(g(-.019,1.541,.012,.012)+g(.019,1.541,.012,.012))+.008*(g(-.048,1.548,.027,.028)+g(.048,1.548,.027,.028))+.007*g(0,1.49,.035,.013)-.011*(g(-.033,1.595,.021,.014)+g(.033,1.595,.021,.014))+.007*(g(-.035,1.620,.029,.010)+g(.035,1.620,.029,.010))
def profile(z,t):
    w=float(np.interp(z,zs,ws));d=float(np.interp(z,zs,ds));x=w*sin(t);front=max(0,cos(t));y=.010-d*cos(t)-front**5*face_z(x,z)
    return x,y,z
n=120;k=100;v=[profile(float(z),2*pi*i/n) for z in np.linspace(zs[0],zs[-1],k) for i in range(n)];f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k-1) for i in range(n)];f.extend([tuple(range(n-1,-1,-1)),tuple((k-1)*n+i for i in range(n))]);mesh('authored continuously shaped head',v,f,skin,fg)
# compact intact eyes, slightly inset; skin upper eyelids and narrow lower contours
for sg in [-1,1]:
    x=sg*.034
    uv('eye white',(x,-.0795,1.595),(.022,.016,.011),white,fg)
    uv('iris',(x,-.094,1.595),(.0076,.0035,.008),iris,fg)
    uv('pupil',(x,-.0970,1.595),(.0038,.0015,.0047),pupil,fg)
    paths=[]
    for upper in [False,True]:
      pts=[]
      for a in np.linspace(0,pi,19):
        xx=x+.022*cos(a);zz=1.595+(1 if upper else -1)*.0102*sin(a);yy=-.087-.0075*sin(a)
        pts.append((xx,yy,zz,1.0))
      curves('upper eyelid' if upper else 'lower eyelid',[pts],.0018 if upper else .0013,skin,fg)
      if upper:curves('fine lash line',[[(xx,yy-.0011,zz-.0006,r) for xx,yy,zz,r in pts]],.00065,dark,fg)
    brow=[]
    for a in np.linspace(-1,1,33):brow.append((x+a*.023,-.096+.012*abs(a),1.623+.005*(1-a*a),.7+.3*(1-a*a)))
    curves('brows',[brow],.0018,hairmats[0],fg)
    uv('ear',(sg*.091,.000,1.570),(.019,.020,.039),skin,fg,rot=(0,sg*.15,sg*.07))
    uv('ear inner',(sg*.103,-.013,1.574),(.008,.006,.022),earmat,fg)
    uv('nostril',(sg*.012,-.1135,1.538),(.006,.003,.0027),dark,fg)
# understated closed lips
for sign in [-1,1]:
    pts=[]
    for t in np.linspace(-1,1,33):pts.append((.027*t,-.088-.013*(1-t*t),1.495+sign*.0045*(1-t*t),.45+.55*(1-t*t)))
    curves('lip bow',[pts],.0033,lip,fg)
curves('lip division',[[(-.025,-.087,1.495),(-.012,-.101,1.494),(0,-.103,1.495),(.012,-.101,1.494),(.025,-.087,1.495)]],.00075,dark,fg)
# neck and fully clothed shoulders
uv('neck',(0,.013,1.397),(.054,.055,.084),skin,fg)
uv('garment body',(0,.034,1.192),(.251,.104,.197),cloth,fg)
uv('left shoulder',(-.175,.026,1.285),(.113,.10,.091),cloth,fg,rot=(0,-.24,0))
uv('right shoulder',(.175,.026,1.285),(.113,.10,.091),cloth,fg,rot=(0,.24,0))
uv('tall collar',(0,.012,1.373),(.071,.070,.034),shirt,fg)
curves('trim',[[ (.072*cos(t),.012+.071*sin(t),1.381+.007*cos(2*t),1) for t in np.linspace(0,2*pi,81)]],.0024,gold,fg)
# hair cap, swept actual mesh+strand curves
# polar θ from top; hairline shallower in front, lower at back and sides.
def cap_end(p):return 1.04+.68*(1-cos(p))+.09*sin(p*3+.3)
def cap(t,p,s=1.0,wiggle=0):
    # crown z at1.811, ellipsoid side at1.623, back at1.435.
    return (.106*s*sin(t)*sin(p)+wiggle,.017-.117*s*sin(t)*cos(p),1.628+.184*cos(t))
vn=100;nk=35;vv=[cap(.018+(cap_end(2*pi*i/vn)-.018)*j/nk,2*pi*i/vn) for j in range(nk+1) for i in range(vn)];ff=[(j*vn+i,j*vn+(i+1)%vn,(j+1)*vn+(i+1)%vn,(j+1)*vn+i) for j in range(nk) for i in range(vn)];ff.append(tuple(range(vn-1,-1,-1)));mesh('solid base hair cap',vv,ff,hairmats[0],fg)
for group in range(4):
    path=[]
    for i in range(275):
        phi=float(rng.uniform(0,2*pi)); tstart=float(rng.uniform(.035,.29)); length=float(rng.uniform(.82,1.07))
        pts=[]
        for j in range(20):
            q=j/19.;p=phi+.38*(q-.15)*sin(phi+.6);t=tstart+q*(cap_end(p)*length-tstart)
            x,y,z=cap(t,p,1.012+.008*sin(3*p+q));pts.append((x,y,z,.6+.4*sin(pi*q)**.5 if j not in [0,19] else .28))
        path.append(pts)
    curves('fine combed real hair '+str(group),path,.00053,hairmats[group],fg,1)
# side wisps physically in front of high contrast background; fine raised curls
for sg in [-1,1]:
    paths=[]
    for i in range(95):
        p0=sg*(1.07+float(rng.uniform(0,.55)));t0=float(rng.uniform(.48,1.2));a=float(rng.uniform(.006,.04));length=float(rng.uniform(.08,.16))
        x0,y0,z0=cap(t0,p0,1.008)
        phase=float(rng.uniform(-1,1));pts=[]
        for j in range(28):
          q=j/27.;x=x0+sg*(a*sin(pi*q*.84)+.012*q+.004*sin(7*q+phase)*q);y=y0-.032*q+.016*sin(pi*q);z=z0-length*q+.008*sin(2*pi*q)
          pts.append((x,y,z,max(.08,(1-q)**.55)))
        paths.append(pts)
    curves('silhouette flyaway '+str(sg),paths,.00034,hairmats[1 if sg<0 else 2],fg,1)
# several strands loose across side forehead, never eyes
paths=[]
for i in range(28):
    x0=.035+.0017*i;pts=[]
    for q in np.linspace(0,1,20):
      pts.append((x0+.041*q+.004*sin(pi*q),-.083-.018*sin(pi*q),1.754-.097*q,max(.08,1-q*.89)))
    paths.append(pts)
curves('soft temple strands',paths,.00040,hairmats[2],fg,1)
# colorful known backdrop at farther distance: separate geometry, no reflections on subject.
wall=mat('deep slate backdrop',(.048,.075,.091),.75,em=.22);wood=mat('mahogany background frame',(.18,.073,.028),.69,em=.12)
warm=mat('warm amber lantern',(.95,.22,.035),.4,em=3.5);cool=mat('blue glass window',(.045,.37,.70),.3,em=1.65);cream=mat('ivory panel',(.45,.36,.23),.8,em=.7);red=mat('warm red ornament',(.66,.058,.024),.5,em=1.4)
cubes('back wall',(0,2.05,1.58),(5,.08,3.2),wall,bg)
# geometry ~1.6m behind; bright background strips intersect hair edges intentionally
for x in [-.87,-.46,.46,.87]:
    cubes('window upright',(x,1.72,1.61),(.043,.03,1.50),wood,bg)
for x in [-.63,.62]:
    cubes('window glowing panel',(x,1.78,1.72),(.30,.025,.64),cool,bg)
    for z in [1.52,1.79,2.03]:cubes('crossbars',(x,1.71,z),(.33,.03,.025),wood,bg)
for x,z,r in [(-.73,1.79,.085),(-.35,1.48,.065),(.35,1.85,.08),(.70,1.39,.062),(-.1,1.99,.061),(.19,1.34,.035)]:
    uv('emissive practical',(x,1.31,z),(r,.045,r*1.2),warm if x<.4 else red,bg)
for i in range(12):
    x=float(rng.uniform(-1.3,1.3));z=float(rng.uniform(1.0,2.4))
    uv('small background highlight',(x,1.66,z),(.017,.017,.017),cream,bg)
# perspective camera: near portrait intended 640x480
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(.10,-1.58,1.56));cam=bpy.context.object;scene.camera=cam;aim(cam,(0,0,1.515));cam.data.lens=55;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=32
eye=Vector((0,-.096,1.595));axis=cam.rotation_euler.to_matrix()@Vector((0,0,-1));focus=(eye-cam.location).dot(axis);cam.data.dof.focus_distance=focus;cam.data.dof.aperture_blades=0
def light(name,loc,power,size,c,target):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=c;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o,target)
light('soft front',(-.52,-.75,2.12),32,.56,(1,.79,.62),(0,0,1.54));light('cool fill',(.55,-.62,1.69),17,.62,(.60,.77,1),(0,0,1.52));light('rim',(.42,.47,1.86),28,.38,(1,.74,.47),(0,0,1.62))
world=bpy.data.worlds.new('studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.23,.25,.28,1);world.node_tree.nodes['Background'].inputs[1].default_value=.28
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=SPP;scene.cycles.use_denoising=False;scene.cycles.max_bounces=6;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=3
scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
vl=bpy.context.view_layer;vl.use_pass_z=True
scene.use_nodes=True;nodes=scene.node_tree.nodes;nodes.clear();rl=nodes.new('CompositorNodeRLayers');comp=nodes.new('CompositorNodeComposite');scene.node_tree.links.new(rl.outputs['Image'],comp.inputs[0])
file=nodes.new('CompositorNodeOutputFile');file.base_path=OUT;file.format.file_format='OPEN_EXR';file.format.color_depth='32';file.format.color_mode='BW';scene.node_tree.links.new(rl.outputs['Depth'],file.inputs[0])
def render(name,ap=None,fg_visible=True,bg_visible=True,transparent=False):
    for o in fg:o.hide_render=not fg_visible
    for o in bg:o.hide_render=not bg_visible
    scene.render.film_transparent=transparent;cam.data.dof.use_dof=ap is not None
    if ap is not None:cam.data.dof.aperture_fstop=ap
    file.mute=ap is not None;file.file_slots[0].path=name+'_depth_'
    s=scene.render.image_settings;s.file_format='OPEN_EXR';s.color_mode='RGBA';s.color_depth='32';scene.render.filepath=os.path.join(OUT,name+'.exr')
    scene.cycles.seed=183;ts=time.monotonic();bpy.ops.render.render(write_still=True)
    s.file_format='PNG';s.color_mode='RGBA';s.color_depth='8';bpy.data.images['Render Result'].save_render(os.path.join(OUT,name+'.png'),scene=scene)
    print('RESULT',name,time.monotonic()-ts,flush=True)
# metadata for camera-axis depth conversion
bpy.context.view_layer.update()
meta={'resolution':[640,480],'lens_mm':55,'sensor_fit':'VERTICAL','sensor_height_mm':32,'vertical_fov_deg':math.degrees(2*math.atan(32/(2*55))),'camera_origin':list(cam.location),'camera_axis':list(axis),'camera_world_matrix':[list(r) for r in cam.matrix_world],'focus_axis_distance_m':focus,'apertures_fstop':[2,1.25],'units':'meters','spp':SPP,'depth':'Cycles Z pass; distance semantics to be validated from known back wall; inf for transparent sky; first hit no alpha averaging','subjects':len(fg),'backdrop_objects':len(bg)}
print('META',json.dumps(meta),flush=True);open(os.path.join(OUT,'metadata.json'),'w').write(json.dumps(meta,indent=2))
# Save actual source scene before render for reproducibility, paths only temporary.
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'portrait.blend'))
render('pinhole')
render('background',fg_visible=False,bg_visible=True,transparent=True)
render('subject',fg_visible=True,bg_visible=False,transparent=True)
render('aperture_moderate',2)
render('aperture_strong',1.25)
