extends "res://gait_reference.gd"
const IDLE=0
const CRUISE=1
const START=2
const STOP=3
const TURN=4
const CLIP_NAMES=["idle","walk","run","sprint","start_l","start_r","stop_l","stop_r","turn_l","turn_r"]
var path_enabled:=false
var path_error:=""
var mode:=IDLE
var clip:=0
var revision:=0
var step_serial:=0
var free_side:=0
var alternate:=0
var turn_left:=0
var stop_steps_left:=0
var stop_step_elapsed:=0.0
var land_l:=0.0
var land_r:=0.5
var initialized:=false
var has_stop:=false
var special:=false
var phase:=0.0
var elapsed:=0.0
var duration:=0.2
var stop_duration:=0.2
var phase_l:=0.65
var phase_r:=0.15
var heading:=Vector3.FORWARD
var step_direction:=Vector3.FORWARD
var plan_direction:=Vector3.FORWARD
var cruise_direction:=Vector3.FORWARD
var stop_target:=Vector3.ZERO
var path_position:=Vector3.ZERO
var path_velocity:=Vector3.ZERO
var path_intent:=Vector3.ZERO
var seen_step:=-1
var start_point:=Vector3.ZERO
var goal:=Vector3.ZERO
var last_point:=Vector3.ZERO
var start_rotation:=Quaternion.IDENTITY
var goal_rotation:=Quaternion.IDENTITY
var swing_initialized:=false
var heading_sampled:=false
var previous_heading:=0.0
var heading_offset:=0.0
var support_offset:=Vector3.ZERO
var last_delta:=0.0
var stop_sample_set:=false
var stop_sample_progress:=0.0
var stop_end_offset:=Vector3.ZERO
static func planar(v:Vector3)->Vector3:return Vector3(v.x,0,v.z)
static func planar_unit(v:Vector3)->Vector3:
 var p:=planar(v)
 return p.normalized() if p.length()>1e-9 else Vector3.FORWARD
static func choose(mask:int,prefer:int)->int:return 1 if mask==1 else 0 if mask==2 else prefer
static func base_clip(speed:float)->int:return 0 if speed<0.04 else 1 if speed<1.9 else 2 if speed<3.6 else 3
static func optional_clip(c:int,available:int)->bool:return c>=4 and bool(available&(1<<(c-4)))
static func smooth_path(s:float)->float:
 s=clampf(s,0,1)
 return s*s*(3-2*s)
func reset_path()->void:
 mode=IDLE
 clip=0
 revision=0
 step_serial=0
 free_side=0
 alternate=0
 turn_left=0
 stop_steps_left=0
 stop_step_elapsed=0
 initialized=false
 has_stop=false
 special=false
 phase=0
 elapsed=0
 duration=0.2
 stop_duration=0.2
 heading=Vector3.FORWARD
 plan_direction=Vector3.FORWARD
 cruise_direction=Vector3.FORWARD
 seen_step=-1
 swing_initialized=false
 heading_sampled=false;heading_offset=0.0;support_offset=Vector3.ZERO
 stop_sample_set=false
 path_error=""
func set_path_enabled(value:bool)->void:
 if value and not enabled:
  path_error="Enable gait first."
  return
 path_enabled=value
 reset_path()
func is_path_enabled()->bool:return path_enabled
func set_path_phase_hints(left:float,right:float,left_landing:float=0.0,right_landing:float=0.5)->bool:
 if not is_finite(left) or not is_finite(right) or left<0 or left>=1 or right<0 or right>=1 or not is_finite(left_landing) or not is_finite(right_landing) or left_landing<0 or left_landing>=1 or right_landing<0 or right_landing>=1:return false
 phase_l=left;phase_r=right;land_l=left_landing;land_r=right_landing
 return true
func request_clip(c:int,p:float,force:bool=false)->void:
 if clip!=c or force:
  clip=c
  phase=p
  revision+=1
 special=clip>=4
func begin_step(m:int,dir:Vector3,speed:float,mask:int,available:int,prefer:int)->void:
 mode=m
 elapsed=0
 step_direction=planar_unit(dir)
 free_side=choose(mask,prefer)
 alternate=1-free_side
 step_serial+=1
 duration=0.24 if m==TURN else clampf(0.40/maxf(speed,0.5),0.11,0.24)
 var sc:=(8 if m==TURN else 4)+free_side
 if optional_clip(sc,available):request_clip(sc,0,true)
 else:request_clip(1 if m==TURN else maxi(1,base_clip(speed)),phase_l if free_side==0 else phase_r,true)
