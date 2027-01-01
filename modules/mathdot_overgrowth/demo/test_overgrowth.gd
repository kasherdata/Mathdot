extends SceneTree
# GODOT --headless --path . --script res://test_overgrowth.gd
const Fixture = preload("res://fixture.gd")
const Baker = preload("res://addons/mathdot_overgrowth/baker.gd")
var checks := 0
var failures := 0
var baker := Baker.new()
var deepest := 0.0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures < 30:
			printerr("FAIL: ", label)

func solid(tris: PackedVector3Array) -> TriangleMesh:
	var t := TriangleMesh.new()
	t.create_from_faces(tris)
	return t

func nearest(tris: PackedVector3Array, p: Vector3) -> float:
	var best := INF
	for i in range(0, tris.size(), 3):
		var q := tris[i + 1] - tris[i]
		var r := tris[i + 2] - tris[i]
		var n := q.cross(r)
		if n.length_squared() < 1e-14:
			continue
		n = n.normalized()
		var h := (p - tris[i]).dot(n)
		if absf(h) >= best:
			continue
		var on := p - n * h
		var inside := true
		for k in 3:
			var a := tris[i + k]
			var b := tris[i + (k + 1) % 3]
			best = minf(best, p.distance_to(Geometry3D.get_closest_point_to_segment(p, a, b)))
			if (b - a).cross(on - a).dot(n) < 0:
				inside = false
		if inside:
			best = absf(h)
	return best

func inspect(root: Node3D, point: Vector3, normal: Vector3, s: Dictionary, label: String) -> Dictionary:
	var r := baker.grow(root, point, normal, s)
	check(r.ok, label + " grows: " + str(r.get("error", "")))
	if not r.ok:
		return r
	check(r.triangles <= s.budget, label + " stays under the limit")
	var tris := baker.triangles(root, point, s.length)
	var t := solid(tris)
	for path: Dictionary in r.paths:
		var p: PackedVector3Array = path.points
		for i in range(0, p.size(), 3): # every third place, to keep the test short
			deepest = maxf(deepest, path.radii[i] - nearest(tris, p[i] + point))
			check(nearest(tris, p[i] + point) > 0.0009, label + " stem runs outside")
		for i in p.size() - 1:
			check(t.intersect_segment(p[i] + point, p[i + 1] + point).is_empty(), label + " stem doesn't cross a surface")
	var leaves := 0
	var box := AABB(-Vector3.ONE * (s.length + 1), Vector3.ONE * 2 * (s.length + 1))
	for buffer: PackedFloat32Array in r.leaf_groups:
		leaves += buffer.size() / 16
		for i in range(0, buffer.size(), 16):
			check(box.has_point(Vector3(buffer[i + 3], buffer[i + 7], buffer[i + 11])), label + " leaf in reach")
	check(leaves == r.leaf_count, label + " leaf count")
	return r

