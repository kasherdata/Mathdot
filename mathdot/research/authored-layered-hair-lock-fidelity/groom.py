# Blender 4.3.2 CPU Cycles, entirely original neutral mannequin and procedural author groom.
import bpy, math, numpy as np, os,sys,json
from mathutils import Vector
from pathlib import Path
P=math.pi;TAU=2*P
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT=Path(args[0] if args else '/tmp/hair-quality');OUT.mkdir(parents=True,exist_ok=True)
MODES=args[1].split(',') if len(args)>1 else ['molded','cards','curves48','reference']
SAMPLES=int(args[2])if len(args)>2 else 32
RES=int(args[3])if len(args)>3 else 384
VIEWS=[int(x)for x in args[4].split(',')]if len(args)>4 else [0,1]
LIGHTS=[int(x)for x in args[5].split(',')]if len(args)>5 else [0,1]
DENSITY=int(args[6])if len(args)>6 else 128
ROOTED=int(args[7])if len(args)>7 else 0
STUDIO=int(args[8])if len(args)>8 else 0
MASK=int(args[9])if len(args)>9 else 0
SEED=int(args[10])if len(args)>10 else 1742
CLEAR=int(args[11])if len(args)>11 else 0
RNG=np.random.default_rng(82391)
HEAD=np.array([.086,.080,.105]);Z0=.205
def unit(x):
 return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-20)
def ss(x):return np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def interp(a,t):
 x=np.clip(t,0,1)*(len(a)-1);j=np.minimum(x.astype(int),len(a)-2);f=x-j
 return a[j]*(1-f[:,None])+a[j+1]*f[:,None]
def make_guide(side,j,rows=9):
 y=-.047+(.094*j/(rows-1));phase=(j*1.81+(.5 if side<0 else 0))
 t=np.linspace(0,1,241);a=np.minimum(t/.43,1);th=.055+1.61*ss(a)**.78
 # scalp-following part, offset outward by a varying radius so root starts near scalp.
 s0=np.sqrt(max(.1,1-(y/HEAD[1])**2))
 scalp=np.stack([side*HEAD[0]*s0*np.sin(th),np.full_like(t,y),Z0+HEAD[2]*s0*np.cos(th)],-1)
 N=unit((scalp-np.array([0,0,Z0]))/(HEAD**2))
 center=scalp+N*(.0045+.007*ss(a))[:,None]
 start=center[np.searchsorted(t,.43)]
 s=np.maximum(0,(t-.43)/.57);fade=ss(s/.18)
 turn=TAU*(1.45+.55*(.5+.5*np.sin(j*2.4)))*s+phase
 curl=.012+.004*np.sin(j*1.13)
 tail=np.stack([start[0]+side*(.017*(1-np.exp(-7*s)))+curl*fade*np.sin(turn),start[1]+curl*fade*np.cos(turn),start[2]-(.171+.034*np.sin(j*1.7))*s],-1)
 center[t>.43]=tail[t>.43]
 T=unit(np.gradient(center,axis=0))
 A=np.empty_like(T);A[0]=unit(np.cross(T[0],[0,1,0]) if abs(T[0,1])<.95 else np.cross(T[0],[1,0,0]))
 for i in range(1,len(T)):
  v=A[i-1]-T[i]*np.dot(A[i-1],T[i])
  if np.linalg.norm(v)<1e-9:v=np.cross(T[i],[0,1,0])
  A[i]=unit(v)
 B=np.cross(T,A);radius=.0048+.0052*ss(t/.35);radius*=1-.76*ss((t-.80)/.20)
 twist=TAU*(.9*t+.12*np.sin(TAU*t))
 return dict(center=center,A=A,B=B,T=T,radius=radius,t=t,twist=twist,side=side,j=j)
