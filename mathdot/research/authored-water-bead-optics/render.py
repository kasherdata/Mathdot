"""Synthetic authored hydrophobic leaf and pinned water beads: Cycles CPU.
No real leaf scan, no fluid dynamics, no engine integration.
"""
import bpy,numpy as np,math,sys
from pathlib import Path
from mathutils import Vector
PI=math.pi;W=.032;L=.052
rng=np.random.default_rng(741)
def width(y):
 t=y/L+.5
 return W*.5*max(0.,math.sin(PI*t))**.85*(1+.04*math.sin(17*t))
def z(x,y):
 # shallow leaf curvature, gently raised midrib; all units meters
 return .0018*(x/(W*.5))**2+.0008*(y/(L*.5))**2+.00036*math.exp(-(x/.0015)**2)
def normal(x,y):
 d=1e-6
 return Vector((-(z(x+d,y)-z(x-d,y))/(2*d),-(z(x,y+d)-z(x,y-d))/(2*d),1)).normalized()
def leaf():
 nx=100;ny=160;vs=[];fs=[]
 for j in range(ny+1):
  yy=-L/2+L*(.004+.992*j/ny);ww=width(yy)
  for i in range(nx+1):
   xx=ww*(2*i/nx-1);vs.append((xx,yy,z(xx,yy)))
 for j in range(ny):
  for i in range(nx):
   a=j*(nx+1)+i;fs.append((a,a+1,a+nx+2,a+nx+1))
 me=bpy.data.meshes.new('Procedural curved leaf');me.from_pydata(vs,[],fs);me.update()
 uv=me.uv_layers.new(name='PlaneXY')
 for p in me.polygons:
  p.use_smooth=True
  for l in p.loop_indices:
   x,y,_=vs[me.loops[l].vertex_index];uv.data[l].uv=(x/W+.5,y/L+.5)
 ob=bpy.data.objects.new('Curved authored leaf',me);bpy.context.collection.objects.link(ob)
 mod=ob.modifiers.new('Leaf thickness','SOLIDIFY');mod.thickness=.00024;mod.offset=-1
 return ob
def droplets():
 # Footprint radii; contact angles under 90 for fair height map comparator.
 items=[]
 for k in range(6000):
  y=rng.uniform(-.022,.022);x=rng.uniform(-.0145,.0145)
  r=float(np.clip(np.exp(rng.normal(math.log(.00060),.64)),.00025,.00165))
  if k<20:r=max(r,.0011)
  if abs(x)+r*1.18>width(y) or abs(x)<.00085+r or abs(y)+r>L*.46:continue
  if any((x-a)**2+(y-b)**2<(1.20*(r+c))**2 for a,b,c,_ in items):continue
  th=float(rng.uniform(62,85))*PI/180
  items.append((x,y,r,th))
  if len(items)==54:break
 return items
def texture(items):
 # Exact projected flat-height control for theta<90. Local tangent approximation on leaf.
 n=768;m=1024;x=((np.arange(n)+.5)/n-.5)*W;y=((np.arange(m)+.5)/m-.5)*L
 H=np.zeros((m,n),np.float32);M=np.zeros_like(H)
 for a,b,r,t in items:
  R=r/math.sin(t);q=(x[None,:]-a)**2+(y[:,None]-b)**2
  mask=q<=r*r
  h=np.maximum(0,np.sqrt(np.maximum(0,R*R-q))-R*math.cos(t))
  H=np.maximum(H,np.where(mask,h,0));M=np.maximum(M,mask)
 def make(name,arr):
  im=bpy.data.images.new(name,width=n,height=m,float_buffer=True);im.colorspace_settings.name='Non-Color'
  px=np.empty((m,n,4),np.float32);px[:,:,:3]=arr[:,:,None];px[:,:,3]=1
  im.pixels.foreach_set(px.ravel());im.update();return im
 return make('Authored bead cap height / 2mm',H/.002),make('Authored bead footprint',M)
