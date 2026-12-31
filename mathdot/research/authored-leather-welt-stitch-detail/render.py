"""Actual CPU Cycles neutral leather satchel; same macro mesh/UV and source seam paths."""
import bpy,numpy as np,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
from design import *
def mat_basic(name,c,rough=.4,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;return m
def leather(name,tex=None,mode='base'):
 m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear()
 def link(a,b):t.links.new(a,b)
 def mathn(op,a,b=None):
  n=t.nodes.new('ShaderNodeMath');n.operation=op
  for i,v in enumerate([a,b]):
   if v is not None:
    if isinstance(v,(int,float)):n.inputs[i].default_value=v
    else:link(v,n.inputs[i])
  return n.outputs[0]
 def mix(a,b,f):
  n=t.nodes.new('ShaderNodeMixRGB');link(f,n.inputs[0])
  for i,v in [(1,a),(2,b)]:
   if isinstance(v,tuple):n.inputs[i].default_value=v
   else:link(v,n.inputs[i])
  return n.outputs[0]
 tc=t.nodes.new('ShaderNodeTexCoord');p=t.nodes.new('ShaderNodeVectorMath');p.operation='SCALE';link(tc.outputs['Object'],p.inputs[0]);p.inputs['Scale'].default_value=1000
 def noise(k,d):
  n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=k;n.inputs['Detail'].default_value=d;link(p.outputs[0],n.inputs['Vector']);return n.outputs['Fac']
 coarse=noise(.028,3);fine=noise(1.9,2)
 cols={'base':((.065,.022,.009,1),(.22,.086,.032,1)),'dark':((.025,.009,.003,1),(.11,.040,.013,1)),'welt':((.046,.013,.005,1),(.14,.046,.015,1))}
 low,high=cols.get(mode,cols['base']);color=mix(low,high,coarse)
 rough=mathn('ADD',.40,mathn('MULTIPLY',.18,coarse))
 bump=t.nodes.new('ShaderNodeBump');link(fine,bump.inputs['Height']);bump.inputs['Distance'].default_value=.00018;bump.inputs['Strength'].default_value=.48
 N=bump.outputs['Normal']
 if tex is not None:
  def img(n):
   q=t.nodes.new('ShaderNodeTexImage');q.image=bpy.data.images.load(str(tex/(n+'.png')),check_existing=True);q.image.colorspace_settings.name='Non-Color';q.interpolation='Linear';link(tc.outputs['UV'],q.inputs['Vector']);return q.outputs['Color']
  hole=img('hole_mask');color=mix(color,(.017,.006,.002,1),mathn('MULTIPLY',hole,.72))
  height=None
  if mode=='paint':
   w=img('welt_mask');wh=img('welt_height');color=mix(color,(.093,.030,.010,1),w);rough=mathn('ADD',rough,mathn('MULTIPLY',-.10,w));height=wh
  if mode in ['paint','hybrid']:
   q=img('thread_mask');qh=img('thread_height');color=mix(color,(.51,.32,.15,1),q);rough=mathn('ADD',mathn('MULTIPLY',rough,mathn('SUBTRACT',1,q)),mathn('MULTIPLY',.72,q));height=qh if height is None else mathn('MAXIMUM',height,qh)
  if height is not None:
   b=t.nodes.new('ShaderNodeBump');link(height,b.inputs['Height']);link(N,b.inputs['Normal']);b.inputs['Distance'].default_value=.003;b.inputs['Strength'].default_value=1.;N=b.outputs['Normal']
 bs=t.nodes.new('ShaderNodeBsdfPrincipled');link(color,bs.inputs['Base Color']);link(rough,bs.inputs['Roughness']);link(N,bs.inputs['Normal']);bs.inputs['Coat Weight'].default_value=.10;bs.inputs['Coat Roughness'].default_value=.25;bs.inputs['Sheen Weight'].default_value=.04;o=t.nodes.new('ShaderNodeOutputMaterial');link(bs.outputs[0],o.inputs['Surface']);return m
def threadmat():
 m=mat_basic('Actual tan saddle thread',(.51,.32,.15),.72);m.node_tree.nodes.get('Principled BSDF').inputs['Sheen Weight'].default_value=.14;return m
def mesh(name,vs,fs,mat,smooth=True):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat)
 for f in me.polygons:f.use_smooth=smooth
 return ob
def rounded_box(name,loc,size,bevel,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);ob=bpy.context.object;ob.name=name;ob.scale=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.data.materials.append(mat)
 b=ob.modifiers.new('Rounded leathergoods edge','BEVEL');b.width=bevel;b.segments=7
 n=ob.modifiers.new('Weighted face normals','WEIGHTED_NORMAL');n.keep_sharp=True
 for p in ob.data.polygons:p.use_smooth=True
 return ob