def frame(g,t):
 C=interp(g['center'],t);A=unit(interp(g['A'],t));T=unit(interp(g['T'],t));A=unit(A-T*np.sum(A*T,axis=1,keepdims=True));B=np.cross(T,A)
 r=np.interp(t,g['t'],g['radius']);tw=np.interp(t,g['t'],g['twist'])
 return C,A,B,r,tw
GUIDES=[make_guide(s,j)for s in [-1,1]for j in range(9)]
NHAIR=DENSITY
for g in GUIDES:
 # deterministic low-discrepancy disk distribution; varying fiber length, taper and loose outer strands.
 j=np.arange(NHAIR);g['angle']=j*2.399963229728653+RNG.uniform(-.12,.12,NHAIR)
 g['amount']=np.sqrt((j+.5)/NHAIR)
 g['ends']=.82+.18*RNG.random(NHAIR)
 g['phase']=RNG.uniform(0,TAU,NHAIR)
 g['radius_scale']=.8+.4*RNG.random(NHAIR)
 g['tone']=.72+.56*RNG.random(NHAIR)
 g['loose']=np.where(j>NHAIR-9,.22+.16*RNG.random(NHAIR),0.)
def strand(g,i,t):
 C,A,B,r,tw=frame(g,t);theta=g['angle'][i]+tw+.12*np.sin(TAU*(3.1*t)+g['phase'][i])
 amp=r*(g['amount'][i]+g['loose'][i]*ss(t/.4));amp+=.00042*np.sin(TAU*(5*t)+g['phase'][i])*ss(t/.12)
 q=C+A*(amp*np.cos(theta))[:,None]+B*(amp*np.sin(theta))[:,None]
 rad=.00013*(128/NHAIR)*g['radius_scale'][i]*(1-.72*ss((t/g['ends'][i]-.80)/.20))
 if ROOTED:
  a=np.array([0.]);C0,A0,B0,r0,tw0=frame(g,a);th0=g['angle'][i]+tw0+.12*np.sin(g['phase'][i]);q0=(C0+A0*(r0*g['amount'][i]*np.cos(th0))[:,None]+B0*(r0*g['amount'][i]*np.sin(th0))[:,None])[0]
  rel=q0-np.array([0,0,Z0]);anchor=np.array([0,0,Z0])+rel/np.linalg.norm(rel/HEAD)
  anchor-=unit(rel/HEAD**2)*.00018
  q+=(anchor-q0)[None,:]*(1-ss(t/.075))[:,None]
 if CLEAR:
  rel=q-np.array([0,0,Z0]);level=np.linalg.norm(rel/HEAD,axis=1);length=np.linalg.norm(rel,axis=1)
  target=1+(rad+.0004)/min(HEAD);x=length*(target/level-1);eps=.00005
  corr=np.where(x<=-eps,0,np.where(x>=eps,x,(x+eps)**2/(4*eps)))*ss(t/.075)
  q+=unit(rel)*corr[:,None]
 return q,rad
def clear():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for m in list(bpy.data.materials):
  if m.users==0:bpy.data.materials.remove(m)
def principled(name,color,rough=.5):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes.get('Principled BSDF')
 n.inputs['Base Color'].default_value=(*color,1);n.inputs['Roughness'].default_value=rough
 return m,n
def hairmat():
 m=bpy.data.materials.new('Author auburn native round hair');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 n=nt.nodes.new('ShaderNodeBsdfHairPrincipled');n.parametrization='MELANIN'
 n.inputs['Melanin'].default_value=.85 if STUDIO==2 else .69;n.inputs['Melanin Redness'].default_value=.18 if STUDIO==2 else .45
 n.inputs['Roughness'].default_value=.36 if STUDIO==2 else .29;n.inputs['Radial Roughness'].default_value=.42 if STUDIO==2 else .36;n.inputs['Random Color'].default_value=.12 if STUDIO==2 else .24;n.inputs['Random Roughness'].default_value=.08
 # Actual per-curve random input for native hair primitive.
 info=nt.nodes.new('ShaderNodeHairInfo');nt.links.new(info.outputs['Random'],n.inputs['Random'])
 o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(n.outputs[0],o.inputs['Surface'])
 return m
