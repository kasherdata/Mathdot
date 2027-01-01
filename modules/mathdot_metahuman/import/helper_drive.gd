@tool
extends SkeletonModifier3D
## Configure authored helper relationships. Only drives the named helper bones.
@export var source_names: PackedStringArray
@export var helper_names: PackedStringArray
@export var gains: PackedFloat32Array
var last_error := ""

func _process_modification():
	var s := get_skeleton()
	if s == null or source_names.size() != helper_names.size() or gains.size() != helper_names.size():
		last_error = "Helper mapping arrays differ"
		return
	var pending: Dictionary = {}
	for i in source_names.size():
		var src := s.find_bone(source_names[i])
		var dst := s.find_bone(helper_names[i])
		if src < 0 or dst < 0 or src == dst or pending.has(dst) or not is_finite(gains[i]) or gains[i] < 0.0 or gains[i] > 1.0:
			last_error = "Missing/duplicate helper or invalid gain"
			return
		var r := s.get_bone_rest(src).basis.orthonormalized()
		var h := s.get_bone_rest(dst).basis.orthonormalized()
		var delta := r.get_rotation_quaternion().inverse()*s.get_bone_pose_rotation(src)
		pending[dst] = (h.get_rotation_quaternion()*Quaternion.IDENTITY.slerp(delta,gains[i])).normalized()
	for dst in pending:
		s.set_bone_pose_rotation(dst,pending[dst])
	last_error = ""

