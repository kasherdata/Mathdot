extends RefCounted
const F=preload("res://fixture.gd")
const P=preload("res://path_fixture.gd")
const G=preload("res://gait_fixture.gd")
const B=preload("res://motion_baker.gd")
const Contact=preload("res://contact_baker.gd")
static func retimed(source:Animation,ratio:float)->Animation:
 var clip:=Animation.new()
 clip.length=source.length*ratio
 clip.loop_mode=source.loop_mode
 for tr in source.get_track_count():
  var typ:=source.track_get_type(tr)
  var dst:=clip.add_track(typ)
  clip.track_set_path(dst,source.track_get_path(tr))
  for i in source.track_get_key_count(tr):
   var time:=source.track_get_key_time(tr,i)*ratio
   var value=source.track_get_key_value(tr,i)
   if typ==Animation.TYPE_POSITION_3D:clip.position_track_insert_key(dst,time,value)
   elif typ==Animation.TYPE_ROTATION_3D:clip.rotation_track_insert_key(dst,time,value)
   elif typ==Animation.TYPE_SCALE_3D:clip.scale_track_insert_key(dst,time,value)
 return clip
static func library()->AnimationLibrary:
 var lib:=P.library()
 lib.add_animation("walk_140",retimed(lib.get_animation("walk"),1.3/1.4))
 lib.add_animation("walk_120",retimed(lib.get_animation("walk"),1.3/1.2))
 var combat:=F.clip_library()
 lib.add_animation("attack",combat.get_animation("attack"))
 lib.add_animation("hit",combat.get_animation("hit"))
 return lib
static func specifications(lib:AnimationLibrary)->Array[Dictionary]:
 var rows:Array[Dictionary]=[]
 for c in 4:
  var name_value:String=F.CLIPS[c]
  rows.append({"name":name_value,"animation":lib.get_animation(name_value),"nominal_velocity":Vector3.FORWARD*G.SPEEDS[c],"eligible":true,"protected":false,"in_place":true})
 for variant in ["walk_140","walk_120"]:
  rows.append({"name":variant,"animation":lib.get_animation(variant),"nominal_velocity":Vector3.FORWARD*(1.4 if variant=="walk_140" else 1.2),"eligible":true,"protected":false,"in_place":true})
 for side in ["l","r"]:
  for action in ["start","turn","stop"]:
   var name_value:String=action+"_"+side
   rows.append({"name":name_value,"animation":lib.get_animation(name_value),"nominal_velocity":Vector3.FORWARD*1.3 if action!="stop" else Vector3.ZERO,"eligible":false,"protected":true,"in_place":action!="stop"})
 for c in ["attack","hit"]:
  rows.append({"name":c,"animation":lib.get_animation(c),"nominal_velocity":Vector3.ZERO,"eligible":false,"protected":true,"in_place":true})
 return rows
static func table(sk:Skeleton3D,lib:AnimationLibrary)->Resource:
 return B.bake(sk,specifications(lib),"Skeleton",PackedStringArray(["pelvis","foot_l","foot_r"]),30.0)
static func contact_metadata(sk:Skeleton3D,lib:AnimationLibrary)->Dictionary:
 var metas:=P.metadata(sk,lib)
 for name_value in ["walk_140","walk_120"]:
  metas[name_value]=Contact.bake(sk,lib.get_animation(name_value),"Skeleton",PackedStringArray(["foot_l","foot_r"]),1.4 if name_value=="walk_140" else 1.2)
 return metas
static func create_actor(parent:Node,reference:bool,tree:bool,lib:AnimationLibrary,mesh:ArrayMesh=null,skin:Skin=null)->Dictionary:
 return P.add_actor(parent,reference,tree,lib,mesh,skin,true)
static func search_direct(table_value:Resource,q:PackedFloat32Array,w:Vector3,required:int=-1)->Dictionary:
 # Independent whole-table reference: direct raw-space difference divided by feature scale.
 var best:=INF
 var row:=-1
 for i in table_value.clips.size():
  if not table_value.flags[i]&1:continue
  if required>=0 and (not table_value.flags[i]&32 or ((table_value.flags[i]>>3)&3)!=required):continue
  var score:=0.0
  for d in 24:
   var delta:float=(float(table_value.features[24*i+d])-float(q[d]))/float(table_value.scales[d])
   score+=delta*delta*float(w[0 if d<9 else 1 if d<18 else 2])
  if score<best or (score==best and (row<0 or i<row)):best=score;row=i
 return {"row":row,"cost":best}
