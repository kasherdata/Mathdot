extends SceneTree
# Synthetic-only implementation sketch. Do not expose this GDScript as a generic
# project tool: native typed calls in the design avoid scripted method shadowing.

const MAX_TRACKS := 8192
const MAX_SHAPES := 4096

static func _path_allowed(path: NodePath) -> bool:
	if path.is_empty() or path.is_absolute() or path.get_name_count() > 32 or path.get_subname_count() > 1 or String(path).length() > 1024:
		return false
	for i in range(path.get_name_count()):
		var n := String(path.get_name(i))
		if n == ".." or n.begins_with("%") or n.length() > 128 or (n == "." and path.get_name_count() != 1):
			return false
	if path.get_subname_count() == 1 and String(path.get_subname(0)).length() > 128:
		return false
	return true

static func _record(clip: Animation, scene_root: Node, root_motion: NodePath, i: int) -> Dictionary:
	var p := clip.track_get_path(i)
	var k := clip.track_get_type(i)
	var out := {"index": i, "path": String(p), "type": k, "status": "binding_unknown", "detail": "unsupported_track_type"}
	if not clip.track_is_enabled(i):
		out.status = "skipped"
		out.detail = "disabled"
		return out
	var transform := k == Animation.TYPE_POSITION_3D or k == Animation.TYPE_ROTATION_3D or k == Animation.TYPE_SCALE_3D
	if not transform and k != Animation.TYPE_BLEND_SHAPE:
		return out
	if scene_root == null:
		out.detail = "invalid_mixer_root"
		return out
	if clip.track_get_key_count(i) == 0:
		out.detail = "empty_track"
		return out
	if not _path_allowed(p):
		out.detail = "noncanonical_path"
		return out
	# Actual Node::get_node_and_resource skips its final subname by default.
	# With 0/1 subnames we can safely use the native node traversal only.
	var target := scene_root.get_node_or_null(p)
	if target == null:
		out.status = "broken"
		out.detail = "missing_node"
		return out
	if transform:
		if not target is Node3D:
			out.status = "broken"
			out.detail = "transform_requires_node3d"
		elif p == root_motion:
			out.detail = "root_motion"
		elif target is Skeleton3D and p.get_subname_count() == 1:
			var bone := (target as Skeleton3D).find_bone(String(p.get_subname(0)))
			out.status = "bound" if bone >= 0 else "broken"
			out.detail = "bone" if bone >= 0 else "missing_bone"
		elif p.get_subname_count() == 0:
			out.status = "bound"
			out.detail = "node_transform"
		else:
			out.detail = "nonstandard_transform_subname"
	else:
		if p.get_subname_count() != 1:
			out.status = "broken"
			out.detail = "blend_shape_subname_required"
		elif not target is MeshInstance3D:
			out.status = "broken"
			out.detail = "blend_shape_requires_mesh_instance3d"
		else:
			var mesh := (target as MeshInstance3D).get_mesh()
			if mesh == null:
				out.status = "broken"
				out.detail = "missing_blend_shape"
			elif mesh.get_class() != "ArrayMesh" or mesh.get_script() != null:
				out.detail = "unsupported_mesh_metadata"
			elif mesh.get_blend_shape_count() > MAX_SHAPES:
				out.detail = "shape_inventory_limit"
			else:
				var found := false
				for j in range(mesh.get_blend_shape_count()):
					if mesh.get_blend_shape_name(j) == p.get_subname(0):
						found = true
						break
				out.status = "bound" if found else "broken"
				out.detail = "blend_shape" if found else "missing_blend_shape"
	return out

static func inspect(clip: Animation, scene_root: Node, root_motion := NodePath("")) -> Dictionary:
	if clip == null or clip.get_track_count() > MAX_TRACKS:
		return {"ok": false, "reason": "invalid_or_oversize_animation"}
	var records: Array = []
	for i in range(clip.get_track_count()):
		records.append(_record(clip, scene_root, root_motion, i))
	return {"ok": true, "records": records}

func _initialize() -> void:
	call_deferred("_run")