def capmesh(items,water,segments=48,rings=16):
 vs=[];fs=[]
 for x,y,r,t in items:
  R=r/math.sin(t);N=normal(x,y);U=N.cross(Vector((0,1,0))).normalized();V=N.cross(U)
  C=Vector((x,y,z(x,y)))-N*.000035
  idx=len(vs);vs.append(tuple(C+N*(R*(1-math.cos(t)))))
  for j in range(1,rings+1):
   a=t*j/rings;hh=R*(math.cos(a)-math.cos(t));rr=R*math.sin(a)
   for i in range(segments):
    p=2*PI*i/segments
    vs.append(tuple(C+N*hh+rr*(U*math.cos(p)+V*math.sin(p))))
  for i in range(segments):fs.append((idx,idx+1+i,idx+1+(i+1)%segments))
  for j in range(1,rings):
   p=idx+1+(j-1)*segments;q=p+segments
   for i in range(segments):
    ni=(i+1)%segments;fs.append((p+i,q+i,q+ni,p+ni))
  cc=len(vs);vs.append(tuple(C))
  p=idx+1+(rings-1)*segments
  for i in range(segments):fs.append((cc,p+(i+1)%segments,p+i))
 me=bpy.data.meshes.new('Watertight spherical cap droplets');me.from_pydata(vs,[],fs);me.update()
 ob=bpy.data.objects.new('Actual water drops',me);bpy.context.collection.objects.link(ob);ob.data.materials.append(water)
 for p in me.polygons:p.use_smooth=True
 print('DROPLET MESH',len(vs),'vertices',len(fs),'faces',flush=True)
 return ob
def mat(mode,images):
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
  n=nt.nodes.new('ShaderNodeMixRGB');link(f,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return n.outputs[0]
 def smooth(a,lo,hi):
  n=nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';link(a,n.inputs['Value']);n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi;return n.outputs[0]
 tc=nt.nodes.new('ShaderNodeTexCoord')
 p=nt.nodes.new('ShaderNodeVectorMath');p.operation='SCALE';link(tc.outputs['Object'],p.inputs[0]);p.inputs['Scale'].default_value=1000
 xyz=nt.nodes.new('ShaderNodeSeparateXYZ');link(p.outputs[0],xyz.inputs[0]);x,y,_=[xyz.outputs[i] for i in range(3)]
 def noise(scale,detail):
  n=nt.nodes.new('ShaderNodeTexNoise');link(p.outputs[0],n.inputs['Vector']);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;return n.outputs['Fac']
 a=noise(.18,3);b=noise(2.3,2);fine=noise(7,2)
 absx=mathn('ABSOLUTE',x);main=mathn('SUBTRACT',1,smooth(absx,.1,.52))
 phase=mathn('ADD',y,mathn('ADD',mathn('MULTIPLY',absx,.79),mathn('MULTIPLY',a,1.5)))
 vein=mathn('ABSOLUTE',mathn('SINE',mathn('MULTIPLY',phase,.65)))
 vein=mathn('MULTIPLY',mathn('SUBTRACT',1,smooth(vein,.028,.105)),.74)
 pattern=mathn('MAXIMUM',main,vein)
 shade=mathn('ADD',mathn('MULTIPLY',a,.75),mathn('MULTIPLY',b,.25))
 color=mix((.009,.041,.005,1),(.042,.15,.018,1),shade)
 mm=nt.nodes.new('ShaderNodeMixRGB');link(pattern,mm.inputs[0]);link(color,mm.inputs[1]);mm.inputs[2].default_value=(.075,.18,.024,1);color=mm.outputs[0]
 grain=mathn('ADD',mathn('MULTIPLY',fine,.25),mathn('MULTIPLY',pattern,.75))
 bump=nt.nodes.new('ShaderNodeBump');link(grain,bump.inputs['Height']);bump.inputs['Distance'].default_value=.000045;bump.inputs['Strength'].default_value=.7
 bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(color,bs.inputs['Base Color']);bs.inputs['IOR'].default_value=1.46;bs.inputs['Roughness'].default_value=.37
 bs.inputs['Coat Weight'].default_value=.18;bs.inputs['Coat Roughness'].default_value=.28;bs.inputs['Subsurface Weight'].default_value=.035;bs.inputs['Subsurface Scale'].default_value=.0003
 link(bump.outputs['Normal'],bs.inputs['Normal']);link(bump.outputs['Normal'],bs.inputs['Coat Normal'])
 if mode=='film':
  bs.inputs['Coat Weight'].default_value=1.;bs.inputs['Coat IOR'].default_value=1.333;bs.inputs['Coat Roughness'].default_value=.065
  bs.inputs['Roughness'].default_value=.28
 elif mode=='bump_beads':
  tex=[]
  for im in images:
   n=nt.nodes.new('ShaderNodeTexImage');n.image=im;n.interpolation='Linear';link(tc.outputs['UV'],n.inputs['Vector']);tex.append(n.outputs['Color'])
  # Height-mapped clearcoat normal with genuine authored cap profiles.
  cap=nt.nodes.new('ShaderNodeBump');link(tex[0],cap.inputs['Height']);cap.inputs['Distance'].default_value=.002;cap.inputs['Strength'].default_value=1.0;link(bump.outputs['Normal'],cap.inputs['Normal'])
  link(cap.outputs['Normal'],bs.inputs['Coat Normal']);bs.inputs['Coat IOR'].default_value=1.333
  link(mathn('ADD',.18,mathn('MULTIPLY',.82,tex[1])),bs.inputs['Coat Weight'])
  link(mathn('SUBTRACT',.28,mathn('MULTIPLY',.265,tex[1])),bs.inputs['Coat Roughness'])
 out=nt.nodes.new('ShaderNodeOutputMaterial');link(bs.outputs[0],out.inputs['Surface']);return m
def water():
 m=bpy.data.materials.new('Clear water IOR 1.333');m.use_nodes=True;t=m.node_tree;t.nodes.clear()
 g=t.nodes.new('ShaderNodeBsdfGlass');g.inputs['IOR'].default_value=1.333;g.inputs['Roughness'].default_value=.007
 o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(g.outputs[0],o.inputs['Surface']);return m
def aim(o,target=(0,0,0)):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,power,size,color):
 d=bpy.data.lights.new(name,'AREA');d.shape='DISK';d.energy=power;d.size=size;d.color=color;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o);return o