def flap(mat,edge):
 N=100;M=68;vs=[tuple(panel(i/N,j/M)) for j in range(M+1) for i in range(N+1)];fs=[]
 for j in range(M):
  for i in range(N):
   a=j*(N+1)+i;fs.append((a,a+1,a+N+2,a+N+1)[::-1])
 ob=mesh('Curved leather front flap (common)',vs,fs,mat);ob.data.materials.append(edge)
 uv=ob.data.uv_layers.new(name='Same authored flap UV')
 for p in ob.data.polygons:
  for l in p.loop_indices:
   j,i=divmod(ob.data.loops[l].vertex_index,N+1);uv.data[l].uv=(i/N,j/M)
 sol=ob.modifiers.new('Common actual flap thickness','SOLIDIFY');sol.thickness=.003;sol.offset=-1;sol.material_offset_rim=1
 return ob
def raised(path,mat,width,height,offset,closed=True):
 K=12;N=len(path);vs=[];fs=[]
 pp=np.array([panel(*uv) for uv in path]);norm=np.array([normal(*uv) for uv in path])
 for j,p in enumerate(pp):
  a=pp[(j+1)%N]-pp[(j-1)%N] if closed else pp[min(N-1,j+1)]-pp[max(0,j-1)];a/=np.linalg.norm(a)
  u=np.cross(norm[j],a);u/=np.linalg.norm(u);n=np.cross(a,u)
  if n@norm[j]<0:n=-n
  C=p+offset*norm[j]
  for i in range(K):
   phi=2*PI*i/K;vs.append(tuple(C+width*math.cos(phi)*u+height*math.sin(phi)*n))
 for j in range(N if closed else N-1):
  jj=(j+1)%N
  for i in range(K):
   k=(i+1)%K;fs.append((j*K+i,j*K+k,jj*K+k,jj*K+i))
 ob=mesh('Actual rounded leather welt',vs,fs,mat);print('WELT geometry',len(vs),len(fs),flush=True);return ob
def stitches(data,mat):
 vs=[];fs=[];K=8
 for uv,r,hl in data:
  ps=np.array([panel(*p)+normal(*p)*h for p,h in zip(uv,hl)]);off=len(vs);N=len(ps)
  for j,p in enumerate(ps):
   a=ps[min(N-1,j+1)]-ps[max(0,j-1)];a/=np.linalg.norm(a);n=normal(*uv[j]);u=np.cross(n,a);u/=np.linalg.norm(u);w=np.cross(a,u)
   for i in range(K):
    ph=2*PI*i/K;vs.append(tuple(p+r*(u*math.cos(ph)+w*math.sin(ph))))
  for j in range(N-1):
   for i in range(K):
    k=(i+1)%K;a=off+j*K;fs.append((a+i,a+k,a+K+k,a+K+i))
  fs.append(tuple(off+i for i in range(K-1,-1,-1)));fs.append(tuple(off+(N-1)*K+i for i in range(K)))
 ob=mesh('Explicit raised saddle stitches',vs,fs,mat);print('STITCH geometry',len(data),len(vs),len(fs),flush=True);return ob
def strap(mat):
 N=60;M=8;vs=[];fs=[]
 for j in range(N+1):
  y=.098-.177*j/N;v=np.clip((.086-y)/.135,0,1)
  for i in range(M+1):
   x=(2*i/M-1)*.017;z=panel(x/.264+.5,v)[2]+.0032 if y>=-.049 else .047+.004*sm((y+.079)/.03)
   vs.append((x,y,z))
 for j in range(N):
  for i in range(M):
   a=j*(M+1)+i;fs.append((a,a+M+1,a+M+2,a+1))
 ob=mesh('Common centered buckle strap',vs,fs,mat);sol=ob.modifiers.new('Strap thickness','SOLIDIFY');sol.thickness=.0035;sol.offset=-1
 return ob
def tube3(points,r1,r2,mat,name):
 K=12;vs=[];fs=[];N=len(points)
 for j,p in enumerate(points):
  a=points[min(N-1,j+1)]-points[max(0,j-1)];a/=np.linalg.norm(a);u=np.cross(a,[0.,0.,1.]);u/=np.linalg.norm(u);v=np.cross(a,u)
  for i in range(K):
   ph=2*PI*i/K;vs.append(tuple(p+r1*math.cos(ph)*u+r2*math.sin(ph)*v))
 for j in range(N-1):
  for i in range(K):
   k=(i+1)%K;fs.append((j*K+i,j*K+k,(j+1)*K+k,(j+1)*K+i))
 return mesh(name,vs,fs,mat)
