extends SkeletonModifier3D
# Slow explicit stock-only oracle. In production the native class is mandatory.
var slots: Array[Dictionary] = []
var chain := {}
var version := -1
var hits: Array[Dictionary] = []
var velocity := Vector3.ZERO
var acceleration := Vector3.ZERO
var yaw := 0.0
var last_error := ""
var consumed := 0
var effective := 0

func fail(reason: String) -> bool:
	last_error = reason
	return false

func get_last_error() -> String:
	return last_error

func is_configured() -> bool:
	return not slots.is_empty()

func get_pending_hits() -> int:
	return hits.size()

func get_last_consumed_hits() -> int:
	return consumed

func get_last_effective_hits() -> int:
	return effective

func clear_reactions() -> void:
	hits.clear()
	consumed = 0
	effective = 0
	velocity = Vector3.ZERO
	acceleration = Vector3.ZERO
	yaw = 0.0
	for s in slots:
		s.x = Vector3.ZERO
		s.v = Vector3.ZERO
		s.lean = Vector3.ZERO

func configure(names: PackedStringArray, protected: PackedStringArray, limits: PackedFloat32Array, totals: PackedFloat32Array, hit_weights: PackedFloat32Array, lean_weights: PackedFloat32Array) -> bool:
	var sk := get_skeleton()
	var n := names.size()
	if sk == null or n < 1 or n > 12 or sk.get_bone_count() > 512 or protected.size() < 3 or protected.size() > 16 or limits.size() != n or totals.size() != n or hit_weights.size() != n or lean_weights.size() != n:
		return fail("Invalid configuration")
	var next_chain := {}
	var ids: Array[int] = []
	for label in protected:
		var b := sk.find_bone(label)
		if b < 0 or ids.has(b): return fail("Invalid protected bone")
		ids.append(b)
		while b >= 0 and not next_chain.has(b):
			var parent := sk.get_bone_parent(b)
			next_chain[b] = parent
			b = parent
	var next_slots: Array[Dictionary] = []
	ids.clear()
	for i in n:
		var b := sk.find_bone(names[i])
		if b < 0 or ids.has(b) or next_chain.has(b) or not sk.is_bone_enabled(b): return fail("Reaction bone is absent or protected")
		if not is_finite(limits[i]) or limits[i] <= 0 or limits[i] > 40 or not is_finite(totals[i]) or totals[i] < limits[i] or totals[i] > 179 or not is_finite(hit_weights[i]) or hit_weights[i] < 0 or hit_weights[i] > 1 or not is_finite(lean_weights[i]) or lean_weights[i] < 0 or lean_weights[i] > 1:
			return fail("Invalid reaction bounds")
		ids.append(b)
		next_slots.append({"id":b,"cap":deg_to_rad(limits[i]),"total":deg_to_rad(totals[i]),"hit":hit_weights[i],"lean_gain":lean_weights[i],"x":Vector3.ZERO,"v":Vector3.ZERO,"lean":Vector3.ZERO})
	clear_reactions()
	slots = next_slots
	chain = next_chain
	version = sk.get_version()
	last_error = ""
	return true

func add_hit(place: Vector3, direction: Vector3, strength: float, radius: float = 0.8) -> bool:
	if not is_configured() or not active or not place.is_finite() or not direction.is_finite() or not is_finite(direction.length()) or direction.length() <= 1e-6 or not is_finite(strength) or strength < 0 or strength > 1 or not is_finite(radius) or radius < 0.05 or radius > 5 or hits.size() >= 16:
		return fail("Invalid hit or queue full")
	hits.append({"place":place,"direction":direction.normalized(),"strength":strength,"radius":radius})
	last_error = ""
	return true

func set_motion(world_velocity: Vector3, world_acceleration: Vector3, yaw_rate: float) -> bool:
	if not is_configured() or not active or not world_velocity.is_finite() or not world_acceleration.is_finite() or world_velocity.length() > 100 or world_acceleration.length() > 200 or not is_finite(yaw_rate) or absf(yaw_rate) > 30:
		return fail("Invalid motion")
	velocity = world_velocity
	acceleration = world_acceleration
	yaw = yaw_rate
	last_error = ""
	return true

