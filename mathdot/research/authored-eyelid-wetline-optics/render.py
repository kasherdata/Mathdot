"""Synthetic neutral eye-region optical swatch. Authored, not anatomical/medical model.
All modes use the same eyeball pigment/coat, eyelid shape and sparse lashes.
"""
import bpy,numpy as np,math,sys
from pathlib import Path
from mathutils import Vector, Matrix
PI=math.pi;R=.0125
def globe_z(x,y):return math.sqrt(max(.000001**2,R*R-x*x-y*y))
def aperture(phi):
 c=math.cos(phi);s=math.sin(phi);x=.0116*c
 y=(.00465 if s>=0 else .00365)*s*(.88+.12*(1-c*c))+.00044*c
 return np.array([x,y])
def inner_z(x,y): return globe_z(x,y)+.00014
def normal2(phi):
 p=aperture(phi+.0001)-aperture(phi-.0001);n=np.array([p[1],-p[0]]);return n/max(np.linalg.norm(n),1e-12)
def patch_at(phi,u):
 p=aperture(phi);outer=np.array([.024*math.cos(phi),.018*math.sin(phi)+.00055*math.cos(phi)])
 q=(1-u)*p+u*outer;x,y=q
 # Orbital sculpting near lid and beyond: inner lip, soft ridge, gentle crease.
 z0=inner_z(*p)
 zouter=.0078+.0017*math.exp(-((y+.004)/.010)**2)+.0009*math.sin(phi)**2
 z=(1-u)*z0+u*zouter
 lift=(.00062 if math.sin(phi)>0 else .00052)*math.exp(-((u-.12)/.10)**2)
 crease=(-.00023 if math.sin(phi)>0 else -.00010)*math.exp(-((u-.34)/.045)**2)
 z+=lift*(1-math.exp(-u/.028))+crease
 if x*x+y*y<R*R:z=max(z,globe_z(x,y)+.00011)
 # tiny pore-scaled geometric ripple, UV material does the rest
 z+=.000015*math.sin(1250*x+318*y)*math.sin(1400*y-102*x)*min(u*6,1)
 return np.array([x,y,z])
def mesh(name,vs,fs,mat,smooth=True):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat)
 for p in me.polygons:p.use_smooth=smooth
 return ob
def lid(mat):
 n=256;m=100;vs=[];fs=[]
 for j in range(m+1):
  for i in range(n):vs.append(tuple(patch_at(2*PI*i/n,j/m)))
 for j in range(m):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n;fs.append((a,a+n,b+n,b))
 ob=mesh('Continuous sculpted eyelid and orbital skin',vs,fs,mat)
 uv=ob.data.uv_layers.new(name='Lid parameter')
 for p in ob.data.polygons:
  for l in p.loop_indices:
   idx=ob.data.loops[l].vertex_index;j,i=divmod(idx,n);a=i/n
   if i==0 and any(v%n==n-1 for v in p.vertices):a=1.
   uv.data[l].uv=(a,j/m)
 return ob
def cylinder_curves(curves,mat):
 vs=[];fs=[];sides=6
 for pts,rr in curves:
  off=len(vs);n=len(pts)
  for j,p in enumerate(pts):
   d=np.array(pts[min(n-1,j+1)])-np.array(pts[max(0,j-1)]);d/=np.linalg.norm(d);a=np.eye(3)[np.argmin(abs(d))];u=np.cross(d,a);u/=np.linalg.norm(u);v=np.cross(d,u)
   for k in range(sides):
    th=2*PI*k/sides;vs.append(tuple(p+rr[j]*(u*math.cos(th)+v*math.sin(th))))
  for j in range(n-1):
   for k in range(sides):
    a=off+j*sides;k2=(k+1)%sides;fs.append((a+k,a+k2,a+sides+k2,a+sides+k))
  fs.append(tuple(off+k for k in range(sides-1,-1,-1)));fs.append(tuple(off+(n-1)*sides+k for k in range(sides)))
 return mesh('Sparse individually curved eyelashes',vs,fs,mat)