def setup(p):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.028;sc.cycles.max_bounces=8
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.film_transparent=True;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.31,.35,.40,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.28
 base=leather('Body russet leather');dark=leather('Burnished dark edge leather',mode='dark');weltmat=leather('Rounded welt leather',mode='welt');th=threadmat();bronze=mat_basic('Aged warm bronze',(.29,.17,.063),.32,.78)
 body=rounded_box('Common rounded satchel body',(0,-.004,0),(.272,.215,.084),.015,base)
 # muted lower body band and side straps shared across all methods
 rounded_box('Common underbody band',(0,-.088,.034),(.244,.035,.014),.007,dark)
 mats={n:leather('Flap '+n,p,n) for n in ['paint','hybrid','full']};ob=flap(mats['paint'],dark)
 w,s,st,L1,L2,pitch=__import__('design').setup();W=raised(w,weltmat,.00230,.00120,.00065);S=stitches(st,th)
 strap(dark)
 # Aged bronze buckle ring and tongue, shared macro hardware.
 y=-.047;z=.063;wx=.024;hy=.020
 for name,loc,size in [('buckle top',(0,y+hy,z),(.050,.007,.006)),('buckle bottom',(0,y-hy,z),(.050,.007,.006)),('buckle left',(-wx,y,z),(.007,.041,.006)),('buckle right',(wx,y,z),(.007,.041,.006)),('buckle tongue',(0,y+.002,z+.001),(.007,.038,.004))]:
  rounded_box(name,loc,size,.002,bronze)
 for k in range(3):
  rounded_box('Dark strap adjustment mark',(0,-.008-k*.012,.059),(.009,.004,.0018),.0018,mat_basic('Darkened leather perforations',(.018,.006,.002),.62))
 pts=np.array([(-.066+.132*t,.101+.044*math.sin(PI*t),-.002) for t in np.linspace(0,1,64)])
 tube3(pts,.007,.006,dark,'Common curved carry handle')
 for x in [-.066,.066]:rounded_box('Handle anchoring leather tab',(x,.097,.000),(.022,.019,.025),.004,dark)
 return ob,W,S,mats
def cam_aim(o,t):
 f=(Vector(t)-o.location).normalized();u=Vector((0,1,0));r=f.cross(u).normalized();u=r.cross(f).normalized();o.rotation_euler=Matrix((r,u,-f)).transposed().to_euler()
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,e,size,color,target):
 d=bpy.data.lights.new(name,'AREA');d.shape='DISK';d.energy=e;d.size=size;d.color=color;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o,target);return o
def run():
 args=sys.argv[sys.argv.index('--')+1:];p=Path(args[0]);out=Path(args[1]);out.mkdir(exist_ok=True);quick='--quick' in args
 ob,W,S,mats=setup(p);sc=bpy.context.scene;cd=bpy.data.cameras.new('Satchel detail camera');cd.type='ORTHO';cd.clip_start=.005;cd.clip_end=10
 cam=bpy.data.objects.new('Matched satchel camera',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
 key=light('Warm softbox',(-.38,.28,.52),10,.30,(1,.88,.71),(0,0,.05));rim=light('Grazing cool strip',(.34,.09,.20),6,.19,(.76,.87,1),(0,0,.05));fill=light('Fill',(.12,-.30,.33),2.5,.25,(1,.94,.87),(0,0,.05))
 motion='--motion' in args
 for view in (['move'+str(i) for i in range(5)] if motion else ['front','macro_rim'] if quick else ['front','grazing','macro','macro_rim']):
  if view.startswith('move'):
   j=int(view[-1]);a=(8+14*j)*PI/180;t=(-.105,-.036,.048);cam.location=Vector(t)+Vector((-.45*math.sin(a),.01,.45*math.cos(a)));cd.ortho_scale=.110;key.location=(-.18,.12,.24);key.data.energy=2.2;rim.data.energy=1.8
  elif view=='front':t=(0,.015,.04);cam.location=(.09,.025,.75);cd.ortho_scale=.34;key.location=(-.38,.28,.52);key.data.energy=10;rim.data.energy=4
  elif view=='grazing':t=(0,.01,.035);cam.location=(.59,.13,.48);cd.ortho_scale=.34;key.location=(-.38,.28,.27);key.data.energy=8;rim.data.energy=6
  elif view=='macro':t=(-.105,-.036,.048);cam.location=(-.06,-.01,.50);cd.ortho_scale=.105;key.location=(-.20,.12,.24);key.data.energy=2.0;rim.data.energy=1.8
  else:t=(-.106,-.038,.048);cam.location=(-.38,.01,.24);cd.ortho_scale=.105;key.location=(.03,-.06,.10);key.data.energy=.75;rim.data.energy=1.2
  cam_aim(cam,t);aim(key,t);aim(rim,t)
  for n in (['paint','full'] if motion else ['paint','hybrid','full']):
   ob.data.materials[0]=mats[n];W.hide_render=n=='paint';S.hide_render=n!='full'
   res=256 if (quick or motion) else 384;sc.cycles.samples=24 if quick else 48 if motion else 64;sc.cycles.seed=1741;sc.render.resolution_x=res;sc.render.resolution_y=res;sc.render.filepath=str(out/(view+'_'+n+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',view,n,flush=True)
if __name__=='__main__':run()
