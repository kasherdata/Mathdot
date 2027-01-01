@tool
extends Node
## Apply one converted face sample. The caller maps source DNA conventions to Godot local TRS.
## No automatic process or hidden changes to shared material resources.
@export var skeleton: Skeleton3D
@export var face_mesh: MeshInstance3D
@export var shape_name_map: Dictionary
@export var wrinkle_material: ShaderMaterial
@export var map_name: Dictionary
var last_error := ""

func apply_sample(sample: Dictionary) -> bool:
	var bone_values: Dictionary = sample.get("bones",{})
	var shape_values: Dictionary = sample.get("shapes",{})
	var map_values: Dictionary = sample.get("animated_maps",{})
	var shape_updates := []
	var bone_updates := []
	for n in bone_values:
		if skeleton == null:
			last_error = "No skeleton"
			return false
		var id := skeleton.find_bone(n)
		var v = bone_values[n]
		if id < 0 or not v is Transform3D or not v.is_finite() or v.basis.determinant() <= 0.000001:
			last_error = "Missing bone or invalid transform: "+str(n)
			return false
		bone_updates.append([id,v])
	for n in shape_values:
		if face_mesh == null or not shape_name_map.has(n):
			last_error = "Missing shape mapping: "+str(n)
			return false
		var id := face_mesh.find_blend_shape_by_name(str(shape_name_map[n]))
		var value := float(shape_values[n])
		if id < 0 or not is_finite(value):
			last_error = "Invalid mesh shape: "+str(n)
			return false
		shape_updates.append([id,value])
	for n in map_values:
		if wrinkle_material == null or not map_name.has(n) or not is_finite(float(map_values[n])):
			last_error = "Missing wrinkle mapping: "+str(n)
			return false
	for update in bone_updates:
		var v: Transform3D = update[1]
		skeleton.set_bone_pose_position(update[0],v.origin)
		skeleton.set_bone_pose_rotation(update[0],v.basis.get_rotation_quaternion())
		skeleton.set_bone_pose_scale(update[0],v.basis.get_scale())
	for update in shape_updates:
		face_mesh.set_blend_shape_value(update[0],update[1])
	for n in map_values:
		wrinkle_material.set_shader_parameter(str(map_name[n]),float(map_values[n]))
	last_error = ""
	return true