def mannequin():
 m,_=principled('Neutral matte mannequin',(.36,.32,.28),.72)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=128 if ROOTED else 64,ring_count=64 if ROOTED else 32,radius=1,location=(0,0,Z0));o=bpy.context.object;o.name='Neutral head form';o.scale=HEAD; o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.047,depth=.09,location=(0,0,.093));o=bpy.context.object;o.name='Swatch support';o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=1,location=(0,0,.045));o=bpy.context.object;o.name='Neutral shoulder form';o.scale=(.105,.065,.034);o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return m
def setup():
 clear();mannequin();sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SAMPLES
 sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False;sc.cycles.seed=SEED
 sc.cycles.max_bounces=7;sc.cycles.transparent_max_bounces=24;sc.cycles.glossy_bounces=4;sc.cycles.diffuse_bounces=3
 sc.render.resolution_x=RES;sc.render.resolution_y=RES;sc.render.resolution_percentage=100
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=bool(MASK)
 sc.render.threads_mode='FIXED';sc.render.threads=4
 w=bpy.data.worlds.new('Neutral studio') if not sc.world else sc.world;sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.095,.105,.12,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.12 if STUDIO==2 else (-.30 if STUDIO else 0);sc.view_settings.gamma=1
 cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam
 def area(name,power,size,color):
  a=bpy.data.lights.new(name,'AREA');a.energy=power;a.shape='DISK';a.size=size;a.color=color;o=bpy.data.objects.new(name,a);sc.collection.objects.link(o);return o
 return cam,[area('Key',14 if STUDIO==2 else (22 if STUDIO else 35),.32 if STUDIO==2 else .20,(1,.91,.81) if STUDIO==2 else (1,.82,.65)),area('Rim',7 if STUDIO==2 else (14 if STUDIO else 28),.28 if STUDIO==2 else .16,(.84,.91,1) if STUDIO==2 else (.67,.8,1)),area('Fill',5 if STUDIO==2 else (7 if STUDIO else 12),.32 if STUDIO==2 else .25,(.9,.95,1))]
def look(o,pos,target):
 o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def camera_light(cam,lights,view,light):
 eye=[(.075,-.62,.233),(.30,-.43,.251),(.30,-.34,.185),(.14,-.40,.48)][view]
 aim=[(0,0,.175),(.052,-.005,.185),(.100,-.01,.135),(0,0,.27)][view]
 cam.data.lens=[60,64,78,76][view];look(cam,eye,aim)
 key=[(-.31,-.35,.44),(.30,-.34,.40)][light]
 look(lights[0],key,(0,0,.20));look(lights[1],(.23,.22,.39),(0,0,.19));look(lights[2],(.22,-.25,.09),(0,0,.17))
def curves(dense=True,matched=False):
 ids=list(range(NHAIR))if dense else list(np.linspace(0,NHAIR-1,48,dtype=int))
 p=[];rad=[];sizes=[]
 for g in GUIDES:
  for i in ids:
   t=np.linspace(0,g['ends'][i],81);q,r=strand(g,i,t)
   p.append(q);rad.append(r*(1 if dense else (NHAIR/48 if matched else 1.9*NHAIR/128)));sizes.append(len(t))
 co=bpy.data.hair_curves.new('Original author native hair curves');co.add_curves(sizes)
 arr=np.concatenate(p).astype(np.float32);rr=np.concatenate(rad).astype(np.float32)
 co.attributes['position'].data.foreach_set('vector',arr.ravel())
 a=co.attributes.get('radius')or co.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',rr)
 # Explicit polyline curve primitive; no inferred interpolation geometry or source private assets.
 o=bpy.data.objects.new('Dense native groom' if dense else '48-fiber production curve groom',co);bpy.context.scene.collection.objects.link(o);co.materials.append(hairmat())
 if CLEAR:
  bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.curves.select_all(action='SELECT');bpy.ops.curves.curve_type_set(type='POLY');bpy.ops.object.mode_set(mode='OBJECT')
  typ=co.attributes['curve_type'];assert len(typ.data)==len(sizes) and all(x.value==1 for x in typ.data)
 assert len(co.points)==len(arr) and len(co.curves)==len(sizes)
 xyz=np.empty_like(arr);r2=np.empty_like(rr);co.attributes['position'].data.foreach_get('vector',xyz.ravel());co.attributes['radius'].data.foreach_get('value',r2)
 assert np.array_equal(arr,xyz) and np.array_equal(rr,r2)
 return dict(readback_exact=True,polyline_verified=bool(CLEAR),curves=len(sizes),points=len(arr),segments=int(sum(x-1 for x in sizes)),radius_m_min=float(rr.min()),radius_m_max=float(rr.max()),native_type=o.type)
