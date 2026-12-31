import bpy, math, os, sys, time, json
import numpy as np
from mathutils import Vector
from math import sin,cos,pi
OUT=os.path.abspath(sys.argv[sys.argv.index('--')+1])
os.makedirs(OUT,exist_ok=True)
W,H=.55,.58
ROW,COL=.062,.062
R=.43
tiles=[]
for j in range(11):
 for i in range(-1,11):
  x=-W/2+i*COL+(j%2)*COL/2
  z=H/2+.025-j*ROW
  if x-.03>-W/2+W or x+.03<-W/2 or z-.09>H/2 or z<-H/2:continue
  tiles.append((x,z,j,i))
def width(t):
 return .027*(1-.90*np.maximum(0,(t-.57)/.43)**1.5)
def hfun(s,t,j,i,macro=False):
 # known authored overlapping embossed metal plate, metres
 return .002+.0065*t+.0025*(1-s*s)*np.sin(pi*t)**.6 + (0 if macro else detail(s,t))
def detail(s,t):
 return .00042*np.cos(8*pi*s+1.1*np.sin(pi*t))*np.sin(pi*t)**2 + .00065*np.exp(-((np.abs(s)-.82)/.075)**2)*np.sin(pi*t)**.5
def shape(x,z,h,pose):
 a=x/R
 # cylinder surface; Y negative outward, top sways and gently bends
 th=pose*.38*(z/H+.5)
 xx=(R+h)*np.sin(a)
 yy=R-(R+h)*np.cos(a)
 zz=z
 xx,yy=xx*np.cos(th)-yy*np.sin(th),xx*np.sin(th)+yy*np.cos(th)
 return (xx+pose*.07*(z/H+.5)**2, yy+pose*.12*(z/H+.5)**2,zz)
def mat(name,color,metal,rough):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 return m
def mesh(name,v,f,material,uv=None):
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);m.materials.append(material)
 if uv is not None:
  layer=m.uv_layers.new()
  for l in m.loops:layer.data[l.index].uv=uv[l.vertex_index]
 for p in m.polygons:p.use_smooth=True
 return o
def maptex():
 n=1024
 x,z=np.meshgrid(np.linspace(-W/2,W/2,n),np.linspace(-H/2,H/2,n));h=np.zeros_like(x);res=np.zeros_like(x);rgb=np.zeros((*x.shape,4));rgb[:,:,:3]=(.035,.020,.015);rgb[:,:,3]=1
 for xc,zt,j,i in tiles:
  t=(zt-z)/.091;tw=width(np.clip(t,0,1));s=(x-xc)/tw
  hit=(t>=0)&(t<=1)&(abs(s)<=1);q=hfun(np.clip(s,-1,1),np.clip(t,0,1),j,i);m=hit&(q>h)
  h[m]=q[m]; res[m]=detail(np.clip(s,-1,1),np.clip(t,0,1))[m]
  base=np.array((.26,.17,.073))*(.85+.15*math.sin(j*2.6+i*1.7))
  rim=.045*np.exp(-((np.abs(s)-.82)/.085)**2)*np.sin(pi*np.clip(t,0,1))**2
  rgb[m,:3]=base+rim[m,None]*np.array((1,.7,.4))
 for name,a in [('author_height',np.repeat(np.clip(h/.016,0,1)[...,None],4,axis=2)),('author_color',rgb),('author_residual',np.repeat((.5+res/.004)[...,None],4,axis=2))]:
  im=bpy.data.images.new(name,width=n,height=n,alpha=True,float_buffer=True);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(np.asarray(a,np.float32).ravel());im.pack()
 return bpy.data.images['author_height'],bpy.data.images['author_color']
def texturemat(height,color,bump):
 m=mat('baked author chart',(.3,.2,.1),.68,.34);nt=m.node_tree;p=nt.nodes.get('Principled BSDF')
 tex=nt.nodes.new('ShaderNodeTexImage');tex.image=color;nt.links.new(tex.outputs['Color'],p.inputs['Base Color'])
 if bump:
  d=nt.nodes.new('ShaderNodeTexImage');d.image=height;node=nt.nodes.new('ShaderNodeBump');node.inputs['Distance'].default_value=.004 if height.name=='author_residual' else .016;node.inputs['Strength'].default_value=1;nt.links.new(d.outputs['Color'],node.inputs['Height']);nt.links.new(node.outputs['Normal'],p.inputs['Normal'])
 return m