func get_path_clip()->String:return CLIP_NAMES[clip]
func get_path_revision()->int:return revision
func get_path_mode()->int:return mode
func get_path_phase()->float:return phase
func is_special_path_clip()->bool:return special
func get_path_step_foot()->int:return free_side if mode==START or mode==TURN or mode==STOP else -1
func get_path_step_serial()->int:return step_serial
func get_path_step_progress()->float:return clampf((stop_step_elapsed if mode==STOP else elapsed)/maxf(duration,1e-6),0,1)
func get_path_step_duration()->float:return duration
func get_path_step_target()->Vector3:return goal
func get_predicted_stop()->Vector3:return stop_target
func get_stop_duration()->float:return stop_duration
func get_stop_progress()->float:return clampf(elapsed/maxf(stop_duration,1e-6),0,1) if has_stop else 0.0
func get_stop_prediction_error()->float:return planar(path_position-stop_target).length() if has_stop else 0.0
func get_path_error()->String:return path_error
func set_stop_clip_sample(progress:float,end_offset:Vector3)->bool:
 if not path_enabled or mode!=STOP or not is_finite(progress) or progress<0 or progress>1 or not end_offset.is_finite() or end_offset.length()>1:return false
 stop_sample_progress=progress
 stop_end_offset=planar(end_offset)
 stop_sample_set=true
 return true
func set_path_motion(pos:Vector3,velocity:Vector3,intent:Vector3,facing:Vector3,dt:float,available:int=0,brake:float=8.0)->bool:
 if not path_enabled or not enabled or not pos.is_finite() or not velocity.is_finite() or not intent.is_finite() or not facing.is_finite() or not is_finite(dt) or dt<=0 or dt>0.25 or not is_finite(brake) or brake<0.5 or brake>50 or planar(facing).length()<1e-6 or available<0 or available>63 or velocity.length()>50 or intent.length()>50:
  path_error="invalid path motion"
  return false
 last_delta=dt
 path_position=pos
 path_velocity=velocity
 path_intent=intent
 stop_sample_set=false
 path_error=""
 var speed:=planar(velocity).length()
 var desired:=planar(intent).length()
 var face:=planar_unit(facing)
 var mask:=get_locked_mask()
 if not initialized:
  heading=face
  initialized=true
 if desired>0.04:plan_direction=planar_unit(intent)
 elif speed>0.04:plan_direction=planar_unit(velocity)
 if mode==START:
  if desired<0.04:mode=CRUISE
  elif get_path_step_progress()<1:
   if step_direction.dot(plan_direction)<0.25:begin_step(START,plan_direction,desired,mask,available,free_side)
   elapsed=minf(duration,elapsed+dt)
   return true
  else:
   mode=CRUISE
   heading=face
   cruise_direction=plan_direction
   request_clip(base_clip(maxf(speed,desired)),land_l if free_side==0 else land_r,true)
 if mode==TURN:
  if desired>0.04:
   begin_step(START,plan_direction,desired,mask,available,free_side)
   elapsed=minf(duration,dt)
   return true
  if get_path_step_progress()<1:
   elapsed=minf(duration,elapsed+dt)
   return true
  if turn_left>1:
   turn_left-=1
   begin_step(TURN,face,0,mask,available,1-free_side)
   elapsed=minf(duration,dt)
   return true
  turn_left=0
  mode=IDLE
  heading=face
  request_clip(0,0)
 if mode==STOP:
  if desired>0.04:
   begin_step(START,plan_direction,desired,mask,available,alternate)
   elapsed=minf(duration,dt)
   return true
  if get_path_step_progress()<1:
   stop_step_elapsed=minf(duration,stop_step_elapsed+dt)
   elapsed+=dt
   return true
  if stop_steps_left>1:
   stop_steps_left-=1
   free_side=1-free_side
   alternate=1-free_side
   step_serial+=1
   duration=0.18
   stop_step_elapsed=minf(duration,dt)
   elapsed+=dt
   return true
  if elapsed<stop_duration or speed>0.04:
   elapsed+=dt
   return true
  mode=IDLE
  heading=face
  request_clip(0,0)
 if desired>0.04:
  if mode==IDLE:
   begin_step(START,plan_direction,desired,mask,available,alternate)
   elapsed=minf(duration,dt)
  elif mode==CRUISE and cruise_direction.dot(plan_direction)<0.5:
   begin_step(START,plan_direction,desired,mask,available,alternate)
   duration=minf(duration,0.16)
   elapsed=minf(duration,dt)
  else:
   mode=CRUISE
   heading=face
   cruise_direction=plan_direction
   request_clip(base_clip(maxf(speed,desired)),0)
  return true
 if mode==CRUISE or speed>0.04:
  mode=STOP
  elapsed=0
  stop_target=pos+planar(velocity)*(speed/(2*brake))
  stop_duration=maxf(0.12,speed/brake)
  has_stop=true
  free_side=choose(mask,alternate)
  stop_steps_left=2
  stop_step_elapsed=0
  duration=clampf(stop_duration*0.7,0.12,0.28)
  step_serial+=1
  var sc:=6+free_side
  if optional_clip(sc,available):request_clip(sc,0,true)
  else:request_clip(maxi(1,base_clip(speed)),0)
  return true
 var delta:=atan2(heading.cross(face).y,heading.dot(face))
 if absf(delta)>0.60:
  turn_left=2
  begin_step(TURN,face,0,mask,available,1 if delta>0 else 0)
  elapsed=minf(duration,dt)
  return true
 mode=IDLE
 request_clip(0,0)
 return true
