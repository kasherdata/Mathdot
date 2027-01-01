extends RefCounted
const Reference = preload("res://reaction_reference.gd")
const Plant = preload("res://plant_fixture.gd")
const REACT = ["spine", "chest", "neck", "head", "shoulder_l", "shoulder_r", "upperarm_l", "upperarm_r", "forearm_l", "forearm_r"]
const PROTECTED = ["pelvis", "foot_l", "foot_r"]
const OFFSET = [16, 21, 12, 17, 12, 12, 21, 21, 15, 15]
const TOTAL = [45, 55, 50, 65, 55, 55, 110, 110, 115, 115]
const HIT = [0.8, 1.0, 0.65, 0.8, 0.9, 0.9, 1.0, 1.0, 0.55, 0.55]
const LEAN = [0.55, 0.4, 0.2, 0.1, 0.04, 0.04, 0.04, 0.04, 0, 0]

static func bone(sk: Skeleton3D, label: String, parent: int, pos: Vector3) -> int:
	var b := sk.add_bone(label)
	sk.set_bone_parent(b, parent)
	sk.set_bone_rest(b, Transform3D(Basis.IDENTITY, pos))
	sk.set_bone_pose_position(b, pos)
	return b

static func configure(mod: SkeletonModifier3D) -> bool:
	return mod.call("configure", PackedStringArray(REACT), PackedStringArray(PROTECTED), PackedFloat32Array(OFFSET), PackedFloat32Array(TOTAL), PackedFloat32Array(HIT), PackedFloat32Array(LEAN))

static func add_rig(parent: Node, use_reference: bool, mesh_enabled: bool = true, scale_value: Vector3 = Vector3.ONE, shared: Array[Material] = []) -> Dictionary:
	var rig := Node3D.new()
	parent.add_child(rig)
	rig.scale = scale_value
	var sk := Skeleton3D.new()
	sk.name = "Skeleton"
	rig.add_child(sk)
	sk.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	var id := {}
	id.pelvis = bone(sk, "pelvis", -1, Vector3(0, 0.9, 0))
	id.spine = bone(sk, "spine", id.pelvis, Vector3(0, 0.15, 0))
	id.chest = bone(sk, "chest", id.spine, Vector3(0, 0.27, 0))
	id.neck = bone(sk, "neck", id.chest, Vector3(0, 0.27, 0))
	id.head = bone(sk, "head", id.neck, Vector3(0, 0.14, 0))
	for side in ["l", "r"]:
		var sign_value := -1.0 if side == "l" else 1.0
		id["shoulder_"+side] = bone(sk, "shoulder_"+side, id.chest, Vector3(sign_value * 0.19, 0.18, 0))
		id["upperarm_"+side] = bone(sk, "upperarm_"+side, id["shoulder_"+side], Vector3(sign_value * 0.14, 0, 0))
		id["forearm_"+side] = bone(sk, "forearm_"+side, id["upperarm_"+side], Vector3(sign_value * 0.26, 0, 0))
		id["hand_"+side] = bone(sk, "hand_"+side, id["forearm_"+side], Vector3(sign_value * 0.24, 0, 0))
		id["thigh_"+side] = bone(sk, "thigh_"+side, id.pelvis, Vector3(sign_value * 0.15, -0.05, 0))
		id["shin_"+side] = bone(sk, "shin_"+side, id["thigh_"+side], Vector3(0, -0.39, 0))
		id["foot_"+side] = bone(sk, "foot_"+side, id["shin_"+side], Vector3(0, -0.37, 0))
	# Nonidentity bind-frame orientations occur in ordinary imported rigs.
	for name_value in ["neck", "shoulder_l", "forearm_r"]:
		var b: int = id[name_value]
		var old_rest := sk.get_bone_rest(b)
		var basis := Basis(Vector3.UP, 0.17 if name_value != "forearm_r" else -0.23)
		sk.set_bone_rest(b, Transform3D(basis, old_rest.origin))
		sk.set_bone_pose_rotation(b,basis.get_rotation_quaternion())
	var plant := Plant.new()
	plant.feet = PackedInt32Array([id.foot_l, id.foot_r])
	sk.add_child(plant)
	var mod: SkeletonModifier3D
	if use_reference:
		mod = Reference.new()
	else:
		if not ClassDB.class_exists("MathdotBodyReactions3D"):
			rig.queue_free()
			return {}
		mod = ClassDB.instantiate("MathdotBodyReactions3D") as SkeletonModifier3D
	sk.add_child(mod)
	if not configure(mod):
		push_error(mod.call("get_last_error"))
		rig.queue_free()
		return {}
	var mesh_instance: MeshInstance3D
	if mesh_enabled:
		var materials: Array[Material] = shared
		if materials.is_empty():
			for color in [Color(0.09, 0.21, 0.31), Color(0.65,0.4,0.14), Color(0.21,0.25,0.28)]:
				var mat := StandardMaterial3D.new()
				mat.albedo_color = color
				mat.metallic = 0.35 if materials.size() == 1 else 0.0
				materials.append(mat)
		mesh_instance = MeshInstance3D.new()
		rig.add_child(mesh_instance)
		mesh_instance.skeleton = mesh_instance.get_path_to(sk)
		mesh_instance.skin = sk.create_skin_from_rest_transforms()
		var mesh := ArrayMesh.new()
		for material_index in materials.size():
			var tool := SurfaceTool.new()
			tool.begin(Mesh.PRIMITIVE_TRIANGLES)
			tool.set_material(materials[material_index])
			for label in id:
				var b: int = id[label]
				var dimensions := Vector3(0.18,0.18,0.18)
				var center := Vector3.ZERO
				var mat_id := 0
				if label == "pelvis": dimensions = Vector3(0.42,0.22,0.26)
				elif label == "spine": dimensions = Vector3(0.35,0.30,0.24); center.y = 0.11
				elif label == "chest": dimensions = Vector3(0.48,0.34,0.29); center.y = 0.09; mat_id = 1
				elif label == "neck": dimensions = Vector3(0.12,0.14,0.12)
				elif label == "head": dimensions = Vector3(0.25,0.28,0.23); center.y = 0.08; mat_id = 2
				elif label.begins_with("thigh"): dimensions = Vector3(0.20,0.39,0.22); center.y = -0.19
				elif label.begins_with("shin"): dimensions = Vector3(0.18,0.37,0.18); center.y = -0.18; mat_id = 2
				elif label.begins_with("foot"): dimensions = Vector3(0.20,0.12,0.32); center.z = -0.065; mat_id = 2
				elif label.begins_with("upperarm"): dimensions = Vector3(0.27,0.17,0.17); center.x = -0.13 if label.ends_with("_l") else 0.13
				elif label.begins_with("forearm"): dimensions = Vector3(0.24,0.14,0.14); center.x = -0.12 if label.ends_with("_l") else 0.12; mat_id = 1
				elif label.begins_with("shoulder"): dimensions = Vector3(0.19,0.20,0.21); mat_id = 1
				elif label.begins_with("hand"): dimensions = Vector3(0.13,0.13,0.15); mat_id = 2
				if mat_id != material_index: continue
				var box := BoxMesh.new()
				box.size = dimensions
				var arrays := box.get_mesh_arrays()
				var pos: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
				var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				var rest_frame := sk.get_bone_global_rest(b)
				for idx in indices:
					tool.set_normal(rest_frame.basis * norms[idx])
					tool.set_bones(PackedInt32Array([b,0,0,0]))
					tool.set_weights(PackedFloat32Array([1,0,0,0]))
					tool.add_vertex(rest_frame * (center + pos[idx]))
			tool.index()
			var surface := tool.commit_to_arrays()
			var all_indices: PackedInt32Array = surface[Mesh.ARRAY_INDEX]
			var lod_indices := PackedInt32Array()
			# Use a reduced triangle index list solely to exercise unchanged imported LOD data.
			for t in range(0,all_indices.size()-2,6):
				lod_indices.append_array(PackedInt32Array([all_indices[t],all_indices[t+1],all_indices[t+2]]))
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,surface,[],{30.0:lod_indices})
			mesh.surface_set_material(mesh.get_surface_count()-1,materials[material_index])
		mesh_instance.mesh = mesh
	return {"rig":rig,"sk":sk,"id":id,"mod":mod,"plant":plant,"mesh":mesh_instance}

