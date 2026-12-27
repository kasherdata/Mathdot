extends SceneTree

func _initialize() -> void:
	var flow: RefCounted = ClassDB.instantiate("MathdotSurfaceFlow") if ClassDB.class_exists("MathdotSurfaceFlow") else null
	if flow == null:
		printerr("MathdotSurfaceFlow missing")
		quit(1)
		return
	var v := PackedVector3Array([Vector3(1, 1, 1.6), Vector3(-1, -1, 1), Vector3(-1, 1, -1), Vector3(1, -1, -1)])
	var f := PackedInt32Array([0, 2, 1, 0, 1, 3, 0, 3, 2, 1, 2, 3])
	var w := PackedFloat64Array([1.0, 2.0, -1.0, -2.0])
	if not flow.call("setup", v, f, w):
		printerr("setup failed")
		quit(2)
		return
	var e0: float = flow.call("get_energy")
	var initial: PackedFloat64Array = flow.call("get_spin")
	var max_drift := 0.0
	for i in range(1000):
		if not flow.call("step", 0.01, 0.005):
			printerr("step failed at ", i)
			quit(3)
			return
		var got: float = flow.call("get_energy")
		max_drift = maxf(max_drift, absf(got / e0 - 1.0))
	var got: PackedFloat64Array = flow.call("get_spin")
	var velocity: PackedVector3Array = flow.call("get_face_velocities")
	if flow.call("step", 1e8, 0.0) or flow.call("get_spin") != got or got.size() != 4 or velocity.size() != 4 or max_drift > 0.001 or got == initial:
		printerr("step failure transaction or conservation check failed")
		quit(4)
		return
	for t in range(4):
		var a := v[f[3 * t]]
		var normal := (v[f[3 * t + 1]] - a).cross(v[f[3 * t + 2]] - a).normalized()
		if absf(normal.dot(velocity[t])) > 1e-6:
			printerr("non-tangent velocity")
			quit(5)
			return
	print("MathdotSurfaceFlow 1,000 steps, max relative energy drift ", max_drift, ", invalid step rejected transactionally; spin ", initial, " -> ", got)
	quit(0)
