extends SkeletonModifier3D
# Independent stock-engine reference. Not the native runtime.
var arms=[{},{}]
var unreachable_mask:int=0
var last_error:String=""
func configure_arm(side:int,bones:PackedStringArray,pole:Vector3)->bool:
 var sk:=get_skeleton()
 var ids:Array[int]=[]
 for n in bones:ids.append(sk.find_bone(n))
 if ids.size()!=3 or ids.has(-1):return false
 arms[side]={"bones":ids,"pole":pole.normalized(),"digits":{},"requested":false,"target":Transform3D.IDENTITY}
 return true
func configure_digit(side:int,finger:int,bones:PackedStringArray,axes:PackedVector3Array,angles:Vector3)->bool:
 var ids:Array[int]=[]
 for n in bones:ids.append(get_skeleton().find_bone(n))
 if ids.size()!=3 or ids.has(-1):return false
 arms[side].digits[finger]={"bones":ids,"axes":axes,"angles":angles}
 return true
func set_grip_target(side:int,target:Transform3D)->bool:
 if arms[side].is_empty():return false
 arms[side].target=target
 arms[side].requested=true
 return true
func clear_grip(side:int)->void:arms[side].requested=false
func get_unreachable_mask()->int:return unreachable_mask
func get_last_error()->String:return last_error
func _process_modification_with_delta(_dt:float)->void:
 var sk:=get_skeleton()
 unreachable_mask=0
 for side in 2:
  var a:Dictionary=arms[side]
  if a.is_empty() or not a.requested:continue
  var upper:int=a.bones[0]
  var lower:int=a.bones[1]
  var wrist:int=a.bones[2]
  var p:Transform3D=sk.get_bone_global_pose(sk.get_bone_parent(upper))
  var target:Transform3D=sk.global_transform.affine_inverse()*a.target
  var shoulder:Vector3=sk.get_bone_pose_position(upper)
  var u:Vector3=sk.get_bone_pose_position(lower)
  var v:Vector3=sk.get_bone_pose_position(wrist)
  var delta:Vector3=p.affine_inverse()*target.origin-shoulder
  var distance:=delta.length()
  var l1:=u.length()
  var l2:=v.length()
  if distance>l1+l2-0.0000001 or distance<sqrt(l1*l1+l2*l2+2*l1*l2*cos(deg_to_rad(160)))+0.0000001:
   unreachable_mask|=1<<side
   continue
  var direction:=delta/distance
  var pole:Vector3=(a.pole-direction*a.pole.dot(direction)).normalized()
  if pole.length_squared()<0.5:
   unreachable_mask|=1<<side
   continue
  var along:float=(l1*l1-l2*l2+distance*distance)/(2*distance)
  var elbow:=shoulder+direction*along+pole*sqrt(maxf(0,l1*l1-along*along))
  var q1:=sk.get_bone_pose_rotation(upper)
  var q2:=sk.get_bone_pose_rotation(lower)
  var new1:Quaternion=(Quaternion((q1*u).normalized(),(elbow-shoulder).normalized())*q1).normalized()
  var desired:Vector3=new1.inverse()*(shoulder+delta-elbow)
  var new2:Quaternion=(Quaternion((q2*v).normalized(),desired.normalized())*q2).normalized()
  sk.set_bone_pose_rotation(upper,new1)
  sk.set_bone_pose_rotation(lower,new2)
  var gq:=sk.get_bone_global_pose(lower).basis.orthonormalized().get_rotation_quaternion()
  sk.set_bone_pose_rotation(wrist,(gq.inverse()*target.basis.orthonormalized().get_rotation_quaternion()).normalized())
  for d in a.digits.values():
   for i in 3:
    var bone:int=d.bones[i]
    sk.set_bone_pose_rotation(bone,(sk.get_bone_rest(bone).basis.get_rotation_quaternion()*Quaternion(d.axes[i],d.angles[i])).normalized())
