"""Actual cloud Blender Cycles CPU render; authored hierarchical decorative feather."""
import bpy,numpy as np,math,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from geometry import *
def mat(c,name):
 m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=.38;bs.inputs['IOR'].default_value=1.54;bs.inputs['Coat Weight'].default_value=.10;bs.inputs['Coat Roughness'].default_value=.24;return m
def tubes(data,name,mats,sides=6,flatten=.60):
 vs=[];fs=[];mi=[]
 for pts,rr,co,kind in data:
  pts=np.array(pts); n=len(pts);off=len(vs)
  for j,p in enumerate(pts):
   t=pts[min(n-1,j+1)]-pts[max(0,j-1)];t/=max(1e-20,np.linalg.norm(t));u=np.cross((0,0,1),t);u/=max(1e-20,np.linalg.norm(u));v=np.cross(t,u)
   for k in range(sides):
    a=2*math.pi*k/sides;vs.append(tuple(p+rr[j]*(u*math.cos(a)+flatten*v*math.sin(a))))
  for j in range(n-1):
   for k in range(sides):
    z=off+j*sides;k2=(k+1)%sides
    fs.append((z+k,z+k2,z+sides+k2,z+sides+k));mi.append(co)
  fs.append(tuple(off+k for k in range(sides-1,-1,-1)));mi.append(co);fs.append(tuple(off+(n-1)*sides+k for k in range(sides)));mi.append(co)
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
 for m in mats:me.materials.append(m)
 for i,q in enumerate(me.polygons):q.use_smooth=True;q.material_index=mi[i]
 print('GEOMETRY',name,'curves',len(data),'vertices',len(vs),'faces',len(fs),flush=True)
 return ob
def card(p):
 nx=76;ny=140;vs=[];fs=[]
 for j in range(ny+1):
  y=Y0+(Y1-Y0)*j/ny
  for i in range(nx+1):
   x=-XMAX+2*XMAX*i/nx;vs.append((x,y,bow(x,y)+.00012))
 for j in range(ny):
  for i in range(nx):
   a=j*(nx+1)+i;fs.append((a,a+1,a+nx+2,a+nx+1))
 me=bpy.data.meshes.new('Curved alpha card');me.from_pydata(vs,[],fs);me.update();uv=me.uv_layers.new(name='Authored planar projection')
 for f in me.polygons:
  f.use_smooth=True
  for l in f.loop_indices:
   x,y,z=vs[me.loops[l].vertex_index];uv.data[l].uv=((x+XMAX)/(2*XMAX),(y-Y0)/(Y1-Y0))
 ob=bpy.data.objects.new('Curved alpha card',me);bpy.context.collection.objects.link(ob)
 m=bpy.data.materials.new('Matched feather card');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 tc=nt.nodes.new('ShaderNodeTexCoord');tex=[]
 for f in ['color','alpha','height']:
  n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(p/(f+'.png')),check_existing=True);n.interpolation='Linear'
  if f!='color':n.image.colorspace_settings.name='Non-Color'
  nt.links.new(tc.outputs['UV'],n.inputs['Vector']);tex.append(n.outputs['Color'])
 bs=nt.nodes.new('ShaderNodeBsdfPrincipled');nt.links.new(tex[0],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.38;bs.inputs['IOR'].default_value=1.54;bs.inputs['Coat Weight'].default_value=.10;bs.inputs['Coat Roughness'].default_value=.24
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.8;bump.inputs['Distance'].default_value=.00012;nt.links.new(tex[2],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal']);nt.links.new(bump.outputs['Normal'],bs.inputs['Coat Normal'])
 tr=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(tex[1],mix.inputs[0]);nt.links.new(tr.outputs[0],mix.inputs[1]);nt.links.new(bs.outputs[0],mix.inputs[2]);o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(mix.outputs[0],o.inputs['Surface']);ob.data.materials.append(m);return ob
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,loc,energy,size,color,target):
 d=bpy.data.lights.new(n,'AREA');d.shape='DISK';d.energy=energy;d.size=size;d.color=color
 o=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(o);o.location=loc;aim(o,target);return o
def main():
 args=sys.argv[sys.argv.index('--')+1:];p=Path(args[0]);out=Path(args[1]);out.mkdir(exist_ok=True);quick='--quick' in args
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.03;sc.cycles.max_bounces=10;sc.cycles.transparent_max_bounces=12
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.film_transparent=True;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.45
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.26,.29,.35,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.24
 mats=[mat(c,'Keratin pigment %d'%i) for i,c in enumerate(palette)]
 q,b,u=make()
 shaft=tubes(q,'Central tapered rachis',mats,10,.78);barbs=tubes(b,'Individual barbs',mats,6,.67);ules=tubes(u,'Individual barbules',mats,4,.55);plane=card(p)
 cd=bpy.data.cameras.new('Feather macro');cd.type='ORTHO';cd.ortho_scale=.115;cd.clip_start=.002;cd.clip_end=2
 cam=bpy.data.objects.new('Feather macro',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
 tgt=(0,.038,.004)
 key=light('Large softbox',(-.07,.014,.12),.65,.065,(1,.87,.68),tgt)
 rim=light('Narrow strip',(.065,.075,.035),.30,.032,(.76,.86,1),tgt)
 fill=light('Fill',(.03,-.03,.08),.06,.045,(1,.94,.87),tgt)
 for view in (['front'] if quick else ['front','oblique','rim'] if '--whole' in args else ['front','oblique','rim','macro','macro_rim']):
  cd.ortho_scale=.115
  if view=='front':cam.location=(.015,-.018,.20);key.location=(-.07,.014,.12);key.data.energy=.52;rim.data.energy=.13;tgt=(0,.038,.004)
  elif view=='oblique':cam.location=(.115,-.015,.12);key.location=(.03,.08,.12);key.data.energy=.50;rim.data.energy=.18;tgt=(0,.038,.004)
  elif view=='rim':cam.location=(-.09,.025,.12);key.location=(-.025,.095,-.032);key.data.energy=.33;rim.data.energy=.44;tgt=(0,.038,.004)
  elif view=='macro':cam.location=(.04,.057,.14);key.location=(-.055,.07,.06);key.data.energy=.40;rim.data.energy=.22;tgt=(.012,.058,.005);cd.ortho_scale=.027
  else:cam.location=(.12,.04,.035);key.location=(-.045,.08,.027);key.data.energy=.40;rim.data.energy=.25;tgt=(.012,.058,.005);cd.ortho_scale=.027
  aim(cam,tgt);aim(key,tgt);aim(rim,tgt)
  for mode in ['card','barbs','hierarchical']:
   plane.hide_render=mode!='card';barbs.hide_render=mode=='card';ules.hide_render=mode!='hierarchical'
   res=256 if quick else 384;sc.cycles.samples=24 if quick else 128;sc.cycles.seed=648
   sc.render.resolution_x=res;sc.render.resolution_y=res;sc.render.filepath=str(out/(view+'_'+mode+'.png'))
   bpy.ops.render.render(write_still=True);print('RENDERED',view,mode,flush=True)
if __name__=='__main__':main()
