extends SceneTree
# Trusted synthetic native query check; no game assets.

class ScriptedNode:
	extends Node3D
	var getter_calls := 0
	var method_calls := 0
	func probe() -> void:
		method_calls += 1
	func _get(_p: StringName) -> Variant:
		getter_calls += 1
		return null

class ScriptedArrayMesh:
	extends ArrayMesh

class ScriptedAnimation:
	extends Animation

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
	var scripted_node := ScriptedNode.new()
	scripted_node.name = "Scripted"
	stage.add_child(scripted_node)
	var scripted_child := Node3D.new()
	scripted_child.name = "Child"
	scripted_node.add_child(scripted_child)
	var scripted_face := MeshInstance3D.new()
	scripted_face.name = "ScriptedFace"
	var scripted_mesh := ScriptedArrayMesh.new()
	scripted_mesh.add_blend_shape(&"Blink")
	scripted_face.mesh = scripted_mesh
	stage.add_child(scripted_face)
	var getter_before := scripted_node.getter_calls
	# All objects are detached, trusted synthetic fixture nodes.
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
	_add(a, P, "Scripted")
	_add(a, P, "Scripted/Child")
	_add(a, B, "ScriptedFace:Blink")
	_add(a, P, "")
	_add(a, P, "Armature/./Child")
	var method_index := a.add_track(Animation.TYPE_METHOD)
	a.track_set_path(method_index, NodePath("Scripted"))
	a.track_insert_key(method_index, 0.0, {"method": &"probe", "args": []})
	var value_index := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(value_index, NodePath("Scripted:danger:field"))
	a.track_insert_key(value_index, 0.0, 1.0)
	var expected := ["bone","missing_bone","node_transform","node_transform","missing_node","transform_requires_node3d","blend_shape","missing_blend_shape","blend_shape_requires_mesh_instance3d","blend_shape_subname_required","missing_blend_shape","unsupported_mesh_metadata","root_motion","disabled","unsupported_track_type","empty_track","nonstandard_transform_subname","noncanonical_path","noncanonical_path","noncanonical_path","noncanonical_path","node_transform","unsupported_node_metadata","unsupported_node_metadata","unsupported_mesh_metadata","noncanonical_path","noncanonical_path","unsupported_track_type","unsupported_track_type"]
	var result := MathdotAnimationBinding.inspect(a, stage, NodePath("Armature:RootMotion"))
	var checks := 0
	var failures := 0
	for i in range(expected.size()):
		checks += 1
		if result.records[i].detail != expected[i]:
			failures += 1
			push_error("Track %s expected %s got %s" % [i, expected[i], result.records[i]])
	var valid_root_only := Animation.new()
	_add(valid_root_only, P, ":Hand")
	var subname_result := MathdotAnimationBinding.inspect(valid_root_only, sk)
	checks += 1
	if subname_result.records[0].detail != "bone":
		failures += 1
		push_error("Root-subname binding mismatch")
	checks += 1
	if MathdotAnimationBinding.inspect(a, null).records[0].detail != "invalid_mixer_root":
		failures += 1
	checks += 1
	if MathdotAnimationBinding.inspect(null, stage).ok:
		failures += 1
	checks += 1
	if MathdotAnimationBinding.inspect(a, scripted_node).reason != "unsupported_root_metadata":
		failures += 1
	checks += 1
	if MathdotAnimationBinding.inspect(ScriptedAnimation.new(), stage).reason != "unsupported_animation_metadata":
		failures += 1
	checks += 1
	if scripted_node.getter_calls != getter_before or scripted_node.method_calls != 0:
		failures += 1
	for i in [17, 18, 19, 20, 25, 26, 28]:
		checks += 1
		if not result.records[i].path_omitted or result.records[i].path != "":
			failures += 1
	var oversize := Animation.new()
	_add(oversize, P, "A".repeat(129))
	checks += 1
	if MathdotAnimationBinding.inspect(oversize, stage).reason != "track_path_limit":
		failures += 1
	checks += 1
	if MathdotAnimationBinding.inspect(a, stage, NodePath("A".repeat(129))).reason != "root_motion_path_limit":
		failures += 1
	var many := Animation.new()
	for i in range(5500):
		many.add_track(Animation.TYPE_VALUE)
	checks += 1
	if MathdotAnimationBinding.inspect(many, stage).reason != "report_budget":
		failures += 1
	for i in range(2693):
		many.add_track(Animation.TYPE_VALUE)
	checks += 1
	if MathdotAnimationBinding.inspect(many, stage).reason != "track_limit":
		failures += 1
	var compressed := Animation.new()
	compressed.length = 1.0
	_add(compressed, P, "Armature:Hand")
	compressed.position_track_insert_key(0, 1.0, Vector3.ONE)
	compressed.compress(8192, 60, 4.0)
	checks += 1
	if not compressed.track_is_compressed(0):
		failures += 1
	else:
		var packed_result := MathdotAnimationBinding.inspect(compressed, stage)
		if packed_result.records[0].detail != "compressed_track":
			failures += 1
	checks += 1
	var worker := Thread.new()
	var thread_error := worker.start(func(): return MathdotAnimationBinding.inspect(a, stage))
	if thread_error != OK:
		failures += 1
	else:
		var worker_result = worker.wait_to_finish()
		if not worker_result is Dictionary or worker_result.get("reason", "") != "main_thread_required":
			failures += 1
	# Verify query does not change keys, tracks or native pose.
	checks += 1
	if a.get_track_count() != expected.size() or not is_zero_approx(sk.get_bone_pose_position(0).length()):
		failures += 1
	stage.free()
	print(JSON.stringify({"checks": checks, "failures": failures, "records": result.records}))
	quit(1 if failures else 0)
