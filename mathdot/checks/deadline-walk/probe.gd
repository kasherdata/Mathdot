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
	var small: RefCounted = ClassDB.instantiate("MathdotDeadlineWalk")
	if not small.call("configure", PackedInt32Array([0,2,3]), PackedInt32Array([0,1,1]), PackedFloat64Array([0.5,0.5,1.0]), PackedInt32Array([1]),2):
		fail("small graph configure failed")
		return
	var p: PackedFloat64Array = small.call("get_transition_probabilities",0,0)
	var base: float = small.call("get_log_arrival_probability",0,0)
	if p.size()!=2 or absf(p[0]-1.0/3.0)>1e-12 or absf(p[1]-2.0/3.0)>1e-12 or absf(exp(base)-0.75)>1e-12:
		fail("conditional transition or reported base probability was wrong")
		return
	if not small.call("can_arrive",0,0) or small.call("can_arrive",2,0) or small.call("sample_next",0,0,0.0)!=0 or small.call("sample_next",0,0,0.9)!=1 or small.call("sample_next",0,0,1.0)!=-1:
		fail("reachability, sample boundary, or invalid-input contract failed")
		return
	if not small.call("configure",PackedInt32Array([0,1]),PackedInt32Array([0]),PackedFloat64Array([1e-200]),PackedInt32Array([0]),400):
		fail("rare walk configure failed")
		return
	if not small.call("can_arrive",0,0) or absf(float(small.call("get_log_arrival_probability",0,0))-400.0*log(1e-200))>1e-7 or small.call("sample_next",0,0,0.9)!=0:
		fail("rare event underflow")
		return
	print("2000 seeded walks + exact repeat reached goal, 300150 legal transitions, setup_usec=", setup_usec, ", elapsed_usec=", Time.get_ticks_usec()-t0, ", log_probability=", walker.call("get_log_arrival_probability", 0, start))
	quit(0)