def run():
 args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);out.mkdir(exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.use_denoising=False;sc.cycles.samples=48;sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=8;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.025
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.film_transparent=True;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.32,.37,.31,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.32
 ob=leaf();items=droplets();images=texture(items);wm=water();waterob=capmesh(items,wm);lowob=capmesh(items,wm,24,8)
 mats={n:mat(n,images) for n in ['dry','film','bump_beads']};ob.data.materials.append(mats['dry'])
 print('DROPLETS',len(items),'footprint radius_mm',min(q[2] for q in items)*1000,max(q[2] for q in items)*1000,'theta deg',min(q[3] for q in items)*180/PI,max(q[3] for q in items)*180/PI,flush=True)
 cd=bpy.data.cameras.new('Macro camera');cd.type='ORTHO';cd.ortho_scale=.056;cd.clip_start=.001;cd.clip_end=2
 cam=bpy.data.objects.new('Macro camera',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
 key=light('Broad softbox',(-.035,-.025,.055),.12,.026,(1,.93,.80));key.data.shape='RECTANGLE';key.data.size=.014;key.data.size_y=.044;rim=light('Narrow grazing light',(.036,.024,.016),.055,.014,(.80,.90,1));fill=light('Fill',(.01,-.035,.024),.015,.035,(.82,.92,1))
 def render(view,mode,res,spp):
  sc.cycles.samples=spp;sc.cycles.seed=1337;sc.render.resolution_x=res;sc.render.resolution_y=res
  waterob.hide_render=mode!='geometry';lowob.hide_render=mode!='geometry_low';ob.data.materials[0]=mats['dry' if mode in ['geometry','geometry_low'] else mode]
  nm=view+'_'+mode;sc.render.filepath=str(out/(nm+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',nm,flush=True)
 quick='--quick' in args
 views=['front'] if quick else ['front','oblique','grazing']
 for view in views:
  if view=='front':cam.location=(.014,-.023,.09);key.location=(-.035,-.025,.055);key.data.energy=.10;rim.data.energy=.045
  elif view=='oblique':cam.location=(-.041,-.037,.065);key.location=(.035,-.018,.055);key.data.energy=.16;rim.data.energy=.035
  else:cam.location=(.045,-.043,.034);key.location=(-.042,.02,.025);key.data.energy=.085;rim.data.energy=.075
  aim(cam);aim(key)
  for mode in (['dry','film','bump_beads','geometry'] if quick else ['dry','film','bump_beads','geometry','geometry_low']):
   render(view,mode,256 if quick else 384,24 if quick else 128)
if __name__=='__main__':run()
