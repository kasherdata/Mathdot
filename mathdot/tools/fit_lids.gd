## Finds the opening between the lids of a face, for MathdotEyeMaterial, and tells
## whether the eyeball sticks through the face.
##
##   var lids = load("res://fit_lids.gd").fit(face_mesh_instance, eyeball_node, eye_radius)
##   for name in lids.settings: material.set(name, lids.settings[name])
##
## face: a MeshInstance3D in its rest pose. A face with a skeleton is taken in the
## pose it has now. eye: the ball, with +Z where it looks. Call it with eyes that
## look straight ahead and lids as open as they usually are.
extends RefCounted

const ROWS := 80
const COLUMNS := 61

static func fit(face: MeshInstance3D, eye: Node3D, radius: float) -> Dictionary:
	var mesh: Mesh = face.mesh
	if face.skin != null or face.get_blend_shape_count() > 0:
		var baked := face.bake_mesh_from_current_skeleton_pose() if face.skin != null else face.bake_mesh_from_current_blend_shape_mix()
		if baked != null:
			mesh = baked
	# Everything in eyeball radii, seen from the middle of the ball.
	var to_eye := Transform3D(Basis.from_scale(Vector3.ONE / radius)) * eye.global_transform.orthonormalized().affine_inverse() * face.global_transform
	var bins := {}
	var points := to_eye * mesh.get_faces()
	for i in range(0, points.size(), 3):
		var a := points[i]
		var b := points[i + 1]
		var c := points[i + 2]
		if minf(minf(a.length(), b.length()), c.length()) > 2.0 or maxf(maxf(a.z, b.z), c.z) < 0.05:
			continue
		# Which columns of rays can meet it?
		var low := INF
		var high := -INF
		for p: Vector3 in [a, b, c]:
			var turn := atan2(p.x, maxf(p.z, 0.0001))
			low = minf(low, turn)
			high = maxf(high, turn)
		for k in range(maxi(_column(low) - 1, 0), mini(_column(high) + 2, COLUMNS)):
			if not bins.has(k):
				bins[k] = []
			bins[k].append([a, b, c])
	var lid := {} # How far out the skin lies, for each ray that meets a lid.
	var pokes := 0
	for k in COLUMNS:
		var turn := _turn(k)
		for j in ROWS:
			var up := _up(j)
			var way := Vector3(sin(turn) * cos(up), sin(up), cos(turn) * cos(up))
			var inside := false
			for t in bins.get(k, []):
				var hit = Geometry3D.ray_intersects_triangle(Vector3.ZERO, way, t[0], t[1], t[2])
				if hit == null:
					continue
				var far: float = hit.length()
				if far >= 1.0 and far < 1.5:
					lid[Vector2i(k, j)] = maxf(lid.get(Vector2i(k, j), 0.0), far)
				# Skin that looks outward, but lies in the ball. The backs of the lids look inward.
				elif far > 0.7 and far < 1.0 and Plane(t[0], t[1], t[2]).normal.dot(way) > 0.2:
					inside = true
			pokes += int(inside and not lid.has(Vector2i(k, j)))
	# What is open, starting from the middle.
	var middle := Vector2i(COLUMNS / 2, ROWS / 2)
	var open := { middle: true }
	var todo := [middle]
	while not todo.is_empty():
		var at: Vector2i = todo.pop_back()
		for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var next := at + step
			if next.x < 0 or next.x >= COLUMNS or next.y < 0 or next.y >= ROWS:
				return { "error": "The lids don't close around the ball. Is it in the right place, with +Z where it looks?" }
			if not open.has(next) and not lid.has(next):
				open[next] = true
				todo.append(next)
	var top := []
	var bottom := []
	var thick := []
	for k in COLUMNS:
		var low := ROWS
		var high := -1
		for j in ROWS:
			if open.has(Vector2i(k, j)):
				low = mini(low, j)
				high = maxi(high, j)
		if high < 0:
			continue
		for edge: Array in [[high + 0.5, high + 1, top], [low - 0.5, low - 1, bottom]]:
			var up := _up(edge[0])
			edge[2].append(Vector2(sin(_turn(k)) * cos(up), sin(up)))
			thick.append(lid.get(Vector2i(k, edge[1]), 1.1) - 1.0)
	if top.size() < 5 or lid.has(middle):
		return { "error": "No opening found: are the lids closed?" }
	# Both edges are parabolas between the same two corners.
	var from: Vector2 = (top[0] + bottom[0]) / 2.0 - Vector2(0.02, 0.0)
	var to: Vector2 = (top[-1] + bottom[-1]) / 2.0 + Vector2(0.02, 0.0)
	var result := { "lid_corner_left": from.snapped(Vector2(0.001, 0.001)), "lid_corner_right": to.snapped(Vector2(0.001, 0.001)) }
	var off := 0.0
	for side in [["lid_upper", top], ["lid_lower", bottom]]:
		var over := 0.0
		var under := 0.0
		for p: Vector2 in side[1]:
			var x := (p.x - from.x) / (to.x - from.x)
			var share := 4.0 * x * (1.0 - x)
			over += (p.y - lerpf(from.y, to.y, x)) * share
			under += share * share
		result[side[0]] = snappedf(over / under, 0.001)
		for p: Vector2 in side[1]:
			var x := (p.x - from.x) / (to.x - from.x)
			off += absf(p.y - lerpf(from.y, to.y, x) - result[side[0]] * 4.0 * x * (1.0 - x)) / (top.size() * 2)
	thick.sort()
	result["lid_thickness"] = snappedf(clampf(thick[thick.size() / 2], 0.02, 0.5), 0.001)
	# skin_in_ball: rays that meet skin inside the ball, where the ball sticks through
	# the face. If it isn't 0, make the ball smaller or move it back.
	return { "settings": result, "off_by": off, "skin_in_ball": pokes }

static func _up(j: float) -> float:
	return lerpf(-1.0, 1.0, (j + 0.5) / ROWS)

static func _turn(k: int) -> float:
	return lerpf(-1.35, 1.35, float(k) / (COLUMNS - 1))

static func _column(turn: float) -> int:
	return roundi((turn + 1.35) / 2.7 * (COLUMNS - 1))