def lashes(mat):
 rng=np.random.default_rng(2157);curves=[]
 for upper,N in [(True,55),(False,24)]:
  for i in range(N):
   a=(i+.5)/N;phi=.12+(PI-.24)*a if upper else PI+.14+(PI-.28)*a
   phi+=rng.uniform(-.012,.012)
   n=normal2(phi);root=patch_at(phi,.026);length=rng.uniform(.0031,.0053) if upper else rng.uniform(.00125,.00255)
   length*=.62+.38*math.sin(PI*a)**.5
   # Follow lid outward and forward with progressive curl, conservative sparse lashes.
   tangent=np.array([-n[1],n[0]]);splay=.38*(a-.5)+rng.uniform(-.17,.17)
   radial=(n+tangent*splay);radial/=np.linalg.norm(radial)
   pts=[];rs=[];rad=rng.uniform(.000037,.000058)
   for j in range(10):
    q=j/9;xy=root[:2]+length*radial*(.44*q+.56*q*q)
    zz=root[2]+length*(.62*q-.20*q*q)
    pts.append(np.r_[xy,zz]);rs.append(rad*(1-.94*q)**.7)
   curves.append((pts,rs))
 print('LASHES',len(curves),flush=True);return cylinder_curves(curves,mat)
def wetline(mat,geom=True):
 # Lower lid-to-globe boundary. Same projected authored footprint, dry/painted strip and
 # true closed refractive meniscus. Outer endpoint contacts lid, inner endpoint contacts globe.
 n=160;m=12;vs=[];fs=[]
 for side in [0,1] if geom else [0]:
  for i in range(n+1):
   t=i/n;phi=PI+.15+(PI-.30)*t;p=aperture(phi);nor=normal2(phi)
   taper=.58+.42*math.sin(PI*t)**.7;width=.00048*taper
   outer=patch_at(phi,.022)
   # Skin endpoint toward lower lid outer radial vector, inner endpoint sits just on sclera.
   inward=p-nor*width*.78
   inner=np.r_[inward,globe_z(*inward)+.000025]
   for j in range(m+1):
    q=j/m;xy=(1-q)*outer[:2]+q*inner[:2]
    # Authored rounded wet bridge, bounded on top of supporting approximate surfaces.
    z=(1-q)*outer[2]+q*inner[2]
    g=globe_z(*xy)+.000012
    if geom:
     z=max(g+.000010,z+.000026+.000080*taper*(math.sin(PI*q)**2))
     if side==1:z=min(g-.000045,z-.000065)
    else:z=max(g,z-.000014)
    vs.append((xy[0],xy[1],z))
 count=(n+1)*(m+1)
 for i in range(n):
  for j in range(m):
   a=i*(m+1)+j;b=a+m+1
   face=(a,a+1,b+1,b);fs.append(face)
   if geom:fs.append(tuple(count+k for k in face[::-1]))
 if geom:
  for i in range(n):
   for j in [0,m]:
    a=i*(m+1)+j;b=a+m+1;fs.append((a,b,count+b,count+a) if j==0 else (a,count+a,count+b,b))
  for i in [0,n]:
   for j in range(m):
    a=i*(m+1)+j;fs.append((a,count+a,count+a+1,a+1) if i==0 else (a,a+1,count+a+1,count+a))
 ob=mesh('Lower lid meniscus' if geom else 'Painted wetline support',vs,fs,mat)
 # Recalculate outward normals for the closed water volume.
 if geom:
  import bmesh
  bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(ob.data);bm.free()
 print('WETLINE',geom,len(vs),len(fs),flush=True);return ob
def base_mat(name,color,rough=.45,coat=.035):
 m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough;b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.25;return m
