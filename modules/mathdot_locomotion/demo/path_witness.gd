extends SkeletonModifier3D
var is_plant:=true
var enabled_witness:=true
var count:=0
func _process_modification_with_delta(dt:float)->void:
 if dt<=0 or not enabled_witness:return
 var sk:=get_skeleton()
 if is_plant:
  # Fixture only: existing uneven-ground modifier would run here. Rotation witness doesn't move ankle.
  for b in [9,12]:sk.set_bone_pose_rotation(b,(sk.get_bone_pose_rotation(b)*Quaternion(Vector3.RIGHT,0.015)).normalized())
 else:
  var h:=sk.find_bone("head")
  sk.set_bone_pose_rotation(h,(sk.get_bone_pose_rotation(h)*Quaternion(Vector3.UP,0.04)).normalized())
 count+=1