def meshobj(name,verts,faces,uvs,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(mat)
 uv=me.uv_layers.new(name='AuthorUV')
 for po,values in zip(me.polygons,uvs):
  po.use_smooth=True
  for li,v in zip(po.loop_indices,values):uv.data[li].uv=v
 return o
def molded():
 m,n=principled('Strong molded hair texture',(.018,.007,.0035)if STUDIO==2 else(.050,.014,.006),.40 if STUDIO==2 else .35);n.inputs['Anisotropic'].default_value=.6;n.inputs['Specular IOR Level'].default_value=.4
 nt=m.node_tree;uv=nt.nodes.new('ShaderNodeTexCoord');wave=nt.nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='X';wave.inputs['Scale'].default_value=90;wave.inputs['Distortion'].default_value=.25
 nt.links.new(uv.outputs['UV'],wave.inputs['Vector']);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.32;b.inputs['Distance'].default_value=.00015;nt.links.new(wave.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],n.inputs['Normal'])
 total=0
 for l,g in enumerate(GUIDES):
  nseg=36;R=12;t=np.linspace(0,1,nseg+1);C,A,B,r,tw=frame(g,t);verts=[];faces=[];uvs=[]
  for i in range(nseg+1):
   for j in range(R):
    a=TAU*j/R+tw[i];verts.append(C[i]+r[i]*(A[i]*np.cos(a)+B[i]*np.sin(a)))
  for i in range(nseg):
   for j in range(R):
    a=i*R+j;b=i*R+(j+1)%R;c=(i+1)*R+(j+1)%R;d=(i+1)*R+j
    faces.append((a,b,c,d));uvs.append([(j/R,i/nseg),((j+1)/R,i/nseg),((j+1)/R,(i+1)/nseg),(j/R,(i+1)/nseg)])
  meshobj('Molded guide '+str(l),verts,faces,uvs,m);total+=len(faces)*2
 return dict(triangles=total,locks=len(GUIDES))