func _skeleton_changed(_old: Skeleton3D, _new: Skeleton3D) -> void:
	clear_reactions()
	slots.clear()
	chain.clear()

func _process_modification_with_delta(delta: float) -> void:
	if slots.is_empty(): return
	var sk := get_skeleton()
	if sk == null or sk.get_version() != version:
		clear_reactions()
		slots.clear()
		fail("Skeleton changed")
		return
	for b in chain:
		if sk.get_bone_parent(b) != chain[b]:
			clear_reactions()
			slots.clear()
			fail("Protected hierarchy changed")
			return
	if not is_finite(delta) or delta < 0 or not sk.global_transform.is_finite() or sk.global_basis.determinant() <= 1e-10:
		fail("Invalid frame")
		return
	var up := sk.global_basis.y.normalized()
	var accel := acceleration + up.cross(velocity) * yaw
	accel -= up * accel.dot(up)
	var lean_axis := (up.cross(accel) * 0.025).limit_length(deg_to_rad(12))
	var pivots: Array[Vector3] = []
	var frames: Array[Basis] = []
	var rotations: Array[Quaternion] = []
	var rooms: Array[float] = []
	for s in slots:
		var pose := sk.global_transform * sk.get_bone_global_pose(s.id)
		var rest := sk.get_bone_rest(s.id).basis
		var q := sk.get_bone_pose_rotation(s.id)
		if not sk.is_bone_enabled(s.id) or not pose.is_finite() or not rest.is_finite() or pose.basis.determinant() <= 1e-10 or rest.determinant() <= 1e-10 or not q.is_finite() or absf(q.length_squared() - 1.0) > 0.01:
			fail("Invalid pose")
			return
		pivots.append(pose.origin)
		frames.append(pose.basis.orthonormalized().transposed())
		rotations.append(q.normalized())
		rooms.append(maxf(0.0, s.total - 2.0 * acos(clampf(absf(q.normalized().dot(rest.orthonormalized().get_rotation_quaternion())), 0, 1))))
	var affected := {}
	var used := mini(hits.size(),4)
	for i in slots.size():
		var s := slots[i]
		for hit_idx in used:
			var h := hits[hit_idx]
			var lever: Vector3 = h.place - pivots[i]
			var dist := lever.length()
			if not is_finite(dist) or dist > 5.0 * h.radius: continue
			var ratio: float = dist / h.radius
			var gain: float = h.strength * s.hit / (1.0 + ratio * ratio)
			var torque: Vector3 = (lever + up * (0.25 * h.radius)).cross(h.direction)
			if torque.length_squared() < 1e-9: torque = up.cross(h.direction)
			if torque.length_squared() < 1e-9: continue
			if gain > 0: affected[hit_idx] = true
			s.v = (s.v + (frames[i] * torque.normalized()) * (gain * s.cap * 14.0 * exp(1.0))).limit_length(s.cap * 56.0)
	if not hits.is_empty():
		consumed = used
		effective = affected.size()
	for j in used: hits.pop_front()
	var dt := minf(delta, 1.0)
	var decay := exp(-14.0 * dt)
	for i in slots.size():
		var s := slots[i]
		var b: Vector3 = s.v + s.x * 14.0
		s.x = ((s.x + b * dt) * decay).limit_length(s.cap)
		s.v = ((s.v - b * (14.0 * dt)) * decay).limit_length(s.cap * 56.0)
		var target: Vector3 = frames[i] * lean_axis * s.lean_gain
		s.lean = (s.lean + (target - s.lean) * (1.0 - exp(-8.0 * dt))).limit_length(s.cap)
		if s.x.length() < 1e-5 and s.v.length() < 1e-4:
			s.x = Vector3.ZERO
			s.v = Vector3.ZERO
		if s.lean.length() < 1e-5 and target.length() < 1e-5: s.lean = Vector3.ZERO
		var offset: Vector3 = (s.x + s.lean).limit_length(minf(s.cap, rooms[i]))
		if offset.length() > 1e-7:
			sk.set_bone_pose_rotation(s.id, (rotations[i] * Quaternion(offset.normalized(), offset.length())).normalized())
	last_error = ""
