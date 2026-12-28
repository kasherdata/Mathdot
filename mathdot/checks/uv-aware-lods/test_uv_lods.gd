extends SceneTree

const N: int = 32
var checks: int = 0
var failures: int = 0
var dumps: Array = []

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(label)

func uv_value(family: String, x: float, y: float) -> Vector2:
	var p := Vector2(x, y)
	var f: float = 0.0
	match family:
		"localized":
			f = 0.025 * exp(-((x - 0.28) * (x - 0.28) + (y - 0.65) * (y - 0.65)) / (2.0 * 0.075 * 0.075))
		"smooth":
			f = 0.009 * sin(TAU * (2.0 * x + 1.5 * y) + 0.2)
		"high_freq":
			f = 0.012 * sin(TAU * (5.0 * x + 4.0 * y) + 0.3) * cos(TAU * 3.0 * y + 0.3)
		"diagonal":
			f = 0.018 * abs(x - y)
	return p + Vector2(0.8, 0.6) * f

func plane(family: String, uv_mode: int = 1, skinned: bool = false, bad: String = "") -> Dictionary:
	var v := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var idx := PackedInt32Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var positions: Array = []
	var uv_json: Array = []
	var uv2_json: Array = []
	for y in range(N + 1):
		for x in range(N + 1):
			v.append(Vector3(x, y, 0))
			normals.append(Vector3(0, 0, 1))
			var u := uv_value(family, float(x) / N, float(y) / N)
			uv.append(u if uv_mode != 3 else Vector2(float(x) / N, float(y) / N))
			uv2.append(u)
			positions.append([v[-1].x, v[-1].y, v[-1].z])
			uv_json.append([uv[-1].x, uv[-1].y])
			uv2_json.append([uv2[-1].x, uv2[-1].y])
			if skinned:
				bones.append_array(PackedInt32Array([0, 0, 0, 0]))
				weights.append_array(PackedFloat32Array([1.0, 0.0, 0.0, 0.0]))
	for y in range(N):
		for x in range(N):
			var a := y * (N + 1) + x
			var b := a + 1
			var c := b + N + 1
			var d := a + N + 1
			idx.append_array(PackedInt32Array([a, b, c, a, c, d]))
	if bad == "uv_short":
		uv.resize(uv.size() - 1)
	elif bad == "uv_nan":
		uv[0] = Vector2(NAN, 0.0)
	elif bad == "uv_range":
		uv[0] = Vector2(65537.0, 0.0)
	elif bad == "normal_short":
		normals.resize(normals.size() - 1)
	elif bad == "bad_index":
		idx[0] = v.size()
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	if bad != "no_normal":
		arrays[Mesh.ARRAY_NORMAL] = normals
	if uv_mode == 1 or uv_mode == 3:
		arrays[Mesh.ARRAY_TEX_UV] = uv
	if uv_mode == 2 or uv_mode == 3:
		arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_INDEX] = idx
	if skinned:
		arrays[Mesh.ARRAY_BONES] = bones
		arrays[Mesh.ARRAY_WEIGHTS] = weights
	return {"arrays": arrays, "positions": positions, "uvs": uv_json, "uv2s": uv2_json, "base_indices": Array(idx)}

func make_mesh(data: Dictionary, material: Material = null, lods: Dictionary = {}) -> ImporterMesh:
	var m := ImporterMesh.new()
	m.add_surface(Mesh.PRIMITIVE_TRIANGLES, data.arrays, [], lods, material)
	return m

func snapshot(m: ImporterMesh, surface: int = 0) -> Array:
	var out: Array = []
	for j in range(m.get_surface_lod_count(surface)):
		out.append({"size": m.get_surface_lod_size(surface, j), "indices": Array(m.get_surface_lod_indices(surface, j))})
	return out

