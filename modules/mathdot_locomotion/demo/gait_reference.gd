extends "res://reference.gd"
var g:=PackedInt32Array()
var legs:Array[Dictionary]=[]
var enabled:=false
var gait_error:=""
var direction:=Vector3.FORWARD
var stride_scale:=1.0
var playback_rate:=1.0
var limited:=false
var yaw_value:=0.0
var gait_moving:=false
var unreachable:=0
var last_gait_usec:=0
func configure_gait(names:PackedStringArray)->bool:
 var sk:=get_skeleton()
 if sk==null or not is_configured() or names.size()!=8:return false
 var ids:=PackedInt32Array()
 for n in names:
  var b:=sk.find_bone(n)
  if b<0 or b in ids:return false
  ids.append(b)
 if sk.get_bone_parent(ids[1])!=ids[0]:return false
 for i in 2:
  var a:=2+3*i
  if sk.get_bone_parent(ids[a])!=ids[0] or sk.get_bone_parent(ids[a+1])!=ids[a] or sk.get_bone_parent(ids[a+2])!=ids[a+1]:return false
 g=ids
 legs.clear()
 for i in 2:
  var a:=2+3*i
  legs.append({"hip":ids[a],"knee":ids[a+1],"foot":ids[a+2],"pole":Vector3.FORWARD,"contact":false,"locked":false,"releasing":false,"target":Vector3.ZERO,"release_elapsed":0.0,"rotation":Quaternion.IDENTITY,"displayed":false,"last_world":Vector3.ZERO,"last_rotation":Quaternion.IDENTITY})
 enabled=true
 reset_gait()
 return true
func reset_gait()->void:
 yaw_value=0
 unreachable=0
 gait_error=""
 for l in legs:
  l.contact=false
  l.locked=false
  l.releasing=false
  l.displayed=false
func set_gait_enabled(v:bool)->void:
 enabled=v and g.size()==8
 reset_gait()
func is_gait_enabled()->bool:return enabled
func set_leg_poles(left:Vector3,right:Vector3)->bool:
 if legs.size()!=2 or not left.is_finite() or not right.is_finite() or left.length()<1e-5 or right.length()<1e-5:return false
 legs[0].pole=left.normalized()
 legs[1].pole=right.normalized()
 return true
func get_stride_scale()->float:return stride_scale
func get_playback_rate()->float:return playback_rate
func get_gait_speed_limited()->bool:return limited
func get_pelvis_yaw()->float:return yaw_value
func get_gait_error()->String:return gait_error
func get_unreachable_mask()->int:return unreachable
func get_locked_mask()->int:return (1 if legs[0].locked else 0)+(2 if legs[1].locked else 0) if legs.size()==2 else 0
func get_lock_target(side:int)->Vector3:return legs[side].target if side>=0 and side<legs.size() else Vector3.ZERO
func get_direction_weights()->Vector3:
 var d:=Vector3(maxf(0,-direction.z),absf(direction.x),maxf(0,direction.z))
 return d/(d.x+d.y+d.z)
func set_gait_motion(world_velocity:Vector3,nominal:float,left_contact:bool,right_contact:bool)->bool:
 if not enabled or nominal<0 or nominal>20 or not world_velocity.is_finite():return false
 var horizontal:=world_velocity
 horizontal.y=0
 var local:=get_skeleton().global_basis.inverse()*horizontal
 local.y=0
 if local.length()>1e-6:direction=local.normalized()
 var speed:=horizontal.length()
 gait_moving=speed>0.015
 limited=false
 if speed<=0.015:
  playback_rate=1.0 if nominal<0.015 else 0.0
  stride_scale=1.0
 elif nominal<0.015:
  playback_rate=1.0
  stride_scale=1.0
  limited=true
 else:
  var ratio:=speed/nominal
  playback_rate=clampf(sqrt(ratio),0.55,1.55)
  stride_scale=clampf(ratio/playback_rate,0.55,1.4)
  limited=absf(playback_rate*stride_scale-ratio)>1e-6
 legs[0].contact=left_contact
 legs[1].contact=right_contact
 return true
static func find_knee(hip:Vector3,demand:Vector3,pole:Vector3,l1:float,l2:float)->Dictionary:
 var delta:=demand-hip
 var d:=delta.length()
 var axis:=Vector3.DOWN if d<1e-8 else delta/d
 var low:=absf(l1-l2)
 var high:=l1+l2
 var reachable:=d>=low-1e-7 and d<=high+1e-7
 var dis:=clampf(d,maxf(low+1e-7,1e-7),high-1e-7)
 var bend:=pole-axis*pole.dot(axis)
 if bend.length()<1e-7:
  var fallback:=Vector3.RIGHT if absf(axis.x)<0.8 else Vector3.BACK
  bend=fallback-axis*fallback.dot(axis)
 bend=bend.normalized()
 var along:=(l1*l1-l2*l2+dis*dis)/(2*dis)
 return {"knee":hip+axis*along+bend*sqrt(maxf(0,l1*l1-along*along)),"foot":hip+axis*dis,"reachable":reachable}
