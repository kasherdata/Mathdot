extends SkeletonModifier3D
# A deliberately non-IK prior modifier witness; it puts an authored offset on
# the two planted-foot poses. We test preservation, never replace game IK.
var feet := PackedInt32Array()
var shift := Vector3(0.0, 0.035, 0.02)
func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	for b in feet:
		sk.set_bone_pose_position(b, sk.get_bone_pose_position(b) + shift)
		sk.set_bone_pose_rotation(b, Quaternion(Vector3.RIGHT, 0.12) * sk.get_bone_pose_rotation(b))
