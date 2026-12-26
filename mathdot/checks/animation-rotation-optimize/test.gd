extends SceneTree
# Three rotation keys whose middle key matters. optimize() should keep it.
func _init() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var dropped := 0
	var worst := 0.0
	var worst_keys := []
	for t in 300:
		var q0 := Quaternion.from_euler(Vector3(rng.randfn(), rng.randfn(), rng.randfn()))
		var ax1 := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized()
		var ax2 := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized()
		var q1 := (Quaternion(ax1, 0.5) * q0).normalized()
		var q2 := (Quaternion(ax2, 0.5) * q1).normalized()
		var a := make([q0, q1, q2])
		a.optimize()
		if a.track_get_key_count(0) < 3:
			dropped += 1
			var e := rad_to_deg(a.rotation_track_interpolate(0, 1.0).angle_to(q1))
			if e > worst:
				worst = e
				worst_keys = [q0, q1, q2]
	print("needed middle key dropped: ", dropped, "/300, worst error ", worst, " deg")
	print("worst keys: ", worst_keys)
	var kept := 0
	for t in 300:
		var q0 := Quaternion.from_euler(Vector3(rng.randfn(), rng.randfn(), rng.randfn()))
		var ax := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized()
		var a := make([q0, (Quaternion(ax, 0.3) * q0).normalized(), (Quaternion(ax, 0.6) * q0).normalized()])
		a.optimize()
		if a.track_get_key_count(0) == 3:
			kept += 1
	print("redundant middle key kept (steady spin): ", kept, "/300")
	# Position corner, for comparison (godot#122453).
	var p := Animation.new()
	p.length = 2
	p.add_track(Animation.TYPE_POSITION_3D)
	p.position_track_insert_key(0, 0, Vector3(0, 0, 0))
	p.position_track_insert_key(0, 1, Vector3(1, 0, 0))
	p.position_track_insert_key(0, 2, Vector3(1, 1, 0))
	p.optimize()
	print("corner: ", p.track_get_key_count(0), " keys, position at 1 s ", p.position_track_interpolate(0, 1.0))
	quit()

func make(q: Array) -> Animation:
	var a := Animation.new()
	a.length = 2
	a.add_track(Animation.TYPE_ROTATION_3D)
	for i in 3:
		a.rotation_track_insert_key(0, i, q[i])
	return a
