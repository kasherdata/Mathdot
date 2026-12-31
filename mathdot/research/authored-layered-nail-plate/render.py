"""Neutral synthetic fingertip and nail-plate material reference.
Authored proportions/optical values, not anatomical or medical measurement.
"""
import bpy,numpy as np,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
PI=math.pi;RX=.0073;RZ=.0056;YA=-.007;YB=.0151;CONTACT=.0094
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def body_radius(y):
 if y>.0085:return max(.00005,math.sqrt(max(0,1-((y-.0085)/.0057)**2)))
 if y<-.024:return max(.00005,math.sqrt(max(0,1-((y+.024)/.003)**2)))
 return 1.
def shape_uv(u,v):
 t=u;y=YA+(YB-YA)*t
 # rounded cuticle base and gently tapered free edge corners
 w=.00605*(.62+.38*smooth(t/.19))*(1-.19*smooth((t-.86)/.14))
 x=v*w
 y-=.00125*v*v*smooth((t-.80)/.20)
 y+=.00165*v*v*(1-smooth(t/.20))
 # gently curved nail plate underside, tangent to body dorsal cross-section along attached part
 b=RZ*math.sqrt(max(.10,1-(x/RX)**2))+.000035
 b+=.00013*math.sin(PI*t)-.00056*smooth((y-CONTACT)/.006)
 thick=.00036+.00012*smooth(t)+.000055*(1-v*v)
 return np.array([x,y,b]),thick
def mesh(n,vs,fs,mat,smooth=True):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat)
 for p in me.polygons:p.use_smooth=smooth
 return ob
def body(mat):
 N=160;M=96;ys=np.linspace(-.027,.0142,N);vs=[];fs=[]
 for j,y in enumerate(ys):
  f=body_radius(y)
  for k in range(M):
   a=2*PI*k/M;x=RX*f*math.cos(a);z=RZ*f*math.sin(a)
   # Neutral padded fingertip and minor dorsal crease geometry.
   z+=.00012*math.sin(2*PI*(y+.01)/.005)*math.exp(-((y+.013)/.008)**2)*max(0,math.sin(a))**8
   vs.append((x,y,z))
 for j in range(N-1):
  for i in range(M):
   a=j*M+i;b=j*M+(i+1)%M;fs.append((a,b,b+M,a+M))
 ca=len(vs);vs.append((0,ys[0],0));cb=len(vs);vs.append((0,ys[-1],0))
 for i in range(M):fs.append((ca,(i+1)%M,i));fs.append((cb,(N-1)*M+i,(N-1)*M+(i+1)%M))
 ob=mesh('Neutral synthetic fingertip',vs,fs,mat)
 import bmesh
 bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(ob.data);bm.free()
 return ob
def nail(mat,N=100,M=64,bed=False):
 vs=[];fs=[]
 if bed:
  # Separate pigmented base up to contact line. Slightly below underside.
  tm=(CONTACT-YA)/(YB-YA);side_list=[0]
 else:tm=1.;side_list=[0,1]
 for side in side_list:
  for i in range(N+1):
   t=tm*i/N
   for j in range(M+1):
    v=2*j/M-1;p,h=shape_uv(t,v)
    if bed:p[2]-=.000012
    elif side==0:p[2]+=h
    vs.append(tuple(p))
 C=(N+1)*(M+1)
 for i in range(N):
  for j in range(M):
   a=i*(M+1)+j;b=a+M+1;fs.append((a,a+1,b+1,b))
   if not bed:fs.append((C+b,C+b+1,C+a+1,C+a))
 if not bed:
  for i in range(N):
   for j in [0,M]:
    a=i*(M+1)+j;b=a+M+1;fs.append((a,b,C+b,C+a) if j==0 else (a,C+a,C+b,b))
  for i in [0,N]:
   for j in range(M):
    a=i*(M+1)+j;fs.append((a,C+a,C+a+1,a+1) if i==0 else (a,a+1,C+a+1,C+a))
 ob=mesh('Pigmented nail bed' if bed else 'Closed curved nail plate',vs,fs,mat)
 if not bed:
  import bmesh
  bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(ob.data);bm.free()
 # UV stable from longitudinal/cross-section coordinates, including correct same pattern on physical slab and paint.
 uv=ob.data.uv_layers.new(name='Nail parameter')
 for f in ob.data.polygons:
  for l in f.loop_indices:
   idx=ob.data.loops[l].vertex_index%C;i,j=divmod(idx,M+1);uv.data[l].uv=(j/M,tm*i/N)
 print('GEOMETRY',ob.name,len(vs),'vertices',len(fs),'faces',flush=True)
 return ob
