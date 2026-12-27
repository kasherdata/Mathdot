extends SceneTree

func fail(message: String) -> void:
	printerr(message)
	quit(1)

func _initialize() -> void:
	if not ClassDB.class_exists("MathdotDeadlineWalk"):
		fail("Missing MathdotDeadlineWalk")
		return
	var walker: RefCounted = ClassDB.instantiate("MathdotDeadlineWalk")
	var offsets := PackedInt32Array([0])
	var targets := PackedInt32Array()
	var probabilities := PackedFloat64Array()
	var size := 20
	var walls := {}
	for y in range(1, 19):
		if y != 6 and y != 15:
			walls[y * size + 10] = true
	for cell in range(size * size):
		var destinations := PackedInt32Array()
		if not walls.has(cell):
			destinations.append(cell)
			for delta in [Vector2i(1,0),Vector2i(-1,0),Vector2i(0,1),Vector2i(0,-1)]:
				var v: Vector2i = Vector2i(cell % size, cell / size) + delta
				if v.x >= 0 and v.x < size and v.y >= 0 and v.y < size and not walls.has(v.y*size+v.x):
					destinations.append(v.y*size+v.x)
		for d in destinations:
			targets.append(d)
			probabilities.append(1.0 / destinations.size())
		offsets.append(targets.size())
	var steps := 150
	var goal := 398
	var start := 0
	var t := Time.get_ticks_usec()
	if not walker.call("configure", offsets, targets, probabilities, PackedInt32Array([goal]), steps):
		fail("configure failed")
		return
	var setup_usec := Time.get_ticks_usec()-t
	var rng := RandomNumberGenerator.new()
	var first := PackedInt32Array()
	var t0 := Time.get_ticks_usec()
	for run in range(2001):
		var state := start
		rng.seed = 42 if run == 2000 else 42+run
		for step in range(steps):
			var uniform := float(rng.randi()) / 4294967296.0
			var next: int = walker.call("sample_next", step, state, uniform)
			if next < 0 or walls.has(next) or not next in targets.slice(offsets[state], offsets[state+1]):
				fail("invalid edge")
				return
			if run == 0:
				first.append(next)
			if run == 2000 and next != first[step]:
				fail("seeded run changed")
				return
			state = next
		if state != goal:
			fail("deadline goal missed")
			return
	print("2000 seeded walks + exact repeat reached goal, 300150 legal transitions, setup_usec=", setup_usec, ", elapsed_usec=", Time.get_ticks_usec()-t0, ", log_probability=", walker.call("get_log_arrival_probability", 0, start))
	quit(0)
