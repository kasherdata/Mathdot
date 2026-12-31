"""Independent actual Blender glTF import evaluated original geometry; no source material rendering.
Export only transient numeric samples for parity check; no original texture/asset redistribution.
"""
import bpy,numpy as np,sys
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
for path in args[1:]:
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.gltf(filepath=path)
 sc=bpy.context.scene;objs=[o for o in sc.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)];arm=[o for o in sc.objects if o.type=='ARMATURE']
 print('IMPORT',Path(path).stem,len(objs),len(arm),'fps',sc.render.fps,sc.render.fps_base)
 for a in arm:
  ad=a.animation_data;print('ACTION',a.name,'active',ad.action.name if ad and ad.action else None,'tracks',[(t.name,t.mute,[(s.action.name,s.frame_start,s.frame_end,s.action_frame_start,s.action_frame_end) for s in t.strips]) for t in ad.nla_tracks] if ad else [],flush=True)
 # Cesium single clip, Fox first active imported clip (parity chooses nearest explicit reference).
 for frame in [0,1,12,24]:
  sc.frame_set(frame);d=bpy.context.evaluated_depsgraph_get();vs=[]
  for ob in objs:
   ev=ob.evaluated_get(d);me=ev.to_mesh();vs.extend([tuple(ev.matrix_world@v.co) for v in me.vertices]);ev.to_mesh_clear()
  np.save(str(Path(args[0])/(Path(path).stem+'_frame%d.npy'%frame)),np.asarray(vs))
  print('BLENDER FRAME',Path(path).stem,frame,len(vs),flush=True)