def base(pose,material,n=52):
 v=[];uv=[];f=[]
 for j in range(n+1):
  for i in range(n+1):
   u=i/n;t=j/n;v.append(shape(W*(u-.5),H*(t-.5),0,pose));uv.append((u,t))
 for j in range(n):
  for i in range(n):
   k=j*(n+1)+i;f.append((k,k+1,k+n+2,k+n+1))
 return mesh('curved base',v,f,material,uv)
def scale_mesh(pose,material,n,m,macro=False):
 v=[];uv=[];f=[]
 for xc,zt,j,i in tiles:
  # exclude edge crossing for source and baseline by chart clipping via constructed rim tile count
  if xc-.027 < -W/2 or xc+.027 > W/2 or zt>H/2 or zt-.091<-H/2:continue
  k0=len(v)
  for y in range(m+1):
   t=y/m
   for x in range(n+1):
    s=2*x/n-1;u=xc+float(width(t))*s;z=zt-.091*t;hh=float(hfun(s,t,j,i,macro))
    v.append(shape(u,z,hh,pose));uv.append((u/W+.5,z/H+.5))
  for y in range(m):
   for x in range(n):
    k=k0+y*(n+1)+x;f.append((k,k+n+1,k+n+2,k+1))
  boundary=[k0+x for x in range(n+1)]+[k0+y*(n+1)+n for y in range(1,m+1)]+[k0+m*(n+1)+x for x in range(n-1,-1,-1)]+[k0+y*(n+1) for y in range(m-1,0,-1)]
  inner=[]
  for k in boundary:
   u=W*(uv[k][0]-.5);z=H*(uv[k][1]-.5);inner.append(len(v));v.append(shape(u,z,.0002,pose));uv.append(uv[k])
  for idx,k in enumerate(boundary):
   nxt=(idx+1)%len(boundary);f.append((k,boundary[nxt],inner[nxt],inner[idx]))
 return mesh('raised scale plates',v,f,material,uv)
def clear():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def light(name,loc,power,size,color):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
def scene(mode,view,pose,texh,texc):
 clear();sc=bpy.context.scene
 leather=mat('dark leather',(.026,.015,.010),0,.57)
 shared=texturemat(bpy.data.images['author_residual'] if mode=='hybrid' else texh,texc,mode in ('bump','hybrid'))
 if mode=='bump':a=base(pose,shared);tri=sum(len(p.vertices)-2 for p in a.data.polygons)
 else:
  a=base(pose,leather);b=scale_mesh(pose,shared,8,10,True);tri=sum(len(p.vertices)-2 for o in (a,b) for p in o.data.polygons)
  # make sidewall hard on border; ordinary geometry normals retain smooth face
 d=bpy.data.cameras.new('camera');o=bpy.data.objects.new('camera',d);bpy.context.collection.objects.link(o)
 loc=[(.25,-1.2,.12),(.78,-.78,.13)][view];o.location=loc;o.rotation_euler=(Vector((.02,-.025,.0))-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=.55;sc.camera=o
 light('key',(-.6,-.7,.5) if view==0 else (.48,-.45,.58),95,.60,(1,.91,.78));light('fill',(.54,-.4,-.28),35,.70,(.70,.82,1));light('rim',(.9,.25,.45),110,.38,(1,.85,.63))
 sc.world.color=(.13,.13,.13);sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=48;sc.cycles.use_denoising=False;sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.render.filepath=os.path.join(OUT,f'{mode}-{view}.png')
 s=time.time();bpy.ops.render.render(write_still=True);return dict(mode=mode,view=view,pose=pose,triangles=tri,seconds=time.time()-s)
# same actual authored tiles on all variants; remove out-of-chart partial plates
tiles=[q for q in tiles if q[0]-.027>=-W/2 and q[0]+.027<=W/2 and q[1]<=H/2 and q[1]-.091>=-H/2]
h,c=maptex();rows=[]
for view in [0,1]:
 for mode in ['hybrid']:
  rows.append(scene(mode,view,view,h,c));open(os.path.join(OUT,'hybrid-results.json'),'w').write(json.dumps(rows,indent=2))
print('tiles',len(tiles),'rows',rows)