func valid_indices(m: ImporterMesh, label: String) -> void:
	var count := 0
	for s in range(m.get_surface_count()):
		var va: PackedVector3Array = m.get_surface_arrays(s)[Mesh.ARRAY_VERTEX]
		for l in range(m.get_surface_lod_count(s)):
			var inds := m.get_surface_lod_indices(s, l)
			var valid := inds.size() > 0 and inds.size() % 3 == 0 and is_finite(m.get_surface_lod_size(s, l)) and m.get_surface_lod_size(s, l) > 0.0
			for i in inds:
				valid = valid and i >= 0 and i < va.size()
			check(valid, label + " valid LOD " + str(l))
			count += 1
	check(count > 0, label + " produced at least one LOD")

func record(name: String, data: Dictionary, mesh: ImporterMesh, use_uv2: bool = false) -> void:
	dumps.append({"family": name, "positions": data.positions, "uvs": data.uv2s if use_uv2 else data.uvs, "base_indices": data.base_indices, "lods": snapshot(mesh)})

func seam_data() -> Dictionary:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	var chart := PackedInt32Array()
	for side in range(2):
		var offset := vertices.size()
		for y in range(N + 1):
			for x in range((N >> 1) + 1):
				var px := x + (N >> 1) * side
				vertices.append(Vector3(px, y, 0))
				normals.append(Vector3(0, 0, 1))
				# Deliberately smaller than ordinary approximate merge tolerance.
				uv.append(Vector2(float(px) / N + side * 0.000001, float(y) / N))
				chart.append(side)
		var w: int = N >> 1
		for y in range(N):
			for x in range(w):
				var a: int = offset + y * (w + 1) + x
				var b: int = a + 1
				var c: int = b + w + 1
				var d: int = a + w + 1
				idx.append_array(PackedInt32Array([a, b, c, a, c, d]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = idx
	return {"arrays": arrays, "chart": chart}

func _initialize() -> void:
	check(ClassDB.class_has_method("ImporterMesh", "generate_lods_with_uv_weights"), "new ClassDB method")
	for family in ["affine", "localized", "smooth", "high_freq", "diagonal"]:
		var data := plane(family)
		var old := make_mesh(data)
		old.generate_lods(60.0, 0.0, [])
		valid_indices(old, family + " baseline")
		var zero := make_mesh(data)
		check(zero.generate_lods_with_uv_weights(60.0, [], 0.0, 0.0) == OK, "zero-weight return")
		check(snapshot(old) == snapshot(zero), family + " exact default/zero parity")
		record(family + "_baseline", data, old)
		for weight in [0.01, 0.1, 1.0, 4.0, 16.0]:
			var candidate := make_mesh(data)
			check(candidate.generate_lods_with_uv_weights(60.0, [], weight, 0.0) == OK, "weighted return")
			# Aggressive weights may legitimately stop earlier or produce no LOD.
			for l in range(candidate.get_surface_lod_count(0)):
				var inds := candidate.get_surface_lod_indices(0, l)
				var good := inds.size() % 3 == 0
				for j in inds:
					good = good and j >= 0 and j < data.positions.size()
				check(good, family + " weighted indices")
			record(family + "_uv_" + str(weight), data, candidate)

	var uv2_data := plane("localized", 3)
	var uv2_base := make_mesh(uv2_data)
	uv2_base.generate_lods(60.0, 0.0, [])
	record("uv2_baseline", uv2_data, uv2_base, true)
	for weight in [0.1, 1.0, 4.0]:
		var candidate := make_mesh(uv2_data)
		check(candidate.generate_lods_with_uv_weights(60.0, [], 0.0, weight) == OK, "uv2-only return")
		record("uv2_weight_" + str(weight), uv2_data, candidate, true)
	for mode in [0, 2]:
		var data := plane("localized", mode)
		var old := make_mesh(data)
		old.generate_lods(60.0, 0.0, [])
		var candidate := make_mesh(data)
		check(candidate.generate_lods_with_uv_weights(60.0, [], 1.0, 0.0) == OK, "missing UV fallback")
		check(snapshot(old) == snapshot(candidate), "missing UV exact route parity " + str(mode))

	var skin_data := plane("localized", 1, true)
	var skin0 := make_mesh(skin_data)
	var skin1 := make_mesh(skin_data)
	var pose := [Transform3D.IDENTITY]
	skin0.generate_lods(60.0, 0.0, pose)
	check(skin1.generate_lods_with_uv_weights(60.0, pose, 4.0, 0.0) == OK, "skinned fallback return")
	check(snapshot(skin0) == snapshot(skin1), "skinned fallback exact parity")

	var skin8_data := plane("localized", 1, true)
	var a8: Array = skin8_data.arrays
	var b8 := PackedInt32Array()
	var w8 := PackedFloat32Array()
	for j in range((N + 1) * (N + 1)):
		b8.append_array(PackedInt32Array([0, 0, 0, 0, 0, 0, 0, 0]))
		w8.append_array(PackedFloat32Array([0.25, 0.25, 0.25, 0.25, 0, 0, 0, 0]))
	a8[Mesh.ARRAY_BONES] = b8
	a8[Mesh.ARRAY_WEIGHTS] = w8
	var sk8a := ImporterMesh.new()
	var sk8b := ImporterMesh.new()
	for m in [sk8a, sk8b]:
		m.add_surface(Mesh.PRIMITIVE_TRIANGLES, a8, [], {}, null, "", Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
	sk8a.generate_lods(60.0, 0.0, pose)
	check(sk8b.generate_lods_with_uv_weights(60.0, pose, 4.0, 0.0) == OK, "8-weight fallback")
	check(snapshot(sk8a) == snapshot(sk8b) and sk8a.get_surface_lod_count(0) > 0, "8-weight nonvacuous parity")
	var morph_data := plane("localized")
	var morph_arrays: Array = []
	morph_arrays.resize(Mesh.ARRAY_MAX)
	morph_arrays[Mesh.ARRAY_VERTEX] = morph_data.arrays[Mesh.ARRAY_VERTEX]
	morph_arrays[Mesh.ARRAY_NORMAL] = morph_data.arrays[Mesh.ARRAY_NORMAL]
	var morph_a := ImporterMesh.new()
	var morph_b := ImporterMesh.new()
	for m in [morph_a, morph_b]:
		m.add_blend_shape("Morph")
		m.add_surface(Mesh.PRIMITIVE_TRIANGLES, morph_data.arrays, [morph_arrays])
	morph_a.generate_lods(60.0, 0.0, [])
	check(morph_b.generate_lods_with_uv_weights(60.0, [], 4.0, 0.0) == OK, "morph fallback")
	check(snapshot(morph_a) == snapshot(morph_b) and morph_a.get_surface_lod_count(0) > 0, "morph nonvacuous parity")

	var both := make_mesh(uv2_data)
	check(both.generate_lods_with_uv_weights(60.0, [], 1.0, 1.0) == OK, "both UV channels")
	record("both_uv0", uv2_data, both)
	record("both_uv2", uv2_data, both, true)

	var seam := seam_data()
	var s := make_mesh(seam)
	check(s.generate_lods_with_uv_weights(60.0, [], 1.0, 0.0) == OK, "near-seam return")
	check(s.get_surface_lod_count(0) > 0, "near seam nonvacuous LOD")
	for l in range(s.get_surface_lod_count(0)):
		var seen := [false, false]
		var inds := s.get_surface_lod_indices(0, l)
		for i in range(0, inds.size(), 3):
			var c: int = seam.chart[inds[i]]
			check(c == seam.chart[inds[i + 1]] and c == seam.chart[inds[i + 2]], "weighted seam stays in original chart")
			seen[c] = true
		check(seen[0] and seen[1], "both seam charts survive")

	var mats := ImporterMesh.new()
	var ma := StandardMaterial3D.new()
	var mb := StandardMaterial3D.new()
	mats.add_surface(Mesh.PRIMITIVE_TRIANGLES, plane("localized").arrays, [], {}, ma)
	mats.add_surface(Mesh.PRIMITIVE_TRIANGLES, plane("affine").arrays, [], {}, mb)
	check(mats.generate_lods_with_uv_weights(60.0, [], 1.0, 0.0) == OK, "multi-material return")
	check(mats.get_surface_material(0) == ma and mats.get_surface_material(1) == mb, "material resources preserved")
	valid_indices(mats, "multi-material")

	var seeded := {1.0: PackedInt32Array([0, 1, 2])}
	for kind in ["uv_short", "uv_nan", "uv_range", "normal_short", "no_normal", "bad_index"]:
		var m := make_mesh(plane("localized", 1, false, kind), null, seeded)
		var before := snapshot(m)
		check(m.generate_lods_with_uv_weights(60.0, [], 1.0, 0.0) == ERR_INVALID_DATA, "reject " + kind)
		check(snapshot(m) == before, "reject preserves prior LODs " + kind)
	var invalid := make_mesh(plane("localized"), null, seeded)
	var before := snapshot(invalid)
	for bad in [-1.0, INF, NAN, 65.0]:
		check(invalid.generate_lods_with_uv_weights(60.0, [], bad, 0.0) == ERR_INVALID_PARAMETER, "invalid weight")
		check(snapshot(invalid) == before, "invalid weight preserves LODs")
	var mixed := ImporterMesh.new()
	mixed.add_surface(Mesh.PRIMITIVE_TRIANGLES, plane("localized").arrays, [], seeded)
	mixed.add_surface(Mesh.PRIMITIVE_TRIANGLES, plane("localized", 1, false, "uv_short").arrays, [], seeded)
	var initial0 := snapshot(mixed, 0)
	var initial1 := snapshot(mixed, 1)
	check(mixed.generate_lods_with_uv_weights(60.0, [], 1.0) == ERR_INVALID_DATA, "invalid second surface")
	check(snapshot(mixed, 0) == initial0 and snapshot(mixed, 1) == initial1, "all surface LODs preserved")
	var tiny_data := plane("affine")
	var tiny_verts: PackedVector3Array = tiny_data.arrays[Mesh.ARRAY_VERTEX]
	for j in range(tiny_verts.size()):
		tiny_verts[j] *= 1e-40
	tiny_data.arrays[Mesh.ARRAY_VERTEX] = tiny_verts
	var tiny := make_mesh(tiny_data, null, seeded)
	check(tiny.generate_lods_with_uv_weights(60.0, [], 1.0) == ERR_INVALID_DATA and snapshot(tiny).size() == 1, "tiny float extent rejected")
	var bones_bad := make_mesh(skin_data, null, seeded)
	var nan_pose := [Transform3D(Basis.IDENTITY, Vector3(NAN, 0, 0))]
	var huge_pose := [Transform3D(Basis.IDENTITY, Vector3(1e20, 0, 0))]
	for bad_pose in [nan_pose, huge_pose]:
		check(bones_bad.generate_lods_with_uv_weights(60.0, bad_pose, 1.0) == ERR_INVALID_DATA and snapshot(bones_bad).size() == 1, "unsafe pose rejected")
	var cached := make_mesh(plane("localized"))
	var old_render := cached.get_mesh()
	check(cached.generate_lods_with_uv_weights(60.0, [], 1.0) == OK, "cached input accepted")
	var new_render := cached.get_mesh()
	check(old_render != new_render and new_render != null, "cached render recreated")

	print("UV_AWARE_LODS checks=", checks, " failures=", failures)
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		var file := FileAccess.open(args[0], FileAccess.WRITE)
		if file == null:
			check(false, "cannot open output")
		else:
			file.store_string(JSON.stringify(dumps))
			file.close()
	quit(1 if failures else 0)
