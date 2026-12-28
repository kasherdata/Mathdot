extends SceneTree
# Candidate-native test. Run patched editor --headless --path <empty project> --script <this file>.
var failures := 0

func _initialize():
	call_deferred("_run")

func _sample(length: float, enabled: bool, axis_limited: bool, inward: bool) -> Dictionary:
	var world := Node3D.new()
	root.add_child(world)
	var skeleton := Skeleton3D.new()
	skeleton.name = "Rig"
	skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	world.add_child(skeleton)
	for i in range(5):
		skeleton.add_bone("b%d" % i)
		if i > 0:
			skeleton.set_bone_parent(i, i - 1)
		var p := Vector3(length / 4.0, 0, 0) if i > 0 else Vector3.ZERO
		skeleton.set_bone_rest(i, Transform3D(Basis.IDENTITY, p))
		skeleton.set_bone_pose_position(i, p)
	var target := Node3D.new()
	target.name = "Target"
	world.add_child(target)
	target.position = Vector3(0.7, 0.0 if inward else 0.2, 0.0) * length
	var ik := JacobianIK3D.new()
	world.get_node("Rig").add_child(ik)
	ik.setting_count = 1
	ik.deterministic = true
	ik.max_iterations = 30
	ik.angular_delta_limit = 0.2
	ik.min_distance = length * 1.0e-8
	ik.normalize_small_chains = enabled
	ik.set_root_bone(0, 0)
	ik.set_end_bone(0, 4)
	ik.set_extend_end_bone(0, false)
	ik.set_target_node(0, NodePath("../../Target"))
	if axis_limited:
		ik.set_joint_rotation_axis(0, 0, SkeletonModifier3D.ROTATION_AXIS_Z)
		if ik.get_joint_rotation_axis(0,0) != SkeletonModifier3D.ROTATION_AXIS_Z:
			push_error("Axis setup failed")
			failures += 1
	var samples: Array = []
	ik.modification_processed.connect(func():
		var positions: Array = []
		for b in range(5):
			positions.append(skeleton.get_bone_global_pose(b).origin / length)
		samples.append(positions)
	)
	await process_frame
	skeleton.advance(1.0 / 60.0)
	for f in range(5):
		await process_frame
		if not samples.is_empty():
			break
	var result: Dictionary = {}
	if samples.is_empty():
		failures += 1
		push_error("Missing modification_processed: %s %s" % [length, enabled])
	else:
		var pose: Array = samples.back()
		var normalized_target := target.position / length
		result = {"residual": pose.back().distance_to(normalized_target), "pose": pose}
	world.queue_free()
	await process_frame
	return result

func _same(a: Dictionary, b: Dictionary, label: String, tolerance: float):
	if a.is_empty() or b.is_empty():
		return
	for q in range(5):
		var va: Vector3 = a.pose[q]
		var vb: Vector3 = b.pose[q]
		if va.distance_to(vb) > tolerance:
			failures += 1
			push_error("%s: pose differs at joint %d" % [label, q])

func _run():
	var unit:Dictionary=await _sample(1.0,false,false,false)
	var rows=[]
	for length in [0.0001,0.0002,0.0004,0.0006,0.0008,0.001,0.002,0.003,0.004,0.005,0.006,0.008,0.01,0.02,0.05,0.1,0.2,0.5,0.9,1.0,10.0,100.0]:
		var raw:Dictionary=await _sample(length,false,false,false)
		var opt:Dictionary=await _sample(length,true,false,false)
		var diff=0.0
		for i in 5:diff=max(diff,unit.pose[i].distance_to(opt.pose[i]))
		rows.append({"L":length,"raw":raw.residual,"opt":opt.residual,"unit_pose_max_diff":diff})
	var a=await _sample(.01,false,true,false)
	var b=await _sample(.01,true,true,false)
	var axis_diff=0.0
	for i in 5:axis_diff=max(axis_diff,a.pose[i].distance_to(b.pose[i]))
	print("IK_GRID ",JSON.stringify({"rows":rows,"true_axis_fallback_diff":axis_diff,"failures":failures}))
	quit()