func _add(anim: Animation, type: Animation.TrackType, path: String, enabled := true, keyed := true) -> void:
	var i := anim.add_track(type)
	anim.track_set_path(i, NodePath(path))
	anim.track_set_enabled(i, enabled)
	if keyed:
		match type:
			Animation.TYPE_POSITION_3D:
				anim.position_track_insert_key(i, 0.0, Vector3.ZERO)
			Animation.TYPE_ROTATION_3D:
				anim.rotation_track_insert_key(i, 0.0, Quaternion.IDENTITY)
			Animation.TYPE_SCALE_3D:
				anim.scale_track_insert_key(i, 0.0, Vector3.ONE)
			Animation.TYPE_BLEND_SHAPE:
				anim.blend_shape_track_insert_key(i, 0.0, 0.0)

func _run() -> void:
	var stage := Node3D.new()
	var sk := Skeleton3D.new()
	sk.name = "Armature"
	stage.add_child(sk)
	sk.add_bone("Hand")
	var prop := Node3D.new()
	prop.name = "Prop"
	stage.add_child(prop)
	var ui := Node.new()
	ui.name = "UI"
	stage.add_child(ui)
	var face := MeshInstance3D.new()
	face.name = "Face"
	var mesh := ArrayMesh.new()
	mesh.add_blend_shape(&"Blink")
	face.mesh = mesh
	stage.add_child(face)
	var no_mesh := MeshInstance3D.new()
	no_mesh.name = "NoMesh"
	stage.add_child(no_mesh)
	var other_mesh := MeshInstance3D.new()
	other_mesh.name = "OtherMesh"
	other_mesh.mesh = BoxMesh.new()
	stage.add_child(other_mesh)
	# All objects are detached, original synthetic nodes with no attached scripts.
	var a := Animation.new()
	var P := Animation.TYPE_POSITION_3D
	var R := Animation.TYPE_ROTATION_3D
	var S := Animation.TYPE_SCALE_3D
	var B := Animation.TYPE_BLEND_SHAPE
	_add(a, P, "Armature:Hand")
	_add(a, R, "Armature:OldHand")
	_add(a, S, "Armature")
	_add(a, P, "Prop")
	_add(a, P, "Absent")
	_add(a, P, "UI")
	_add(a, B, "Face:Blink")
	_add(a, B, "Face:OldBlink")
	_add(a, B, "Prop:Blink")
	_add(a, B, "Face")
	_add(a, B, "NoMesh:Blink")
	_add(a, B, "OtherMesh:Blink")
	_add(a, P, "Armature:RootMotion")
	_add(a, R, "Armature:OldHand", false)
	_add(a, Animation.TYPE_METHOD, "Prop", true, false)
	_add(a, R, "Armature:Hand", true, false)
	_add(a, R, "Prop:extra")
	_add(a, R, "../Outside:Hand")
	_add(a, R, "/root/Outside:Hand")
	_add(a, R, "%Outside:Hand")
	_add(a, R, "Armature:Hand:extra")
	_add(a, P, ".")
	var expected := ["bone","missing_bone","node_transform","node_transform","missing_node","transform_requires_node3d","blend_shape","missing_blend_shape","blend_shape_requires_mesh_instance3d","blend_shape_subname_required","missing_blend_shape","unsupported_mesh_metadata","root_motion","disabled","unsupported_track_type","empty_track","nonstandard_transform_subname","noncanonical_path","noncanonical_path","noncanonical_path","noncanonical_path","node_transform"]
	var result := inspect(a, stage, NodePath("Armature:RootMotion"))
	var checks := 0
	var failures := 0
	for i in range(expected.size()):
		checks += 1
		if result.records[i].detail != expected[i]:
			failures += 1
			push_error("Track %s expected %s got %s" % [i, expected[i], result.records[i]])
	var valid_root_only := Animation.new()
	_add(valid_root_only, P, ":Hand")
	var subname_result := inspect(valid_root_only, sk)
	checks += 1
	if subname_result.records[0].detail != "bone":
		failures += 1
		push_error("Root-subname binding mismatch")
	checks += 1
	if inspect(a, null).records[0].detail != "invalid_mixer_root":
		failures += 1
	checks += 1
	if inspect(null, stage).ok:
		failures += 1
	# Verify query does not change keys, tracks or native pose.
	checks += 1
	if a.get_track_count() != expected.size() or not is_zero_approx(sk.get_bone_pose_position(0).length()):
		failures += 1
	stage.free()
	print(JSON.stringify({"checks": checks, "failures": failures, "records": result.records}))
	quit(1 if failures else 0)
