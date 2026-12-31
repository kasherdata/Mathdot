extends SceneTree
# Standalone authored synthetic fixture. No disk writes or user assets.
func _initialize() -> void:
	call_deferred("_run")

func _case(path: NodePath, enabled: bool) -> Dictionary:
	var stage := Node3D.new()
	root.add_child(stage)
	var sk := Skeleton3D.new()
	sk.name = "Armature"
	stage.add_child(sk)
	sk.add_bone("Hand")
	sk.set_bone_rest(0, Transform3D.IDENTITY)
	var player := AnimationPlayer.new()
	stage.add_child(player)
	player.root_node = NodePath("..")
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var animation := Animation.new()
	animation.length = 1.0
	var i := animation.add_track(Animation.TYPE_POSITION_3D)
	animation.track_set_path(i, path)
	animation.track_set_enabled(i, enabled)
	animation.position_track_insert_key(i, 0.0, Vector3(1, 0, 0))
	animation.position_track_insert_key(i, 1.0, Vector3(3, 0, 0))
	var library := AnimationLibrary.new()
	library.add_animation(&"Test", animation)
	player.add_animation_library(&"", library)
	player.play(&"Test")
	player.advance(0.0)
	player.seek(0.5, true)
	player.advance(0.0)
	var result := {"bone_x": sk.get_bone_pose_position(0).x, "node_x": sk.position.x}
	stage.free()
	return result

func _run() -> void:
	var good := _case(NodePath("Armature:Hand"), true)
	var missing := _case(NodePath("Armature:OldHand"), true)
	var disabled := _case(NodePath("Armature:Hand"), false)
	var node_only := _case(NodePath("Armature"), true)
	var ok := is_equal_approx(good.bone_x, 2.0) and is_zero_approx(good.node_x)
	ok = ok and is_zero_approx(missing.bone_x) and is_zero_approx(missing.node_x)
	ok = ok and is_zero_approx(disabled.bone_x) and is_zero_approx(disabled.node_x)
	ok = ok and is_zero_approx(node_only.bone_x) and is_equal_approx(node_only.node_x, 2.0)
	print(JSON.stringify({"ok": ok, "good": good, "missing_bone": missing, "disabled": disabled, "node_only": node_only}))
	quit(0 if ok else 1)
