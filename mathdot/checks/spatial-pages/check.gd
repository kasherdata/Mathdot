extends SceneTree
const Pager = preload("res://mathdot/tools/spatial-pages/spatial_pages.gd")
var failures := 0
var checks := 0

func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures <= 15:
			printerr("FAIL: ", message)

# Independent eight-corner oracle: no interval accumulation from the helper.
func corners(bounds: AABB) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for x in [0, 1]:
		for y in [0, 1]:
			for z in [0, 1]:
				out.append(bounds.position + Vector3(x, y, z) * bounds.size)
	return out

func exact_bounds(bounds: AABB, t: Transform3D, displacement: float) -> AABB:
	var vertices := corners(bounds)
	var out := AABB(t * vertices[0], Vector3.ZERO)
	for vertex in vertices:
		out = out.expand(t * vertex)
	return out.grow(displacement)

# Frustum planes from a real Camera3D in outward-normal convention.
# Corner oracle is exhaustive per AABB and per plane, independent of support
# point implementation below. Both tests are conservative, not full SAT.
func oracle_visible(bounds: AABB, planes: Array[Plane]) -> bool:
	var vertices := corners(bounds)
	for plane in planes:
		var outside := true
		for v in vertices:
			if plane.distance_to(v) <= 0.0:
				outside = false
				break
		if outside:
			return false
	return true

func support_visible(bounds: AABB, planes: Array[Plane]) -> bool:
	for plane in planes:
		var v := bounds.position
		if plane.normal.x < 0:
			v.x += bounds.size.x
		if plane.normal.y < 0:
			v.y += bounds.size.y
		if plane.normal.z < 0:
			v.z += bounds.size.z
		if plane.distance_to(v) > 0:
			return false
	return true

func random_transforms(rng: RandomNumberGenerator, count: int, clustered: bool) -> Array[Transform3D]:
	var result: Array[Transform3D] = []
	for i in range(count):
		var origin: Vector3
		if clustered:
			origin = Vector3(-150 + (i % 5) * 75, 2 + (i % 3) * 10, -25 - (i % 7) * 65)
			origin += Vector3(rng.randf_range(-9, 9), rng.randf_range(-3, 3), rng.randf_range(-9, 9))
		else:
			origin = Vector3(rng.randf_range(-200, 200), rng.randf_range(-10, 40), rng.randf_range(-450, 25))
		var basis := Basis.from_euler(Vector3(rng.randf_range(-3, 3), rng.randf_range(-3, 3), rng.randf_range(-3, 3))).scaled(Vector3(rng.randf_range(-3, -0.3), rng.randf_range(0.3, 3), rng.randf_range(0.3, 3)))
		basis.y += basis.x * 0.4 # shear
		result.append(Transform3D(basis, origin))
	return result