def skin():
 m=base_mat('Neutral synthetic matte skin',(.39,.19,.115),.49,.06);nt=m.node_tree;b=nt.nodes.get('Principled BSDF');b.inputs['Subsurface Weight'].default_value=.10;b.inputs['Subsurface Scale'].default_value=.0012;b.inputs['Subsurface Radius'].default_value=(1,.55,.38)
 def link(a,b):nt.links.new(a,b)
 tc=nt.nodes.new('ShaderNodeTexCoord');p=nt.nodes.new('ShaderNodeVectorMath');p.operation='SCALE';link(tc.outputs['Object'],p.inputs[0]);p.inputs['Scale'].default_value=1000
 def noise(k,d):
  n=nt.nodes.new('ShaderNodeTexNoise');link(p.outputs[0],n.inputs['Vector']);n.inputs['Scale'].default_value=k;n.inputs['Detail'].default_value=d;return n.outputs['Fac']
 a=noise(.50,3);f=noise(9.0,2)
 mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.23,.099,.061,1);mix.inputs[2].default_value=(.40,.205,.143,1);link(a,mix.inputs[0])
 # subtle lid pigmentation from inner parameter; not painted eyelashes or eyeliner
 sep=nt.nodes.new('ShaderNodeSeparateXYZ');link(tc.outputs['UV'],sep.inputs[0]);n=nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';link(sep.outputs['Y'],n.inputs['Value']);n.inputs['From Min'].default_value=.0;n.inputs['From Max'].default_value=.18;n.inputs['To Min'].default_value=.55;n.inputs['To Max'].default_value=0
 p2=nt.nodes.new('ShaderNodeMixRGB');link(n.outputs[0],p2.inputs[0]);link(mix.outputs[0],p2.inputs[1]);p2.inputs[2].default_value=(.33,.109,.087,1);link(p2.outputs[0],b.inputs['Base Color'])
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.27;bump.inputs['Distance'].default_value=.000045;link(f,bump.inputs['Height']);link(bump.outputs['Normal'],b.inputs['Normal'])
 return m
def globe_mat():
 m=base_mat('Ordinary spherical sclera and iris',(.8,.76,.72),.23,.55);nt=m.node_tree;b=nt.nodes.get('Principled BSDF');b.inputs['Coat Roughness'].default_value=.075;b.inputs['IOR'].default_value=1.38
 def link(a,b):nt.links.new(a,b)
 def mathn(op,a,b=None):
  q=nt.nodes.new('ShaderNodeMath');q.operation=op
  for i,v in enumerate([a,b]):
   if v is not None:
    if isinstance(v,(int,float)):q.inputs[i].default_value=v
    else:link(v,q.inputs[i])
  return q.outputs[0]
 def mix(a,b,f):
  n=nt.nodes.new('ShaderNodeMixRGB');link(f,n.inputs[0]);n.blend_type='MIX'
  for i,v in [(1,a),(2,b)]:
   if isinstance(v,tuple):n.inputs[i].default_value=v
   else:link(v,n.inputs[i])
  return n.outputs[0]
 def smooth(a,lo,hi):
  n=nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';link(a,n.inputs['Value']);n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi;return n.outputs[0]
 tc=nt.nodes.new('ShaderNodeTexCoord');p=nt.nodes.new('ShaderNodeVectorMath');p.operation='SCALE';link(tc.outputs['Object'],p.inputs[0]);p.inputs['Scale'].default_value=1000
 xyz=nt.nodes.new('ShaderNodeSeparateXYZ');link(p.outputs[0],xyz.inputs[0]);x,y,z=[xyz.outputs[i] for i in range(3)]
 r=mathn('SQRT',mathn('ADD',mathn('MULTIPLY',x,x),mathn('MULTIPLY',y,y)));a=mathn('ARCTAN2',y,x)
 n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.8;link(p.outputs[0],n.inputs['Vector'])
 streak=mathn('MULTIPLY',.5,mathn('ADD',1,mathn('SINE',mathn('ADD',mathn('MULTIPLY',a,83),mathn('MULTIPLY',n.outputs['Fac'],9)))))
 iris=mix((.026,.011,.004,1),(.15,.063,.018,1),streak)
 iris=mix(iris,(.072,.028,.008,1),smooth(r,4.7,5.7))
 iris=mix(iris,(.018,.011,.006,1),smooth(r,5.0,5.55))
 pupil=mathn('SUBTRACT',1,smooth(r,2.20,2.34));iris=mix(iris,(.0025,.0018,.0015,1),pupil)
 irismask=mathn('MULTIPLY',mathn('SUBTRACT',1,smooth(r,5.5,5.78)),mathn('GREATER_THAN',z,0))
 scl=mix((.68,.56,.50,1),(.89,.83,.76,1),n.outputs['Fac']);link(mix(scl,iris,irismask),b.inputs['Base Color'])
 return m
