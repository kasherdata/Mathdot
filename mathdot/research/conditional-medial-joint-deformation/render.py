"""Actual Blender Cycles CPU neutral synthetic clothed joint witness.
No human scans/no anatomical claim. Same topology, UV, lights, recomputed smooth normals.
"""
import sys,math,bpy,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
import deform as d
def cloth():
 m=bpy.data.materials.new('Neutral textured blue sleeve');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 def link(a,b):nt.links.new(a,b)
 def mathn(op,a,b=None):
  n=nt.nodes.new('ShaderNodeMath');n.operation=op
  for i,v in enumerate([a,b]):
   if v is not None:
    if isinstance(v,(int,float)):n.inputs[i].default_value=v
    else:link(v,n.inputs[i])
  return n.outputs[0]
 tc=nt.nodes.new('ShaderNodeTexCoord');xyz=nt.nodes.new('ShaderNodeSeparateXYZ');link(tc.outputs['UV'],xyz.inputs[0]);x=xyz.outputs['X'];y=xyz.outputs['Y']
 # Surface texture grid remains tied to rest axial/circumferential coordinates, showing stretch.
 a=mathn('ABSOLUTE',mathn('SINE',mathn('MULTIPLY',x,math.pi*27)))
 b=mathn('ABSOLUTE',mathn('SINE',mathn('MULTIPLY',y,math.pi*13)))
 mask=mathn('MAXIMUM',mathn('LESS_THAN',a,.095),mathn('MULTIPLY',.70,mathn('LESS_THAN',b,.055)))
 mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.025,.105,.155,1);mix.inputs[2].default_value=(.24,.35,.39,1);link(mask,mix.inputs[0])
 bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(mix.outputs[0],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.54;bs.inputs['Sheen Weight'].default_value=.16
 n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=420;link(tc.outputs['Generated'],n.inputs['Vector'])
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00022;bump.inputs['Strength'].default_value=.22;link(n.outputs['Fac'],bump.inputs['Height']);link(bump.outputs['Normal'],bs.inputs['Normal'])
 out=nt.nodes.new('ShaderNodeOutputMaterial');link(bs.outputs[0],out.inputs['Surface']);return m
def construct(P,mat):
 v,f=d.mesh(P);me=bpy.data.meshes.new('Watertight sleeve mesh');me.from_pydata(v.tolist(),[],f.tolist());me.update()
 ob=bpy.data.objects.new('Neutral sleeve deformation',me);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat)
 N,M=P.shape[:2];uv=me.uv_layers.new(name='Rest sleeve coordinates')
 for face in me.polygons:
  face.use_smooth=True
  for l in face.loop_indices:
   idx=me.loops[l].vertex_index
   if idx>=N*M:u=0. if idx==N*M else 1.;q=.5
   else:
    j,k=divmod(idx,M);u=j/(N-1);q=k/M
    # seam UV unwrapping at closing faces
    if k==0 and any(v%M==M-1 for v in face.vertices if v<N*M):q=1.
   uv.data[l].uv=(u,q)
 return ob
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,power,size,color,target):
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
 o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o);o.location=loc;aim(o,target)
 return o
def run():
 args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);out.mkdir(exist_ok=True);quick='--quick' in args
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.03;sc.cycles.max_bounces=8
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.film_transparent=True;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.31,.35,.45,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.24
 cd=bpy.data.cameras.new('Matched orthographic camera');cd.type='ORTHO';cd.ortho_scale=.43;cd.clip_start=.01;cd.clip_end=10.;cam=bpy.data.objects.new('Matched orthographic camera',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
 tgt=(-.03,.07,0)
 key=light('Soft key',(-.25,-.16,.45),9,.31,(1,.91,.78),tgt);rim=light('Cool rim',(.3,.26,.30),7,.20,(.76,.88,1),tgt);fill=light('Fill',(.25,-.25,.12),1.7,.20,(.84,.95,1),tgt)
 mat=cloth()
 for kind,a0 in ([('elbow',90)] if quick else [('elbow',90),('shoulder',75)]):
  s,ang,P=d.rest(kind);w,_,_=d.config(kind);a=np.deg2rad(a0);R,T,disc=d.reference(P,s,w,a)
  # identical camera for all corresponding geometry
  tgt=tuple((R.reshape(-1,3).min(0)+R.reshape(-1,3).max(0))/2)
  cam.location=Vector(tgt)+Vector((.10,-.18,.74));aim(cam,tgt);cd.ortho_scale=.40 if kind=='elbow' else .43
  for mode in (['lbs','dqs','hermite5','reference'] if quick else ['lbs','dqs','average','hermite5','reference','offset_dqs','offset_hermite5']):
   if mode=='reference':Q=R
   elif mode.startswith('offset_'):Q,ok,_=d.pose(P,s,w,a,T,mode[7:],.70*P[:,:,1].max())
   else:Q,ok,_=d.pose(P,s,w,a,T,mode)
   ob=construct(Q,mat)
   res=256 if quick else 384;sc.cycles.samples=24 if quick else 64;sc.cycles.seed=1138;sc.render.resolution_x=res;sc.render.resolution_y=res;sc.render.filepath=str(out/(kind+'_'+mode+'.png'))
   bpy.ops.render.render(write_still=True);print('RENDERED',kind,mode,flush=True);me=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me)
if __name__=='__main__':run()