def cuticle(mat):
 # Small neutral skin lip following basal and lateral boundaries, not a second nail.
 pts=[]
 for v in np.linspace(-1,1,44):p,h=shape_uv(0,v);pts.append(np.r_[p[:2],p[2]+.00028])
 for t in np.linspace(.015,.82,58):p,h=shape_uv(t,1.0);pts.append(np.r_[p[:2],p[2]+.00024])
 # separate tube for opposite edge
 curves=[pts]
 pts=[]
 for t in np.linspace(.0,.82,58):p,h=shape_uv(t,-1.0);pts.append(np.r_[p[:2],p[2]+.00024])
 curves.append(pts);vs=[];fs=[];K=8
 for pts in curves:
  off=len(vs);N=len(pts)
  for j,p in enumerate(pts):
   tangent=np.array(pts[min(N-1,j+1)])-np.array(pts[max(0,j-1)]);tangent/=np.linalg.norm(tangent);u=np.cross(tangent,[0,0,1]);u/=max(np.linalg.norm(u),1e-12);v=np.cross(tangent,u);r=.00024*(.55+.45*math.sin(PI*j/(N-1))**.5)
   for i in range(K):
    a=2*PI*i/K;vs.append(tuple(p+r*(u*math.cos(a)+v*math.sin(a))))
  for j in range(N-1):
   for i in range(K):
    a=off+j*K;k=(i+1)%K;fs.append((a+i,a+k,a+K+k,a+K+i))
 return mesh('Subtle authored skin fold at nail boundary',vs,fs,mat)