func benchmark(bounds: AABB, ids: PackedInt64Array, transforms: Array[Transform3D], camera: Camera3D, scenario: String, cell_size: float) -> void:
	var start := Time.get_ticks_usec()
	var layout := Pager.plan(bounds, ids, transforms, cell_size, 0.7, 256)
	var build_us := Time.get_ticks_usec() - start
	check(layout.ok, "plan")
	var per: Array[AABB] = []
	for t in transforms:
		per.append(exact_bounds(bounds, t, 0.7))
	var full := per[0]
	for b in per:
		full = full.merge(b)
	var visible := 0
	var submitted := 0
	var monolithic := 0
	var draws := 0
	var monolithic_draws := 0
	var sphere_candidates := 0
	var tested_views := 36
	for view in range(tested_views):
		camera.position = Vector3(-140 + (view % 9) * 35, 10 + (view % 4) * 8, 20 - (view / 12.0) * 85)
		camera.look_at(camera.position + Vector3(sin(view * 0.41), -0.08, -1.0))
		var planes := camera.get_frustum()
		var expected: Dictionary = {}
		for i in range(per.size()):
			var b := per[i]
			var c := b.get_center()
			var radius := b.size.length() * 0.5
			var sphere_visible := true
			for p in planes:
				if p.distance_to(c) > radius:
					sphere_visible = false
					break
			var is_visible := oracle_visible(b, planes)
			if sphere_visible:
				sphere_candidates += 1
			if is_visible:
				check(sphere_visible, "sphere must enclose AABB candidate")
				expected[ids[i]] = true
		visible += expected.size()
		var actual: Dictionary = {}
		for page in layout.pages:
			var result := support_visible(page.bounds, planes)
			check(result == oracle_visible(page.bounds, planes), "page support/corner equality")
			if result:
				draws += 1
				submitted += page.ids.size()
				for id in page.ids:
					actual[id] = true
		for id in expected:
			check(actual.has(id), "false cull")
		if oracle_visible(full, planes):
			monolithic += per.size()
			monolithic_draws += 1
	print("BENCH %s cell=%.0f pages=%d build_ms=%.2f views=%d exact_aabb_candidates=%d sphere_candidates=%d mono_submitted=%d mono_batches=%d paged_submitted=%d paged_batches=%d" % [scenario, cell_size, layout.pages.size(), build_us/1000.0, tested_views, visible, sphere_candidates, monolithic, monolithic_draws, submitted, draws])

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var mesh := BoxMesh.new()
	mesh.size = Vector3(2, 0.8, 3.1)
	var bounds := mesh.get_aabb()
	var rng := RandomNumberGenerator.new()
	rng.seed = 42
	var ids := PackedInt64Array()
	var ts := random_transforms(rng, 6000, true)
	for i in range(ts.size()):
		ids.append(i * 127 - 900)
	# Zero, negative, exact boundary, large transforms, oversize AABB.
	ts[0].origin = Vector3(-32, 0, 32)
	ts[1].origin = Vector3(-32.0001, 0, 31.9999)
	ts[2].basis = Basis.from_scale(Vector3(0, 100, 10))
	var layout := Pager.plan(bounds, ids, ts, 32, 1.5, 31)
	check(layout.ok, "initial layout")
	var all_ids := PackedInt64Array()
	for p in layout.pages:
		check(p.ids.size() <= 31 and p.ids.size() > 0, "page cap")
		for i in range(p.ids.size()):
			var id: int = p.ids[i]
			var loc: Vector2i = layout.locations[id]
			check(layout.pages[loc.x].ids[loc.y] == id, "ID round trip")
			check(p.transforms[i] == ts[int((id + 900) / 127)], "exact transform")
			var b := exact_bounds(bounds, p.transforms[i], 1.5)
			for v in corners(b):
				check(p.bounds.has_point(v), "transformed displaced corner outside page")
			all_ids.append(id)
	all_ids.sort()
	check(all_ids == ids, "no omission/duplicates")
	var reversed_ids := ids.duplicate()
	reversed_ids.reverse()
	var reversed_ts := ts.duplicate()
	reversed_ts.reverse()
	var reverse := Pager.plan(bounds, reversed_ids, reversed_ts, 32, 1.5, 31)
	check(reverse == layout, "permutation-stable plan")
	check(Pager.plan(bounds, PackedInt64Array(), [], 32).pages.is_empty(), "empty plan")
	check(not Pager.plan(bounds, ids, ts, 32, 0.0, 256, false).ok, "dynamic rejected")
	check(not Pager.plan(bounds, ids, ts, 32, 0.0, 256, true, false).ok, "transparent rejected")
	check(not Pager.plan(bounds, ids, ts, NAN).ok, "bad cell rejected")
	check(not Pager.plan(bounds, ids, ts, 32, -1).ok, "negative displacement rejected")
	var duplicates := PackedInt64Array([1, 1])
	var two: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
	check(not Pager.plan(bounds, duplicates, two, 32).ok, "duplicate rejected")
	# A far off-center, non-square mesh exercises interval cancellation.
	var offset_bounds := AABB(Vector3(-233.25, 372.1, -45), Vector3(1.1, 23, 91))
	var stress_ids := PackedInt64Array()
	var stress: Array[Transform3D] = []
	for i in range(500):
		var t := ts[i]
		t.basis = t.basis.scaled(Vector3(1000000, 0.01, 1000))
		t.origin *= 100000000
		stress.append(t)
		stress_ids.append(9223372036854770000 - i)
	var stress_plan := Pager.plan(offset_bounds, stress_ids, stress, 1000000, 100.0, 32)
	check(stress_plan.ok, "large coordinates and signed 64-bit IDs")
	if stress_plan.ok:
		for page in stress_plan.pages:
			for t in page.transforms:
				for corner in corners(exact_bounds(offset_bounds, t, 100.0)):
					check(page.bounds.has_point(corner), "off-center stress corner containment")
	var invalid: Array[Transform3D] = [Transform3D.IDENTITY]
	invalid[0].origin.x = INF
	check(not Pager.plan(bounds, PackedInt64Array([3]), invalid, 32).ok, "nonfinite transform rejected")
	check(not Pager.plan(bounds, ids, [], 32).ok, "invalid counts rejected")
	check(not Pager.plan(bounds, ids, ts, 32, 0, 0).ok, "invalid cap rejected")
	var page_nodes := Pager.instantiate(mesh, layout)
	check(page_nodes != null and page_nodes.get_child_count() == layout.pages.size(), "actual MultiMesh resources")
	for i in range(page_nodes.get_child_count()):
		var mm: MultiMesh = page_nodes.get_child(i).multimesh
		var p: Dictionary = layout.pages[i]
		check(mm.instance_count == p.ids.size() and mm.visible_instance_count == -1, "all uploaded instances visible by default")
		check(mm.custom_aabb == p.bounds, "custom AABB uploaded")
		if DisplayServer.get_name() != "headless":
			for j in range(mm.instance_count):
				check(mm.get_instance_transform(j).is_equal_approx(p.transforms[j]), "native uploaded transform")
	root.add_child(page_nodes)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.far = 500
	camera.fov = 52
	camera.make_current()
	var clustered := random_transforms(rng, ids.size(), true)
	var dispersed := random_transforms(rng, ids.size(), false)
	for s in [8.0, 24.0, 64.0, 128.0]:
		benchmark(bounds, ids, clustered, camera, "clustered", s)
		benchmark(bounds, ids, dispersed, camera, "dispersed", s)
	print("CHECKS=%d FAILURES=%d display=%s" % [checks, failures, DisplayServer.get_name()])
	quit(1 if failures else 0)
