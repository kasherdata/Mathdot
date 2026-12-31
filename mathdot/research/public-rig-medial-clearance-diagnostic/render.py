"""Neutral CPU Cycles presentation of actual source-asset LBS vs hypothetical pivot shifts.
No original textures or excluded trademarks; derived visual geometry under stated CC attribution.
"""
import bpy,numpy as np,sys
from pathlib import Path
from mathutils import Vector
def coord(P):
 q=P[..., [0,2,1]].copy();q[...,1]*=-1;return q
def mat(heat=False):
 m=bpy.data.materials.new('Displacement heatmap' if heat else 'Neutral matte clay');m.use_nodes=True;t=m.node_tree;bs=t.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(.24,.40,.47,1);bs.inputs['Roughness'].default_value=.55;bs.inputs['Specular IOR Level'].default_value=.30
 if heat:
  n=t.nodes.new('ShaderNodeVertexColor');n.layer_name='Displacement';t.links.new(n.outputs['Color'],bs.inputs['Base Color'])
  # small emission for readability, not physical material
  t.links.new(n.outputs['Color'],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.16
 return m
def construct(V,F,diff,heat,smooth):
 me=bpy.data.meshes.new('Public asset geometry, neutral material');me.from_pydata(V.tolist(),[],F.tolist());me.update()
 ob=bpy.data.objects.new('Neutral derived geometry',me);bpy.context.collection.objects.link(ob);ob.data.materials.append(mat(heat))
 for p in me.polygons:p.use_smooth=smooth
 if heat:
  a=me.color_attributes.new(name='Displacement',type='FLOAT_COLOR',domain='POINT')
  v=np.clip(diff/.01,0,1)
  # blue -> cyan -> yellow -> red. source normalization: 1%=red.
  colors=np.array([[.035,.13,.30],[.035,.52,.58],[.93,.68,.06],[.93,.045,.015]])
  x=v*3;lo=np.minimum(2,x.astype(int));t=(x-lo)[:,None];C=(1-t)*colors[lo]+t*colors[lo+1];a.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype(np.float32).ravel())
 return ob
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,location,e,size,color,target):
 d=bpy.data.lights.new(name,'AREA');d.energy=e;d.shape='DISK';d.size=size;d.color=color;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=location;aim(o,target);return o
def run():
 args=sys.argv[sys.argv.index('--')+1:];p=Path(args[0]);out=Path(args[1]);out.mkdir(exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=64;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.025
 sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.film_transparent=True;sc.render.resolution_percentage=100;sc.render.resolution_x=384;sc.render.resolution_y=384;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.35,.39,.43,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.3
 cd=bpy.data.cameras.new('Matched orthographic camera');cd.type='ORTHO';cd.clip_start=.001;cd.clip_end=50
 cam=bpy.data.objects.new('Diagnostic camera',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
 key=light('Soft key',(1.2,-1.2,1.6),90,.9,(1,.92,.82),(0,0,0));rim=light('Cool rim',(-1.1,.9,1.1),75,.7,(.73,.85,1),(0,0,0));fill=light('Fill',(-.6,-1.0,.4),20,.5,(.88,.97,1),(0,0,0))
 for name in ['CesiumMan','Fox']:
  d=np.load(p/(name+'_visual.npz'));scale=float(d['scale']);A=coord(d['source'])/scale;B=coord(d['modified'])/scale;F=d['faces'];dif=d['diff']
  center=(A.min(0)+A.max(0))/2;A-=center;B-=center;joint=coord(d['joint_orig'])/scale-center
  print('VISUAL',name,str(d['anim']),str(d['node']),float(d['time']),'max displacement per mille',dif.max()*1000,flush=True)
  # Show side/three-quarter view, and same crop at affected joint.
  for view in ['whole','zoom']:
   tgt=np.zeros(3) if view=='whole' else joint
   cam.location=Vector(tgt)+Vector((1.7,-.65,.45) if name=='CesiumMan' else (-1.7,-.40,.30));aim(cam,tgt)
   cd.ortho_scale=1.10*np.linalg.norm(np.ptp(A,axis=0)) if view=='whole' else .29
   for mode in ['authored','medial','heat']:
    ob=construct(A if mode=='authored' else B,F,dif,mode=='heat',name=='CesiumMan')
    sc.cycles.seed=1129;sc.render.filepath=str(out/(name+'_'+view+'_'+mode+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',name,view,mode,flush=True);me=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me)
if __name__=='__main__':run()