def cards():
 # Same authored strands baked into three crossed transported ribbon planes/lock.
 # Each source fiber assigned to exactly one nearest plane, not duplicated across all cards.
 K=3;TW=256;TH=160;pad=2;cols=9;rows=math.ceil(len(GUIDES)*K/cols);AW=cols*(TW+pad*2);AH=rows*(TH+pad*2)
 atlas=np.zeros((AH,AW,4),np.float32);verts=[];faces=[];uvs=[];trows=(np.arange(TH)+.5)/TH
 for l,g in enumerate(GUIDES):
  angles=np.arange(K)*P/K
  assignment=np.argmin(np.abs(np.sin(g['angle'][:,None]-angles[None,:])),axis=1)
  C,A,B,r,tw=frame(g,trows);half=r*1.43+.0017
  for k,alpha in enumerate(angles):
   C,A,B,r,tw=frame(g,trows);half=r*1.43+.0017
   idx=l*K+k;ox=(idx%cols)*(TW+2*pad)+pad;oy=(idx//cols)*(TH+2*pad)+pad
   axis=A*np.cos(alpha+tw)[:,None]+B*np.sin(alpha+tw)[:,None]
   spans=np.zeros((TH,TW),np.float32);tone=np.zeros_like(spans)
   cell=(np.arange(TW)+.5)/TW
   for i in np.where(assignment==k)[0]:
    q,rad=strand(g,int(i),trows);xx=np.sum((q-C)*axis,axis=-1)/(2*half)+.5
    a=xx-rad/(2*half);b=xx+rad/(2*half);cov=np.maximum(0.,np.minimum(b[:,None],cell[None,:]+.5/TW)-np.maximum(a[:,None],cell[None,:]-.5/TW))*TW
    cov[trows>g['ends'][i]]=0
    # Approximate union of projected individual fiber coverages in this strip.
    tone+=cov*g['tone'][i];spans+=cov
   z=atlas[oy:oy+TH,ox:ox+TW];mass=np.maximum(spans,1e-8);fac=np.where(spans>0,tone/mass,1.)
   z[:,:,:3]=np.array([.018,.007,.0035]if STUDIO==2 else[.052,.014,.006],np.float32)[None,None,:]*fac[:,:,None];z[:,:,3]=np.minimum(spans,1)
   # Accurate author guide transport retained in geometry; alpha source baked at finer texture resolution.
   t=np.linspace(0,1,81);C,A,B,r,tw=frame(g,t);half=r*1.43+.0017;axis=A*np.cos(alpha+tw)[:,None]+B*np.sin(alpha+tw)[:,None]
   base=len(verts)
   for j in range(len(t)):verts.extend([C[j]-axis[j]*half[j],C[j]+axis[j]*half[j]])
   def uv(u,v):return ((ox+.5+u*(TW-1))/AW,(oy+.5+v*(TH-1))/AH)
   for j in range(len(t)-1):
    faces.append((base+2*j,base+2*j+1,base+2*j+3,base+2*j+2));uvs.append([uv(0,t[j]),uv(1,t[j]),uv(1,t[j+1]),uv(0,t[j+1])])
 im=bpy.data.images.new('Authored groom projected coverage atlas',width=AW,height=AH,alpha=True,float_buffer=True);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(atlas.ravel());im.update()
 m,n=principled('Strong ordinary alpha hair cards',(.018,.007,.0035)if STUDIO==2 else(.052,.014,.006),.40 if STUDIO==2 else .34)
 n.inputs['Anisotropic'].default_value=.7;n.inputs['Specular IOR Level'].default_value=.45;n.inputs['Sheen Weight'].default_value=.18
 nt=m.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Linear';tex.extension='EXTEND';nt.links.new(tex.outputs['Color'],n.inputs['Base Color']);nt.links.new(tex.outputs['Alpha'],n.inputs['Alpha'])
 tangent=nt.nodes.new('ShaderNodeTangent');tangent.direction_type='UV_MAP';tangent.uv_map='AuthorUV';geo=nt.nodes.new('ShaderNodeNewGeometry');cross=nt.nodes.new('ShaderNodeVectorMath');cross.operation='CROSS_PRODUCT';nt.links.new(geo.outputs['Normal'],cross.inputs[0]);nt.links.new(tangent.outputs[0],cross.inputs[1]);nt.links.new(cross.outputs[0],n.inputs['Tangent'])
 meshobj('Author projected hair cards',verts,faces,uvs,m)
 return dict(triangles=len(faces)*2,cards=len(GUIDES)*K,atlas_width=AW,atlas_height=AH,atlas_rgba8_proxy=AW*AH*4)
def geometry_audit():
 roots=[];interior=0;n=0;near=0;min_distance=1.;segment_fail=0;segment_count=0;segment_min=1.
 for g in GUIDES:
  for i in range(NHAIR):
   t=np.linspace(0,g['ends'][i],81);p,r=strand(g,i,t);p=p.astype(np.float32).astype(float);r=r.astype(np.float32).astype(float);q=p-np.array([0,0,Z0]);scale=np.linalg.norm(q/HEAD,axis=1)
   dist=np.linalg.norm(q,axis=1)*(1-1/scale);roots.append(dist[0]);q=dist[t>=.08];interior+=int(np.count_nonzero(q<0));near+=int(np.count_nonzero(q<-.0005));n+=len(q);min_distance=min(min_distance,float(q.min()))
   A=(p[:-1]-np.array([0,0,Z0]))/HEAD;B=(p[1:]-np.array([0,0,Z0]))/HEAD;d=B-A
   t0=np.clip(-np.sum(A*d,axis=1)/np.maximum(np.sum(d*d,axis=1),1e-30),0,1)
   lev=np.linalg.norm(A+d*t0[:,None],axis=1);lb=min(HEAD)*(lev-1)-np.maximum(r[:-1],r[1:]);ok=t[:-1]>=.08
   segment_fail+=int(np.count_nonzero(lb[ok]<0));segment_count+=int(ok.sum());segment_min=min(segment_min,float(lb[ok].min()))
 print(json.dumps(dict(audit='root_contact_analytic_ellipsoid',density=NHAIR,rooted=ROOTED,roots=len(roots),root_floating=int(np.count_nonzero(np.array(roots)>0)),root_signed_min_m=float(min(roots)),root_signed_max_m=float(max(roots)),root_after_emergence_points=n,after_emergence_inside=interior,after_emergence_inside_gt_half_mm=near,min_after_emergence_m=min_distance,clear=CLEAR,polyline_segment_count=segment_count,polyline_clearance_fail=segment_fail,min_fiber_clearance_lower_m=segment_min)),flush=True)
def make_mask_materials():
 # Hair-only actual Cycles coverage: silhouette/part mask; neutral scalp is a holdout,
 # cards keep their own alpha texture and transparent rays; native fibers remain actual curves.
 for o in bpy.context.scene.objects:
  if o.type not in ['MESH','CURVES']:continue
  for m in list(o.data.materials):
   nt=m.node_tree; tex=next((n for n in nt.nodes if n.bl_idname=='ShaderNodeTexImage'),None)
   is_head=o.name.startswith('Neutral') or o.name.startswith('Swatch support')
   if is_head:
    nt.nodes.clear();a=nt.nodes.new('ShaderNodeHoldout');b=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(a.outputs[0],b.inputs['Surface'])
   elif tex is not None:
    for n in list(nt.nodes):
     if n!=tex:nt.nodes.remove(n)
    a=nt.nodes.new('ShaderNodeEmission');a.inputs[0].default_value=(1,1,1,1);a.inputs[1].default_value=1
    tr=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader');out=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tex.outputs['Alpha'],mix.inputs[0]);nt.links.new(tr.outputs[0],mix.inputs[1]);nt.links.new(a.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
   else:
    nt.nodes.clear();a=nt.nodes.new('ShaderNodeEmission');a.inputs[0].default_value=(1,1,1,1);out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(a.outputs[0],out.inputs['Surface'])
if MODES==['audit']:
 geometry_audit();sys.exit(0)
if MODES==['validate-native']:
 setup();print(json.dumps(dict(native_readback=curves(True))),flush=True);sys.exit(0)
for mode in MODES:
 cam,lights=setup();data=curves(mode=='reference',mode=='matched48')if mode in ['curves48','reference','matched48'] else molded()if mode=='molded' else cards()
 print(json.dumps(dict(mode=mode,**data)),flush=True)
 if MASK:make_mask_materials()
 for view in VIEWS:
  for light in LIGHTS:
   camera_light(cam,lights,view,light);sc=bpy.context.scene;sc.render.filepath=str(OUT/f'{mode}.v{view}.l{light}.png')
   bpy.ops.render.render(write_still=True)
   print('DONE',mode,view,light,flush=True)