static func driver(r:Dictionary,state:Dictionary,lib:AnimationLibrary,metas:Dictionary,game:Dictionary,dt:float,available:int,now:float,matching:bool)->Dictionary:
 var m:SkeletonModifier3D=r.mod
 if not m.call("set_path_motion",r.actor.global_position,game.v,game.intent,game.face,dt,available,4.0):return {"ok":false}
 var mode:int=m.call("get_path_mode")
 var rev:int=m.call("get_path_revision")
 var clip:String=m.call("get_path_clip")
 var changed:bool=rev!=state.rev
 if changed:
  if state.rev>=0:m.call("begin_transition",0.12)
  state.rev=rev
  state.name=clip
  state.selected=""
  state.time=float(m.call("get_path_phase"))*lib.get_animation(clip).length
  state.phase_start=state.time
  state.generation+=1
 var result:Dictionary={"status":"fallback"}
 if m.call("is_motion_match_pending"):
  result=m.call("poll_motion_match",now,state.generation,state.name,state.time,true,false)
  if result.status=="switch" and matching and mode==1 and (not metas.has(result.clip) or int(metas[result.clip].contact_mask(result.time))!=int(m.call("get_locked_mask"))):
   # Independently confirm the current authored contact resource, not only baked table flags.
   result.status="contact_mismatch"
  if result.status=="switch" and matching and mode==1:
   var candidate_contacts:Resource=metas[result.clip]
   var nominal:float=candidate_contacts.nominal_speed
   var candidate_rate:=clampf(sqrt(game.v.length()/nominal),0.55,1.55) if nominal>0.015 else 1.0
   var remaining:=PackedFloat32Array([candidate_contacts.remaining_contact(0,result.time)/candidate_rate,candidate_contacts.remaining_contact(1,result.time)/candidate_rate])
   if not m.call("can_keep_motion_contacts",game.v,remaining,0.03):result.status="reach_guard"
  if result.status=="switch" and matching and mode==1:
   m.call("begin_transition",0.16)
   state.selected=result.clip
   state.name=result.clip
   state.time=result.time
   state.accepted+=1
   state.last_cost=result.cost
   state.chosen=result.clip
  elif result.status not in ["pending","continue","cooldown","idle"]:
   state.fallbacks+=1
   if matching and mode==1 and not state.selected.is_empty() and metas.has(clip):
    var phase:float=metas[clip].nearest_phase(int(m.call("get_locked_mask")),state.time/lib.get_animation(state.name).length)
    if phase>=0:
     m.call("begin_transition",0.16)
     state.selected=""
     state.name=clip
     state.time=phase*lib.get_animation(clip).length
  state.statuses[result.status]=state.statuses.get(result.status,0)+1
 if matching and mode==1:
  if not state.selected.is_empty():clip=state.selected
  if now>=state.next_query and not m.call("is_motion_match_pending"):
   var trajectory:=PackedVector3Array([game.intent*0.2,game.intent*0.4,game.intent*0.6])
   var q:PackedFloat32Array=m.call("build_motion_query",game.v,trajectory)
   if q.size()==24:
    if m.call("request_motion_match",q,Vector3(0.5,0.7,8),state.name,now,state.generation,true,false,100.0,int(m.call("get_locked_mask"))):
     state.queries+=1;state.next_query=now+0.16
 else:
  state.selected=""
 state.name=clip
 var meta:Resource=metas.get(clip)
 if meta==null:return {"ok":false}
 var duration:float=lib.get_animation(clip).length
 m.call("set_gait_motion",game.v,meta.nominal_speed,false,false)
 var rate:float=m.call("get_playback_rate")
 var step_progress:float=m.call("get_path_step_progress")
 var stop_progress:float=m.call("get_stop_progress")
 if m.call("is_special_path_clip") and mode in [2,4]:state.time=step_progress*duration
 elif m.call("is_special_path_clip") and mode==3:state.time=stop_progress*duration
 elif mode==4:state.time=fposmod(state.phase_start+step_progress*duration*0.36,duration)
 elif result.status!="switch":state.time=fposmod(state.time+dt*rate,duration)
 var mask:int=meta.contact_mask(state.time)
 if mode==0:mask=3
 m.call("set_gait_motion",game.v,meta.nominal_speed,bool(mask&1),bool(mask&2))
 if mode==3:m.call("set_stop_clip_sample",stop_progress,P.STOP_OFFSET if clip.begins_with("stop_") else Vector3.ZERO)
 P.seek_sample(r,clip,state.time)
 r.sk.advance(dt)
 return {"ok":true,"mode":mode,"clip":clip,"status":result.status}
static func new_state()->Dictionary:
 return {"rev":-1,"name":"idle","selected":"","time":0.0,"phase_start":0.0,"generation":0,"next_query":0.0,"queries":0,"accepted":0,"fallbacks":0,"last_cost":0.0,"chosen":"","statuses":{}}