static func pose(r: Dictionary, phase: float, mode: int) -> void:
	var sk: Skeleton3D = r.sk
	var id: Dictionary = r.id
	for b in sk.get_bone_count():
		sk.set_bone_pose_rotation(b, sk.get_bone_rest(b).basis.get_rotation_quaternion())
		sk.set_bone_pose_position(b, sk.get_bone_rest(b).origin)
	sk.set_bone_pose_rotation(id.upperarm_l, Quaternion(Vector3.FORWARD, 0.85))
	sk.set_bone_pose_rotation(id.upperarm_r, Quaternion(Vector3.FORWARD, -0.85))
	if mode == 1:
		var swing := sin(phase * 9.0)
		sk.set_bone_pose_rotation(id.thigh_l, Quaternion(Vector3.RIGHT, swing * 0.48))
		sk.set_bone_pose_rotation(id.thigh_r, Quaternion(Vector3.RIGHT, -swing * 0.48))
		sk.set_bone_pose_rotation(id.forearm_l, Quaternion(Vector3.UP, 0.5))
		sk.set_bone_pose_rotation(id.forearm_r, sk.get_bone_rest(id.forearm_r).basis.get_rotation_quaternion() * Quaternion(Vector3.UP, -0.5))
		sk.set_bone_pose_rotation(id.upperarm_l, Quaternion(Vector3.FORWARD, 0.9) * Quaternion(Vector3.UP, swing * 0.4))
		sk.set_bone_pose_rotation(id.upperarm_r, Quaternion(Vector3.FORWARD, -0.9) * Quaternion(Vector3.UP, -swing * 0.4))
	elif mode == 2:
		var strike := sin(phase * 5.0)
		sk.set_bone_pose_rotation(id.chest, Quaternion(Vector3.UP, strike * 0.38))
		sk.set_bone_pose_rotation(id.upperarm_r, Quaternion(Vector3.FORWARD, -0.7) * Quaternion(Vector3.UP, strike * 1.1))
		sk.set_bone_pose_rotation(id.forearm_r, sk.get_bone_rest(id.forearm_r).basis.get_rotation_quaternion() * Quaternion(Vector3.UP, 0.75))
