@tool
extends Node3D
# Authoring markers. These are plain scene nodes; no processing or collision.
@export_range(1,512) var count:=300
@export_range(4,128) var half_extent:=16.0
@export var seed:=2026
func collect()->Dictionary:
	var points:=PackedVector3Array()
	var kinds:=PackedInt32Array()
	var weights:=PackedFloat32Array()
	for child in get_children():
		if not child is Marker3D or not child.has_meta("crowd_kind"):continue
		points.append(to_local(child.global_position))
		kinds.append(int(child.get_meta("crowd_kind")))
		weights.append(float(child.get_meta("crowd_weight",1.0)))
	return {"points":points,"kinds":kinds,"weights":weights}