static func solve_pose(sk:Skeleton3D,pelvis:int,l:Dictionary,target:Vector3,rotation:Quaternion)->bool:
 var parent:=sk.get_bone_global_pose(pelvis)
 var a:=sk.get_bone_pose_position(l.hip)
 var upper:=sk.get_bone_pose_position(l.knee)
 var lower:=sk.get_bone_pose_position(l.foot)
 var hs:=sk.get_bone_pose_scale(l.hip)
 var ks:=sk.get_bone_pose_scale(l.knee)
 if hs.x<=1e-5 or ks.x<=1e-5 or not hs.is_equal_approx(Vector3.ONE*hs.x) or not ks.is_equal_approx(Vector3.ONE*ks.x):return false
 var old_hip:=sk.get_bone_pose_rotation(l.hip)
 var old_knee:=sk.get_bone_pose_rotation(l.knee)
 var result:=find_knee(a,parent.affine_inverse()*target,l.pole,upper.length()*hs.x,lower.length()*hs.x*ks.x)
 var hq:Quaternion=(Quaternion((old_hip*upper).normalized(),(result.knee-a).normalized())*old_hip).normalized()
 var q:Quaternion=(Quaternion((old_knee*lower).normalized(),(hq.inverse()*(result.foot-result.knee)).normalized())*old_knee).normalized()
 sk.set_bone_pose_rotation(l.hip,hq)
 sk.set_bone_pose_rotation(l.knee,q)
 sk.set_bone_pose_rotation(l.foot,(sk.get_bone_global_pose(l.knee).basis.orthonormalized().get_rotation_quaternion().inverse()*rotation).normalized())
 return result.reachable
func _path_before_history(_sk:Skeleton3D)->void:pass
func _path_release_seconds()->float:return 0.08
func _path_pre(_sk:Skeleton3D)->void:pass
func _path_setup(_sk:Skeleton3D,_world:Transform3D,_pelvis_pose:Transform3D,_rotations:Array[Quaternion])->void:pass
func _path_adjust(_side:int,l:Dictionary,target:Vector3,desired:Quaternion,_world_q:Quaternion)->Dictionary:
 return {"contact":l.contact,"swing":false,"target":target,"desired":desired}
func _path_after(_side:int,_actual:Vector3)->void:pass
func _path_support(_sk:Skeleton3D,_world:Transform3D,_dt:float)->void:pass
func _path_retain_previous(_side:int)->bool:return false
func _process_modification_with_delta(dt:float)->void:
 if enabled and dt>0 and legs.size()==2:_path_before_history(get_skeleton())
 super(dt)
 last_gait_usec=0
 if not enabled or dt<=0 or legs.size()!=2:return
 var began:=Time.get_ticks_usec()
 var sk:=get_skeleton()
 _path_pre(sk)
 var pelvis:int=g[0]
 var spine:int=g[1]
 var world:=sk.global_transform
 var world_q:=world.basis.orthonormalized().get_rotation_quaternion()
 var wanted:=-asin(clampf(direction.x,-1,1))*0.72 if gait_moving else 0.0
 yaw_value+=(wanted-yaw_value)*(1-exp(-10*dt))
 var yaw:=Quaternion(Vector3.UP,yaw_value)
 var pelvis_pose:=sk.get_bone_global_pose(pelvis)
 var spine_q:=sk.get_bone_global_pose(spine).basis.orthonormalized().get_rotation_quaternion()
 var planned:Array[Vector3]=[]
 var rotations:Array[Quaternion]=[]
 for l in legs:
  var f:=sk.get_bone_global_pose(l.foot)
  var neutral:=pelvis_pose.origin+sk.get_bone_global_rest(l.foot).origin-sk.get_bone_global_rest(pelvis).origin
  var longitudinal:=neutral.z-f.origin.z
  planned.append(Vector3(f.origin.x,f.origin.y,neutral.z)+direction*(longitudinal*stride_scale))
  rotations.append((yaw*f.basis.orthonormalized().get_rotation_quaternion()).normalized())
 var parent:=sk.get_bone_parent(pelvis)
 var pq:=Quaternion.IDENTITY if parent<0 else sk.get_bone_global_pose(parent).basis.orthonormalized().get_rotation_quaternion()
 sk.set_bone_pose_rotation(pelvis,(pq.inverse()*yaw*pq*sk.get_bone_pose_rotation(pelvis)).normalized())
 var after:=sk.get_bone_global_pose(pelvis).basis.orthonormalized().get_rotation_quaternion()
 sk.set_bone_pose_rotation(spine,(after.inverse()*spine_q).normalized())
 _path_setup(sk,world,pelvis_pose,rotations)
 _path_support(sk,world,dt)
 unreachable=0
 for side in 2:
  var l:=legs[side]
  var target:=world*planned[side]
  var desired:=rotations[side]
  var override:=_path_adjust(side,l,target,desired,world_q)
  target=override.target
  desired=override.desired
  var contact:bool=override.contact
  if contact and not l.locked:
   l.locked=true
   l.releasing=false
   l.target=l.last_world if _path_retain_previous(side) and l.displayed else target
   l.rotation=l.last_rotation if _path_retain_previous(side) and l.displayed else (world_q*desired).normalized()
  if not contact and l.locked:
   l.locked=false
   l.releasing=not override.swing
   l.release=l.target
   l.release_elapsed=0.0
  if l.locked:
   target=l.target
   desired=(world_q.inverse()*l.rotation).normalized()
  elif l.releasing:
   l.release_elapsed+=dt
   var s:=clampf(l.release_elapsed/_path_release_seconds(),0,1)
   var w:=s*s*(3-2*s)
   target=l.release.lerp(target,w)
   desired=(world_q.inverse()*l.rotation).slerp(desired,w).normalized()
   if s>=1:l.releasing=false
  var feasible:=solve_pose(sk,pelvis,l,world.affine_inverse()*target,desired)
  if not feasible and l.locked:unreachable|=1<<side
  var displayed:=sk.get_bone_global_pose(l.foot)
  l.last_world=world*displayed.origin
  l.last_rotation=(world_q*displayed.basis.orthonormalized().get_rotation_quaternion()).normalized()
  l.displayed=true
  _path_after(side,l.last_world)
 gait_error="retained contact unreachable" if unreachable else ""
 last_gait_usec=Time.get_ticks_usec()-began

