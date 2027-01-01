@tool
class_name MathdotCharacterSkeleton
extends RefCounted
## Offline skeleton merge. All inputs are already converted to Godot metres by importer.
## The explicit part_to_character transform maps imported skeleton axes/origin into a common frame.
const HUMANOID = {
	"root":"Root","pelvis":"Hips","spine_01":"Spine","spine_02":"Chest","spine_03":"UpperChest",
	"neck_01":"Neck","head":"Head","clavicle_l":"LeftShoulder","clavicle_r":"RightShoulder",
	"upperarm_l":"LeftUpperArm","upperarm_r":"RightUpperArm","lowerarm_l":"LeftLowerArm","lowerarm_r":"RightLowerArm",
	"hand_l":"LeftHand","hand_r":"RightHand","thigh_l":"LeftUpperLeg","thigh_r":"RightUpperLeg",
	"calf_l":"LeftLowerLeg","calf_r":"RightLowerLeg","foot_l":"LeftFoot","foot_r":"RightFoot",
	"ball_l":"LeftToes","ball_r":"RightToes"}
var errors: Array[String] = []
var notes: Array[String] = []

func canonical_name(n: String, aliases: Dictionary) -> String:
	return str(aliases.get(n,n))

func assemble(parts: Array, aliases: Dictionary = {}, max_shared_offset := 0.015) -> Dictionary:
	errors.clear()
	notes.clear()
	var output := Skeleton3D.new()
	output.name = "CharacterSkeleton"
	var index_maps: Array[Dictionary] = []
	var globals: Array[Transform3D] = []
	for entry in parts:
		var source: Skeleton3D = entry.get("skeleton")
		var basis: Transform3D = entry.get("part_to_character",Transform3D.IDENTITY)
		if not is_instance_valid(source) or not basis.is_finite() or basis.basis.determinant() <= 0.000001:
			errors.append("Invalid source skeleton or non-positive orientation transform")
			output.free()
			return {}
		var mapping: Dictionary = {}
		var local_names: Dictionary = {}
		for i in source.get_bone_count():
			var n := canonical_name(source.get_bone_name(i),aliases)
			if n.is_empty() or local_names.has(n):
				errors.append("Empty or duplicate canonical bone: "+n)
				output.free()
				return {}
			local_names[n] = true
			var parent := source.get_bone_parent(i)
			if parent >= i:
				errors.append("Source bone parent must precede child: "+n)
				output.free()
				return {}
			var mapped_parent: int = mapping.get(parent,-1)
			var g := basis * source.get_bone_global_rest(i)
			if not g.is_finite() or absf(g.basis.determinant()) < 0.000001:
				errors.append("Invalid rest: "+n)
				output.free()
				return {}
			var found := output.find_bone(n)
			if found != -1:
				var discrepancy := globals[found].origin.distance_to(g.origin)
				if discrepancy > max_shared_offset or output.get_bone_parent(found) != mapped_parent:
					errors.append("Shared bone alignment/parent mismatch: "+n+" offset="+str(discrepancy))
					output.free()
					return {}
				notes.append("Joined "+n+" by explicit identical name; bind basis rebased")
				mapping[i] = found
				continue
			var new_id := output.add_bone(n)
			output.set_bone_parent(new_id,mapped_parent)
			output.set_bone_rest(new_id,globals[mapped_parent].affine_inverse()*g if mapped_parent >= 0 else g)
			globals.append(g)
			mapping[i] = new_id
		index_maps.append(mapping)
	output.reset_bone_poses()
	var map := BoneMap.new()
	map.profile = SkeletonProfileHumanoid.new()
	for n in HUMANOID:
		if output.find_bone(n) >= 0:
			map.set_skeleton_bone_name(HUMANOID[n],n)
	return {"skeleton":output,"maps":index_maps,"globals":globals,"bone_map":map,"notes":notes.duplicate()}

func rebase_skin(source: Skeleton3D, skin: Skin, mapping: Dictionary, globals: Array,
		part_to_character: Transform3D = Transform3D.IDENTITY) -> Skin:
	var copy := Skin.new()
	# Existing skin's source matrix product is preserved in common frame:
	# G_target * B_target = A_part * G_source * B_source.
	for j in skin.get_bind_count():
		var i := skin.get_bind_bone(j)
		var name := str(skin.get_bind_name(j))
		if not name.is_empty():
			i = source.find_bone(name)
		if not mapping.has(i):
			errors.append("Bind cannot map: "+name)
			return null
		var k: int = mapping[i]
		var pose: Transform3D = globals[k].affine_inverse() * part_to_character * source.get_bone_global_rest(i) * skin.get_bind_pose(j)
		copy.add_bind(k,pose)
	return copy

