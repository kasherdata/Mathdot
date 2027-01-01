extends SceneTree
var failures := 0
var checks := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(message)

func make(automatic := false) -> Node3D:
	var r: Node3D = ClassDB.instantiate("MathdotRope3D")
	r.automatic = automatic
	root.add_child(r)
	return r

func error_of(r: Node3D, length: float) -> float:
	return absf(r.get_current_length() / length - 1.0)

func run() -> void:
	# Length and frame rate.
	var worst := 0.0
	var apart := 0.0
	for both in [false, true]:
		for count in [8, 16, 32]:
			var a := make()
			var b := make()
			var c := make()
			for r in [a, b, c]:
				check(r.configure(Vector3(0, 3, 0), Vector3(2, 3, 0), both, 3, count), "configure")
				check(r.apply_impulse(Vector3(1, 2, 0), Vector3(0, 0, 2)), "impulse")
			for i in 60:
				a.advance(1.0 / 30)
				for j in 4:
					b.advance(1.0 / 120)
				c.advance(0.05)
				var p: PackedVector3Array = a.get_points()
				var q: PackedVector3Array = b.get_points()
				for k in p.size():
					apart = maxf(apart, p[k].distance_to(q[k]))
				worst = maxf(worst, maxf(error_of(a, 3), error_of(c, 3)))
			var shape: PackedVector3Array = c.get_points()
			check(c.set_anchor_positions(Vector3(100, 4, 0), Vector3(102, 4, 0)), "teleport")
			check(c.get_points()[0].distance_to(Vector3(100, 4, 0)) < 0.0001, "teleported end is in place")
			check(c.get_points()[4].distance_to(shape[4] + Vector3(100, 1, 0)) < 0.001, "a teleport keeps the shape")
			for i in 40:
				c.advance(0.05)
				worst = maxf(worst, error_of(c, 3))
			for r in [a, b, c]:
				r.free()
	check(worst < 0.01, "length within 1%%: %f" % worst)
	check(apart < 0.001, "30 and 120 frames alike: %f" % apart)

	# A rope starts at rest, a bumped lamp swings like a pendulum and comes to rest.
	var still := make()
	check(still.configure(Vector3(0, 3, 0), Vector3(2, 3.4, 0), true, 3), "configure")
	var before: PackedVector3Array = still.get_points()
	for i in 120:
		still.advance(1.0 / 60)
	var drift := 0.0
	for k in before.size():
		drift = maxf(drift, before[k].distance_to(still.get_points()[k]))
	check(drift < 0.02, "hangs still from the start: %f" % drift)
	still.free()
	var swing := make()
	check(swing.configure(Vector3(0, 3, 0), Vector3.ZERO, false, 2.25, 12), "configure")
	swing.apply_impulse(Vector3(0, 0.75, 0), Vector3(2, 0, 0))
	var crossings := 0
	var last := 0.0
	var seconds := 0.0
	while not swing.is_sleeping() and seconds < 60:
		swing.advance(1.0 / 60)
		seconds += 1.0 / 60
		var x: float = swing.get_points()[-1].x
		if x * last < 0:
			crossings += 1
		last = x
	check(crossings >= 4, "swings, crossings: %d" % crossings)
	check(swing.is_sleeping(), "comes to rest")
	swing.free()

	# Impossible and invalid.
	var bad := make()
	check(bad.configure(Vector3.ZERO, Vector3(4, 0, 0), true, 3, 8) and bad.is_overstretched(), "too short is told")
	for i in 120:
		bad.advance(1.0 / 60)
	check(bad.is_sleeping(), "too short sleeps")
	check(bad.set_anchor_positions(Vector3.ZERO, Vector3(2, 0, 0)) and not bad.is_overstretched(), "long enough again")
	check(not bad.configure(Vector3(NAN, 0, 0), Vector3.ZERO, true, 3), "NaN refused")
	check(not bad.apply_impulse(Vector3.ZERO, Vector3(INF, 0, 0)), "INF refused")
	bad.free()

	# 200 at rest do nothing.
	var sleepers: Array[Node3D] = []
	for i in 200:
		var r := make(true)
		r.position = Vector3(i, 3, -20)
		r.fixed_end = i % 2 == 0
		r.look = i % 3 / 2
		r.segments = 8
		sleepers.append(r)
	for i in 180:
		await physics_frame
	var ticks := 0
	for r in sleepers:
		check(r.is_sleeping() and not r.is_physics_processing_internal() and not r.is_processing_internal(), "asleep without callbacks")
		ticks += r.get_ticks()
	for i in 10:
		await physics_frame
	for r in sleepers:
		ticks -= r.get_ticks()
	check(ticks == 0, "no work asleep")

	# 50 at once, moving ends.
	var t := Time.get_ticks_usec()
	for k in 60:
		for i in 50:
			sleepers[i].position.y = 3 + 0.1 * sin(k * 0.2)
		await physics_frame
	for i in 50:
		check(not sleepers[i].is_sleeping(), "moved anchor wakes it")
		check(error_of(sleepers[i], 2.5) < 0.01, "length while moved")
	print("50 moving ropes, 60 ticks, ms wall: ", (Time.get_ticks_usec() - t) / 1000.0)
	for r in sleepers:
		r.free()

	# Nodes: scaled anchor, something hanging, a person walking in.
	var stage := Node3D.new()
	root.add_child(stage)
	var anchor := Node3D.new()
	anchor.scale = Vector3(2, 1, 1)
	anchor.position = Vector3(0, 3, 0)
	stage.add_child(anchor)
	var lamp := Node3D.new()
	lamp.rotation.y = 0.7
	lamp.scale = Vector3.ONE * 1.5
	stage.add_child(lamp)
	var rope := make(true)
	rope.reparent(stage)
	rope.fixed_end = false
	rope.rope_length = 1.5
	rope.radius = 0.01
	rope.look = 1
	rope.start_node = rope.get_path_to(anchor)
	rope.hanging_node = rope.get_path_to(lamp)
	rope.hanging_radius = 0.2
	rope.collision_mask = 2
	for i in 90:
		await physics_frame
	check(rope.is_sleeping(), "lamp at rest")
	check(rope.get_link_count() == 25, "links as long as the wire asks: %d" % rope.get_link_count())
	check(lamp.global_position.distance_to(Vector3(0, 1.5, 0)) < 0.01, "lamp hangs at the end")
	check(absf(lamp.global_basis.get_euler().y - 0.7) < 0.01 and absf(lamp.scale.x - 1.5) < 0.001, "lamp keeps its turn and size")
	var person := CharacterBody3D.new()
	person.collision_layer = 2
	person.collision_mask = 0
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.radius = 0.25
	shape.shape.height = 1.8
	person.add_child(shape)
	person.position = Vector3(-1.5, 0.9, 0)
	stage.add_child(person)
	var deepest := 1.0
	var farthest := 0.0
	for i in 120:
		await physics_frame
		person.position.x += 1.4 / 60
		for p in rope.get_points():
			if p.y < 1.55:
				deepest = minf(deepest, Vector2(p.x - person.position.x, p.z - person.position.z).length())
		farthest = maxf(farthest, absf(lamp.global_position.x))
	check(farthest > 0.4, "pushed lamp: %f" % farthest)
	check(error_of(rope, 1.5) < 0.01, "length while pushed")
	person.queue_free()
	anchor.position = Vector3(50, 4, 0)
	for i in 4:
		await physics_frame
	check(rope.get_points()[0].distance_to(anchor.global_position) < 0.001, "follows its anchor")
	anchor.free()
	for i in 4:
		await physics_frame
	check(rope.get_points()[0].is_finite(), "survives a freed anchor")
	lamp.free()
	for i in 4:
		await physics_frame
	stage.queue_free()
	await process_frame
	await process_frame
	print("ROPES checks=", checks, " failures=", failures, " worst length error=", worst, " 30/120 apart=", apart, " nearest to the walker=", deepest)
	quit(1 if failures else 0)