func run() -> void:
	var fixture := Fixture.new()
	var scene := Node3D.new()
	root.add_child(scene)
	var times := []
	for kind in 4:
		var thing := fixture.build(scene, kind, Vector3(kind * 20, 0, 0))
		var hit := baker.pick(thing, thing.position + Fixture.STARTS[kind] + Vector3(0, 0, 3), Vector3.FORWARD)
		check(not hit.is_empty() and hit.normal.z > 0.5, "the click finds the surface")
		for seed_value in 3:
			var s := {"length": 5.0, "age": 0.9, "seed": seed_value + 1, "budget": 25000}
			var began := Time.get_ticks_usec()
			baker.grow(thing, hit.point, hit.normal, s)
			times.append((Time.get_ticks_usec() - began) / 1000.0)
			var r := inspect(thing, hit.point, hit.normal, s, "thing %d seed %d" % [kind, seed_value])
			if kind < 3:
				check(r.reach > 3.5, "reaches %.2f m" % r.reach)
			if seed_value == 0:
				var again := baker.grow(thing, hit.point, hit.normal, s)
				check(var_to_bytes(again) == var_to_bytes(r), "same seed, same plant")
				var other := s.duplicate()
				other.seed = 99
				check(var_to_bytes(baker.grow(thing, hit.point, hit.normal, other).paths) != var_to_bytes(r.paths), "other seed, other plant")
				other = s.duplicate()
				other.age = 0.2
				other.length = 1.5
				var young := inspect(thing, hit.point, hit.normal, other, "young")
				check(young.triangles < r.triangles / 2, "a young plant is smaller")
				other = s.duplicate()
				other.budget = 1500
				var small := inspect(thing, hit.point, hit.normal, other, "small limit")
				check(small.thinned, "says that it was thinned")
	# A corner is crossed and an edge rounded.
	var corner := Node3D.new()
	scene.add_child(corner)
	corner.position = Vector3(0, 0, 40)
	fixture.wall(corner)
	var sides := 0
	var over := 0
	for seed_value in 6:
		var at := corner.position + Vector3(-1.0, 1.9, 0)
		var r := baker.grow(corner, at, Vector3.BACK, {"length": 4.0, "upward": 0.3, "seed": seed_value + 1, "budget": 60000})
		for path: Dictionary in r.paths:
			for p: Vector3 in path.points:
				var w: Vector3 = p + at - corner.position
				if w.x < -1.15 and w.z > 0.1:
					sides += 1
				if w.y > 3.0:
					over += 1
	check(sides > 20, "inner corner crossed (%d)" % sides)
	check(over > 20, "upper edge rounded (%d)" % over)
	# Turned, scaled, mirrored and instanced surfaces, several materials, far away.
	var odd := Node3D.new()
	scene.add_child(odd)
	odd.position = Vector3(3000, 20, -2000)
	var m := fixture.box(odd, Vector3.ZERO, Vector3(1, 1, 1))
	m.transform = Transform3D(Basis(Vector3.UP, 0.5).scaled(Vector3(-4, 3, 0.5)), Vector3.ZERO)
	var hit := baker.pick(odd, odd.position + Vector3(0.1, 0, 9), Vector3.FORWARD)
	check(not hit.is_empty() and hit.normal.z > 0, "mirrored and scaled surface found")
	inspect(odd, hit.point, hit.normal, {"length": 3.0, "budget": 25000}, "scaled")
	var many := MultiMeshInstance3D.new()
	many.multimesh = MultiMesh.new()
	many.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	many.multimesh.mesh = BoxMesh.new()
	many.multimesh.instance_count = 2
	many.multimesh.set_instance_transform(1, Transform3D(Basis(), Vector3(0, 0, 5)))
	many.position = Vector3(0, 0, 80)
	scene.add_child(many)
	if DisplayServer.get_name() != "headless": # without a renderer a MultiMesh forgets its places
		check(is_equal_approx(baker.pick(many, Vector3(0, 0, 95), Vector3.FORWARD).point.z, 85.5), "instanced surface found")
	check(not baker.grow(scene, Vector3(0, 500, 0), Vector3.UP, {}).ok, "nothing there, and it says so")
	check(not baker.grow(odd, hit.point, hit.normal, {"length": -1.0}).ok, "a wrong setting, and it says so")
	# Roots have no leaves and go down.
	var s := {"roots": true, "length": 2.0, "seed": 3, "budget": 8000}
	var r := inspect(corner, corner.position + Vector3(0.5, 2.5, 0), Vector3.BACK, s, "roots")
	check(r.leaf_count == 0, "roots have no leaves")
	# Ordinary nodes, saved and loaded without the module or a script.
	var plant := baker.build(baker.grow(corner, corner.position + Vector3(0.5, 0.1, 0), Vector3.BACK, {"length": 3.0}), {"length": 3.0})
	for c in plant.get_children():
		c.owner = plant
		check(c.get_class() in ["MeshInstance3D", "MultiMeshInstance3D"] and c.get_script() == null, "ordinary nodes")
	var stems: Mesh = plant.get_child(0).mesh
	check(stems.get("_surfaces")[0].has("lods"), "stems have simpler versions")
	check(plant.get_child(1).multimesh.mesh.get("_surfaces")[0].has("lods"), "leaves have simpler versions")
	var packed := PackedScene.new()
	check(packed.pack(plant) == OK and ResourceSaver.save(packed, "user://plant.scn", ResourceSaver.FLAG_COMPRESS) == OK, "saves")
	var back: Node = ResourceLoader.load("user://plant.scn", "", ResourceLoader.CACHE_MODE_IGNORE).instantiate()
	check(back.get_child_count() == plant.get_child_count() and back.get_child(1).multimesh.buffer == plant.get_child(1).multimesh.buffer, "loads the same")
	print("OVERGROWTH checks=%d failures=%d, stems reach %.4f m into a surface at most beyond their middle, file %d KB" % [checks, failures, deepest, FileAccess.get_file_as_bytes("user://plant.scn").size() / 1024])
	times.sort()
	print("TIME to grow a 5 m plant: %.0f ms, longest %.0f ms (editor only)" % [times[times.size() / 2], times[-1]])
	back.free()
	plant.free()
	scene.queue_free()
	await process_frame
	quit(1 if failures else 0)