def material(mode):
 m=bpy.data.materials.new(mode);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 def link(a,b):nt.links.new(a,b)
 def mathn(op,a,b=None):
  n=nt.nodes.new('ShaderNodeMath');n.operation=op
  for i,v in enumerate([a,b]):
   if v is not None:
    if isinstance(v,(int,float)):n.inputs[i].default_value=v
    else:link(v,n.inputs[i])
  return n.outputs[0]
 def mix(a,b,f):
  p=nt.nodes.new('ShaderNodeMixRGB');link(f,p.inputs[0])
  for i,v in [(1,a),(2,b)]:
   if isinstance(v,tuple):p.inputs[i].default_value=v
   else:link(v,p.inputs[i])
  return p.outputs[0]
 def smoothn(a,lo,hi):
  n=nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';link(a,n.inputs['Value']);n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi;return n.outputs[0]
 tc=nt.nodes.new('ShaderNodeTexCoord')
 p=nt.nodes.new('ShaderNodeVectorMath');p.operation='SCALE';link(tc.outputs['Object'],p.inputs[0]);p.inputs['Scale'].default_value=1000
 xyz=nt.nodes.new('ShaderNodeSeparateXYZ');link(p.outputs[0],xyz.inputs[0]);x,y,z=[xyz.outputs[i] for i in range(3)]
 uv=nt.nodes.new('ShaderNodeSeparateXYZ');link(tc.outputs['UV'],uv.inputs[0]);t=uv.outputs['Y'];v=uv.outputs['X']
 def noise(scale,detail):
  n=nt.nodes.new('ShaderNodeTexNoise');link(p.outputs[0],n.inputs['Vector']);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;return n.outputs['Fac']
 coarse=noise(.45,3.);fine=noise(10.,2.)
 out=nt.nodes.new('ShaderNodeOutputMaterial')
 if mode=='skin':
  bs=nt.nodes.new('ShaderNodeBsdfPrincipled');col=mix((.29,.125,.077,1),(.48,.25,.17,1),coarse);link(col,bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.48;bs.inputs['Subsurface Weight'].default_value=.10;bs.inputs['Subsurface Scale'].default_value=.0015;bs.inputs['Subsurface Radius'].default_value=(1,.52,.38)
  bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.27;bump.inputs['Distance'].default_value=.000047;link(fine,bump.inputs['Height']);link(bump.outputs['Normal'],bs.inputs['Normal']);link(bs.outputs[0],out.inputs['Surface']);return m
 # Authored longitudinal striation pigment, pale lunula-like base, milky free edge.
 stria=mathn('MULTIPLY',.5,mathn('ADD',1,mathn('SINE',mathn('ADD',mathn('MULTIPLY',x,11.5),mathn('MULTIPLY',coarse,2.0)))))
 pigment=mix((.39,.16,.145,1),(.61,.31,.27,1),coarse)
 pigment=mix(pigment,(.55,.26,.22,1),mathn('MULTIPLY',stria,.15))
 basewhite=mathn('MULTIPLY',.20,mathn('SUBTRACT',1,smoothn(t,.08,.20)))
 pigment=mix(pigment,(.72,.64,.56,1),basewhite)
 # Base and opaque-paint share authored pigment. Simpler opaque paint has matched pale free edge.
 edge=smoothn(t,.72,.81)
 nailcolor=mix(pigment,(.75,.72,.62,1),edge)
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.30;bump.inputs['Distance'].default_value=.000026;link(stria,bump.inputs['Height'])
 if mode=='bed':
  bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(pigment,bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.64;bs.inputs['Subsurface Weight'].default_value=.08;bs.inputs['Subsurface Scale'].default_value=.0006;link(bs.outputs[0],out.inputs['Surface']);return m
 if mode in ['opaque','coat']:
  bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(nailcolor,bs.inputs['Base Color']);link(bump.outputs['Normal'],bs.inputs['Normal']);bs.inputs['IOR'].default_value=1.50;bs.inputs['Roughness'].default_value=.28;bs.inputs['Subsurface Weight'].default_value=.05 if mode=='opaque' else .12;bs.inputs['Subsurface Scale'].default_value=.00045
  if mode=='coat':
   bs.inputs['Coat Weight'].default_value=.70;bs.inputs['Coat Roughness'].default_value=.105;bs.inputs['Coat IOR'].default_value=1.50;link(bump.outputs['Normal'],bs.inputs['Coat Normal'])
  link(bs.outputs[0],out.inputs['Surface']);return m
 # Geometric curved dielectric plate above same pigmented base. Authored, not measured.
 glass=nt.nodes.new('ShaderNodeBsdfGlass');glass.inputs['IOR'].default_value=1.50;glass.inputs['Roughness'].default_value=.12;glass.inputs['Color'].default_value=(.99,.97,.94,1);link(bump.outputs['Normal'],glass.inputs['Normal'])
 diffuse=nt.nodes.new('ShaderNodeBsdfDiffuse');diffuse.inputs['Color'].default_value=(.75,.66,.55,1);diffuse.inputs['Roughness'].default_value=.3;link(bump.outputs['Normal'],diffuse.inputs['Normal'])
 mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.06
 if mode=='thin_layer':link(mathn('ADD',.055,mathn('MULTIPLY',.38,edge)),mx.inputs[0])
 link(glass.outputs[0],mx.inputs[1]);link(diffuse.outputs[0],mx.inputs[2]);link(mx.outputs[0],out.inputs['Surface'])
 sc=nt.nodes.new('ShaderNodeVolumeScatter');sc.inputs['Color'].default_value=(.96,.93,.86,1);sc.inputs['Anisotropy'].default_value=.10;link(mathn('ADD',420.,mathn('MULTIPLY',1150.,edge)),sc.inputs['Density'])
 ab=nt.nodes.new('ShaderNodeVolumeAbsorption');ab.inputs['Color'].default_value=(.93,.80,.68,1);ab.inputs['Density'].default_value=120.
 A=nt.nodes.new('ShaderNodeAddShader');link(sc.outputs[0],A.inputs[0]);link(ab.outputs[0],A.inputs[1]);link(ab.outputs[0] if mode=='thin_layer' else A.outputs[0],out.inputs['Volume'])
 return m
def aim(o,t=(0,.003,.003)):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def cam_aim(o,t=(0,.003,.003)):
 f=(Vector(t)-o.location).normalized();u=Vector((0,1,0));r=f.cross(u).normalized();u=r.cross(f).normalized();o.rotation_euler=Matrix((r,u,-f)).transposed().to_euler()
def light(n,loc,e,size,c):
 d=bpy.data.lights.new(n,'AREA');d.shape='DISK';d.energy=e;d.size=size;d.color=c;o=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o);return o
def run():
 args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);out.mkdir(exist_ok=True);quick='--quick' in args
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.024;sc.cycles.max_bounces=16;sc.cycles.transmission_bounces=10;sc.cycles.volume_bounces=8;sc.cycles.volume_step_rate=.50
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.film_transparent=True;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.28,.31,.36,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.22
 skinmat=material('skin');finger=body(skinmat);lip=cuticle(skinmat);bed=nail(material('bed'),bed=True);mats={n:material(n) for n in ['opaque','coat','thin_layer','layered']};plate=nail(mats['opaque'])
 cd=bpy.data.cameras.new('Fingertip macro');cd.type='ORTHO';cd.ortho_scale=.029;cd.clip_start=.001;cd.clip_end=2;cam=bpy.data.objects.new('Fingertip macro',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
 key=light('Broad softbox',(-.027,.010,.045),.085,.025,(1,.90,.82));key.data.shape='RECTANGLE';key.data.size=.014;key.data.size_y=.028
 fill=light('Fill',(.024,-.018,.027),.021,.023,(.83,.91,1));back=light('Free edge backlight',(.010,.030,-.022),.04,.012,(1,.83,.62))
 mnee='--mnee' in args
 if mnee:
  plate.cycles.is_caustics_caster=True;bed.cycles.is_caustics_receiver=True;finger.cycles.is_caustics_receiver=True
  for L in [key,fill,back]:L.data.cycles.is_caustics_light=True
 for v in (['front'] if quick else ['front','grazing','edge']):
  if v=='front':cam.location=(.006,.004,.073);key.location=(-.027,.010,.045);key.data.energy=.075;fill.data.energy=.020;back.data.energy=.006
  elif v=='grazing':cam.location=(.045,-.015,.048);key.location=(-.026,.014,.028);key.data.energy=.065;fill.data.energy=.022;back.data.energy=.014
  else:cam.location=(.028,.044,.032);key.location=(-.018,-.007,.037);key.data.energy=.036;fill.data.energy=.018;back.data.energy=.080
  cam_aim(cam);aim(key)
  for mode in (['thin_layer','layered'] if quick and mnee else ['opaque','coat','thin_layer','layered']):
   plate.data.materials[0]=mats[mode];sc.cycles.seed=911;sc.cycles.samples=32 if quick else 128;res=256 if quick else 320;sc.render.resolution_x=res;sc.render.resolution_y=res;sc.render.filepath=str(out/(v+'_'+mode+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',v,mode,'mnee',mnee,flush=True)
  if v=='front' and not quick and not mnee:
   plate.data.materials[0]=mats['thin_layer'];sc.cycles.seed=2217;sc.render.filepath=str(out/'front_thin_layer_repeat.png');bpy.ops.render.render(write_still=True);print('RENDERED front thin_layer_repeat',flush=True)
if __name__=='__main__':run()