def water():
 m=bpy.data.materials.new('Clear wetline water IOR1.333');m.use_nodes=True;t=m.node_tree;t.nodes.clear();g=t.nodes.new('ShaderNodeBsdfGlass');g.inputs['IOR'].default_value=1.333;g.inputs['Roughness'].default_value=.026;o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(g.outputs[0],o.inputs['Surface']);return m
def aim(o,t=(0,0,.009)):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def camera_aim(o,t=(0,0,.009)):
 f=(Vector(t)-o.location).normalized();u=Vector((0,1,0));r=f.cross(u).normalized();u=r.cross(f).normalized();o.rotation_euler=Matrix((r,u,-f)).transposed().to_euler()
def light(name,loc,power,size,color):
 d=bpy.data.lights.new(name,'AREA');d.shape='DISK';d.energy=power;d.size=size;d.color=color;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o);return o
def run():
 args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);out.mkdir(exist_ok=True);quick='--quick' in args
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.025;sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=8
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.film_transparent=True;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.32,.35,.42,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.19
 bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=96,radius=R);eye=bpy.context.object;eye.name='Ordinary coated sphere with authored iris';eye.data.materials.append(globe_mat())
 for p in eye.data.polygons:p.use_smooth=True
 ob=lid(skin());lash=lashes(base_mat('Dark brown natural lashes',(.022,.011,.006),.51,.04))
 # Same lower-lid marginal pigment/support; painted control includes water-like clearcoat.
 paintedMat=base_mat('Painted glossy wetline',(.43,.22,.175),.29,1.0);bs=paintedMat.node_tree.nodes.get('Principled BSDF');bs.inputs['Coat IOR'].default_value=1.333;bs.inputs['Coat Roughness'].default_value=.035
 dryMat=base_mat('Matte margin pigment',(.43,.22,.175),.50,.04)
 plate=wetline(dryMat,False);men=wetline(water(),True)
 cd=bpy.data.cameras.new('Neutral eye closeup');cd.type='ORTHO';cd.ortho_scale=.033;cd.clip_start=.001;cd.clip_end=2
 cam=bpy.data.objects.new('Macro eye camera',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
 key=light('Soft window',(-.026,.022,.055),.16,.020,(1,.95,.88));key.data.shape='RECTANGLE';key.data.size=.013;key.data.size_y=.027
 fill=light('Lower strip reflected in wetline',(0.,-.024,.040),.033,.023,(.90,.95,1));fill.data.shape='RECTANGLE';fill.data.size=.022;fill.data.size_y=.006
 rim=light('Grazing window',(.032,.017,.024),.065,.014,(.85,.92,1))
 for view in (['front'] if quick else ['front','oblique','grazing']):
  if view=='front':cam.location=(.003,.002,.085);key.location=(-.026,.022,.055);key.data.energy=.066;fill.data.energy=.020;rim.data.energy=.020
  elif view=='oblique':cam.location=(.041,.005,.070);key.location=(-.018,.026,.048);key.data.energy=.072;fill.data.energy=.025;rim.data.energy=.030
  else:cam.location=(-.053,-.010,.057);key.location=(.026,.018,.026);key.data.energy=.045;fill.data.energy=.025;rim.data.energy=.050
  camera_aim(cam);aim(key)
  for mode in ['dry','painted','meniscus']:
   plate.hide_render=False;plate.data.materials[0]=paintedMat if mode=='painted' else dryMat;men.hide_render=mode!='meniscus'
   res=256 if quick else 320;sc.cycles.samples=48 if quick else 128;sc.cycles.seed=1129;sc.render.resolution_x=res;sc.render.resolution_y=res;sc.render.filepath=str(out/(view+'_'+mode+'.png'))
   bpy.ops.render.render(write_still=True);print('RENDERED',view,mode,flush=True)
  if view=='front' and not quick:
   sc.cycles.seed=2217;sc.render.filepath=str(out/'front_meniscus_repeat.png');bpy.ops.render.render(write_still=True);print('RENDERED front meniscus_repeat',flush=True)
if __name__=='__main__':run()
