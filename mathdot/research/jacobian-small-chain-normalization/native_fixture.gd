extends SceneTree
# Candidate-native test. Run patched editor --headless --path <empty project> --script <this file>.
var failures := 0

func _initialize():
	call_deferred("_run")

func _sample(length: float, enabled: bool, axis_limited: bool, inward: bool, offset: Vector3 = Vector3.ZERO, toggle_first: bool = false) -> Dictionary:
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
		var p := Vector3(length / 4.0, 0, 0) if i > 0 else offset
		skeleton.set_bone_rest(i, Transform3D(Basis.IDENTITY, p))
		skeleton.set_bone_pose_position(i, p)
	var target := Node3D.new()
	target.name = "Target"
	world.add_child(target)
	target.position = offset + Vector3(0.7, 0.0 if inward else 0.2, 0.0) * length
	var ik := JacobianIK3D.new()
	world.get_node("Rig").add_child(ik)
	ik.setting_count = 1
	ik.deterministic = true
	ik.max_iterations = 30
	ik.angular_delta_limit = 0.2
	ik.min_distance = length * 1.0e-8
	ik.normalize_small_chains = not enabled if toggle_first else enabled
	ik.set_root_bone(0, 0)
	ik.set_end_bone(0, 4)
	ik.set_extend_end_bone(0, false)
	ik.set_target_node(0, NodePath("../../Target"))
	if axis_limited:
		ik.set_joint_rotation_axis(0, 0, SkeletonModifier3D.ROTATION_AXIS_Z)
		if ik.get_joint_rotation_axis(0, 0) != SkeletonModifier3D.ROTATION_AXIS_Z:
			failures += 1
			push_error("Axis constraint fixture was not set")
	var samples: Array = []
	ik.modification_processed.connect(func():
		var positions: Array = []
		for b in range(5):
			positions.append((skeleton.get_bone_global_pose(b).origin - offset) / length)
		samples.append(positions)
	)
	await process_frame
	skeleton.advance(1.0 / 60.0)
	for f in range(5):
		await process_frame
		if not samples.is_empty():
			break
	if toggle_first:
		if samples.is_empty():
			failures += 1
			push_error("Missing first toggle sample")
		samples.clear()
		ik.normalize_small_chains = enabled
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
		var normalized_target := (target.position - offset) / length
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
	var check_default := JacobianIK3D.new()
	if check_default.normalize_small_chains:
		failures += 1
		push_error("Default must be false")
	check_default.free()
	var unit: Dictionary = await _sample(1.0, false, false, false)
	for length in [0.0001, 0.0005, 0.001, 0.005, 0.01, 0.1, 0.125, 0.2, 0.5, 0.9, 1.0, 10.0, 100.0]:
		var raw: Dictionary = await _sample(length, false, false, false)
		var opt: Dictionary = await _sample(length, true, false, false)
		print("L=", length, " raw=", raw.get("residual"), " opt=", opt.get("residual"))
		if length <= 0.125:
			_same(unit, opt, "unit-relative small chain", 0.0002)
			if not raw.is_empty() and not opt.is_empty() and opt.residual >= raw.residual:
				failures += 1
				push_error("Small chain failed to improve")
		else:
			_same(raw, opt, "moderate or larger no-op", 0.0)
	var a: Dictionary = await _sample(0.01, false, true, false)
	var b: Dictionary = await _sample(0.01, true, true, false)
	_same(a, b, "axis constraint fallback", 0.0)
	a = await _sample(0.01, false, false, true)
	b = await _sample(0.01, true, false, true)
	_same(a, b, "straight inward unchanged", 0.0)
	# The offset makes sub-unit update precision insufficient; the scoped gate must fall back.
	var precision_offset := Vector3(1, 0, 0) if Vector3(1.00000001, 0, 0).x == 1.0 else Vector3(1.0e8, 0, 0)
	a = await _sample(0.001, false, false, false, precision_offset)
	b = await _sample(0.001, true, false, false, precision_offset)
	_same(a, b, "coordinate precision fallback", 0.0)
	a = await _sample(0.01, true, false, false)
	b = await _sample(0.01, true, false, false, Vector3.ZERO, true)
	_same(a, b, "deterministic toggle", 0.0002)
	print("FAILURES=", failures)
	quit(1 if failures else 0)
