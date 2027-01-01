extends RefCounted
const F=preload("res://fixture.gd")
const G=preload("res://gait_fixture.gd")
const B=preload("res://contact_baker.gd")
const STOP_OFFSET=Vector3(0,0,-0.15)
static func library()->AnimationLibrary:
 var lib:=G.library()
 for side in ["l","r"]:
  for type in ["start","turn"]:
   var source:=lib.get_animation("walk").duplicate(true) as Animation
   source.loop_mode=Animation.LOOP_NONE
   lib.add_animation(type+"_"+side,source)
  var stop:=lib.get_animation("idle").duplicate(true) as Animation
  stop.loop_mode=Animation.LOOP_NONE
  for tr in stop.get_track_count():
   if stop.track_get_type(tr)==Animation.TYPE_POSITION_3D and stop.track_get_path(tr)==NodePath("Skeleton:pelvis"):
    for k in stop.track_get_key_count(tr):
     var t:=stop.track_get_key_time(tr,k)/stop.length
     var v:Vector3=stop.track_get_key_value(tr,k)
     stop.track_set_key_value(tr,k,v+STOP_OFFSET*(t*t*(3-2*t)))
  lib.add_animation("stop_"+side,stop)
 return lib
static func add_actor(parent:Node,reference:bool,tree_mode:bool,lib:AnimationLibrary,mesh:ArrayMesh=null,skin:Skin=null,motion_mode:bool=false)->Dictionary:
 var r:=F.add_rig(parent,reference,tree_mode,lib,mesh,skin,PackedStringArray(F.NAMES),true,true,motion_mode)
 if r.is_empty():return r
 if not r.mod.call("configure_gait",PackedStringArray(G.GAIT_NAMES)):return {}
 r.mod.call("set_path_enabled",true)
 if tree_mode:
  r.tree.active=false
  var blend:=AnimationNodeBlendTree.new()
  var target:=AnimationNodeAnimation.new()
  target.animation="idle"
  var seek:=AnimationNodeTimeSeek.new()
  blend.add_node("target",target)
  blend.add_node("seek",seek)
  blend.connect_node("seek",0,"target")
  blend.connect_node("output",0,"seek")
  r.tree.tree_root=blend
  r.tree.active=true
  r.target_node=target
 return r
static func metadata(sk:Skeleton3D,lib:AnimationLibrary)->Dictionary:
 var out:Dictionary={}
 for c in 4:out[F.CLIPS[c]]=G.metadata(sk,lib,c)
 for side in ["l","r"]:
  for action in ["start","turn","stop"]:
   var name_value:String=action+"_"+side
   var nominal:=0.0 if action=="stop" else 1.3
   out[name_value]=B.bake(sk,lib.get_animation(name_value),"Skeleton",PackedStringArray(["foot_l","foot_r"]),nominal,120.0,0.045,0.75,true)
 return out
static func seek_sample(r:Dictionary,name_value:String,time:float)->void:
 if r.tree_mode:
  r.target_node.animation=name_value
  r.tree.set("parameters/seek/seek_request",time)
  r.tree.advance(0.0)
 else:
  if r.player.current_animation!=StringName(name_value):r.player.play(name_value,0.0)
  r.player.seek(time,true)
static func trajectory(t:float,angle:float)->Dictionary:
 var forward:=Vector3.FORWARD
 var sideways:=Vector3.RIGHT
 var pos:=Vector3.ZERO
 var v:=Vector3.ZERO
 var intent:=Vector3.ZERO
 var yaw:=0.0
 var speed:=1.4
 if t>=0.25:
  var a:=clampf(t-0.25,0,0.70)
  pos+=forward*(speed*a)
  if t<0.95:v=forward*speed;intent=v
 if t>=0.95:
  var b:=clampf(t-0.95,0,0.65)
  pos+=sideways*(speed*b)
  if t<1.60:v=sideways*speed;intent=v
 if t>=1.60:
  var d:=clampf(t-1.60,0,0.35)
  pos+=sideways*(speed*d-2*d*d)
  v=sideways*maxf(0,speed-4*d)
 if t>=2.30:yaw=1.8
 var dir:=Quaternion(Vector3.UP,yaw)*forward
 if t>=3.05:
  var a:=clampf(t-3.05,0,0.55)
  pos+=dir*(1.2*a)
  if t<3.60:v=dir*1.2;intent=v
 if t>=3.60:
  var d:=clampf(t-3.60,0,0.3)
  pos+=dir*(1.2*d-2*d*d)
  v=dir*maxf(0,1.2-4*d)
 var q:=Quaternion(Vector3.UP,angle)
 return {"p":q*pos,"v":q*v,"intent":q*intent,"yaw":yaw+angle,"face":Quaternion(Vector3.UP,yaw+angle)*forward}
static func driver(r:Dictionary,state:Dictionary,lib:AnimationLibrary,metas:Dictionary,game:Dictionary,dt:float,available:int,brake:float=4.0)->Dictionary:
 var m:SkeletonModifier3D=r.mod
 # Caller has already applied the authoritative pose for the current frame.
 var ok:bool=m.call("set_path_motion",r.actor.position,game.v,game.intent,game.face,dt,available,brake)
 if not ok:return {"ok":false}
 var name_value:String=m.call("get_path_clip")
 var mode:int=m.call("get_path_mode")
 var rev:int=m.call("get_path_revision")
 var changed:bool=rev!=state.rev
 if changed:
  if state.rev>=0:m.call("begin_transition",0.12)
  state.rev=rev
  state.name=name_value
  state.time=float(m.call("get_path_phase"))*lib.get_animation(name_value).length
  state.phase_start=state.time
 var meta:Resource=metas[name_value]
 var duration:float=lib.get_animation(name_value).length
 var nominal:float=meta.nominal_speed
 m.call("set_gait_motion",game.v,nominal,false,false)
 var rate:float=m.call("get_playback_rate")
 var step_progress:float=m.call("get_path_step_progress")
 var stop_progress:float=m.call("get_stop_progress")
 if m.call("is_special_path_clip") and mode in [2,4]:
  state.time=step_progress*duration
 elif m.call("is_special_path_clip") and mode==3:
  state.time=stop_progress*duration
 elif mode==4:
  state.time=fposmod(state.phase_start+step_progress*duration*0.36,duration)
 else:
  state.time=fposmod(state.time+dt*rate,duration)
 var mask:int=meta.contact_mask(state.time)
 # At idle both feet remain planted.
 if mode==0:mask=3
 m.call("set_gait_motion",game.v,nominal,bool(mask&1),bool(mask&2))
 if mode==3:m.call("set_stop_clip_sample",stop_progress,STOP_OFFSET if name_value.begins_with("stop_") else Vector3.ZERO)
 seek_sample(r,name_value,state.time)
 var source_root:Vector3=r.sk.get_bone_pose_position(0)
 r.sk.advance(dt)
 return {"ok":true,"mode":mode,"clip":name_value,"rev":rev,"phase":state.time/duration,"changed":changed,"mask":mask,"source_root":source_root}