func _path_before_history(sk:Skeleton3D)->void:
 if path_enabled and mode==STOP and stop_sample_set:
  sk.set_bone_pose_position(g[0],sk.get_bone_pose_position(g[0])-stop_end_offset*smooth_path(stop_sample_progress))
func _path_release_seconds()->float:return 0.14 if path_enabled else 0.08
func _path_pre(sk:Skeleton3D)->void:
 if path_enabled:
  var forward:=sk.global_basis.orthonormalized().get_rotation_quaternion()*Vector3.FORWARD
  var angle:=atan2(forward.x,forward.z)
  var change:=wrapf(angle-previous_heading,-PI,PI) if heading_sampled else 0.0
  if absf(change)>0.25:heading_offset=wrapf(heading_offset-change,-PI,PI)
  else:heading_offset=move_toward(heading_offset,0.0,6.0*maxf(last_delta,0.0))
  heading_sampled=true;previous_heading=angle
  var parent:=sk.get_bone_parent(g[0])
  var pq:=Quaternion.IDENTITY if parent<0 else sk.get_bone_global_pose(parent).basis.orthonormalized().get_rotation_quaternion()
  sk.set_bone_pose_rotation(g[0],(pq.inverse()*Quaternion(Vector3.UP,heading_offset)*pq*sk.get_bone_pose_rotation(g[0])).normalized())
func _path_setup(sk:Skeleton3D,world:Transform3D,pelvis_pose:Transform3D,rotations:Array[Quaternion])->void:
 var stepping:=path_enabled and get_path_step_foot()>=0
 if stepping and seen_step!=step_serial:
  var l:=legs[free_side]
  var f:=sk.get_bone_global_pose(l.foot)
  var neutral:=pelvis_pose.origin+sk.get_bone_global_rest(l.foot).origin-sk.get_bone_global_rest(g[0]).origin
  neutral.y=f.origin.y
  start_point=l.target if l.locked else l.last_world if l.displayed else world*f.origin
  goal=world*neutral
  if mode==START:goal+=step_direction*minf(0.95,planar(path_intent).length()*duration+clampf(planar(path_intent).length()*0.22,0.12,0.36))
  if mode==STOP:goal+=planar(stop_target-path_position)
  goal.y=start_point.y
  var world_q:=world.basis.orthonormalized().get_rotation_quaternion()
  start_rotation=l.rotation if l.locked else l.last_rotation if l.displayed else (world_q*f.basis.orthonormalized().get_rotation_quaternion()).normalized()
  goal_rotation=(world_q*rotations[free_side]).normalized()
  seen_step=step_serial
  swing_initialized=true
 if not stepping:swing_initialized=false
func _path_adjust(side:int,l:Dictionary,target:Vector3,desired:Quaternion,world_q:Quaternion)->Dictionary:
 if not path_enabled or get_path_step_foot()<0:return {"contact":l.contact,"swing":false,"target":target,"desired":desired}
 var p:=get_path_step_progress()
 var swing:=side==free_side
 var contact:=not swing or p>=1.0
 if swing:
  var w:=smooth_path(p)
  target=start_point.lerp(goal,w)+Vector3.UP*(sin(PI*p)*0.12)
  desired=(world_q.inverse()*start_rotation.slerp(goal_rotation,w)).normalized()
  last_point=target
  if not contact:
   l.locked=false
   l.releasing=false
 return {"contact":contact,"swing":swing,"target":target,"desired":desired}
func _path_after(side:int,actual:Vector3)->void:
 if path_enabled and get_path_step_foot()==side:last_point=actual


func _path_retain_previous(side:int)->bool:return path_enabled and get_path_step_foot()>=0 and side!=free_side
func _path_support(sk:Skeleton3D,world:Transform3D,dt:float)->void:
 var target_offset:=Vector3.ZERO
 if path_enabled and mode==START:
  var support:=legs[1-free_side]
  if support.locked or support.displayed:
   var pp:=sk.get_bone_global_pose(g[0])
   var goal_local:Vector3=world.affine_inverse()*(support.target if support.locked else support.last_world)
   var diff:Vector3=pp.affine_inverse()*goal_local-sk.get_bone_pose_position(support.hip)
   var hs:=sk.get_bone_pose_scale(support.hip).x
   var ks:=sk.get_bone_pose_scale(support.knee).x
   var reach:=sk.get_bone_pose_position(support.knee).length()*hs+sk.get_bone_pose_position(support.foot).length()*hs*ks
   var d:float=diff.length()
   if d>reach-0.04 and d>1e-6:target_offset=(pp.basis*(diff.normalized()*clampf(d-reach+0.04,0.0,0.08))).limit_length(0.08)
 support_offset=support_offset.move_toward(target_offset,1.6*dt)
 if path_enabled and support_offset.length_squared()>1e-12:
  var parent:=sk.get_bone_parent(g[0])
  var offset:=support_offset if parent<0 else sk.get_bone_global_pose(parent).basis.inverse()*support_offset
  sk.set_bone_pose_position(g[0],sk.get_bone_pose_position(g[0])+offset)
