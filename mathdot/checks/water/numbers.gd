extends SceneTree
## godot --path mathdot/checks/water --script res://numbers.gd
## Runs the module's own compute shaders on the graphics card and compares them with sums done by
## hand on the processor. Also makes, changes and frees water nodes.

const SIZE := 256
const LENGTHS := [211.0, 47.0, 11.0]

var rd: RenderingDevice
var failures := 0


func check(ok: bool, text: String) -> void:
	print(("ok      " if ok else "FAILED  ") + text)
	failures += 0 if ok else 1


func shader(name: String) -> RID:
	var source := RDShaderSource.new()
	source.source_compute = FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://").path_join("../../../modules/mathdot_water/shaders").path_join(name))
	var spirv := rd.shader_compile_spirv_from_source(source)
	check(spirv.compile_error_compute == "", "compiles: " + name + spirv.compile_error_compute)
	return rd.shader_create_from_spirv(spirv)


func texture(format: int, layers: int, data: Array[PackedByteArray] = []) -> RID:
	var tf := RDTextureFormat.new()
	tf.width = SIZE
	tf.height = SIZE
	tf.array_layers = layers
	tf.texture_type = RenderingDevice.TEXTURE_TYPE_2D_ARRAY
	tf.format = format
	tf.usage_bits = RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT
	if format == RenderingDevice.DATA_FORMAT_R32_UINT:
		tf.usage_bits |= RenderingDevice.TEXTURE_USAGE_STORAGE_ATOMIC_BIT
	var rid := rd.texture_create(tf, RDTextureView.new(), data)
	if data.is_empty():
		rd.texture_clear(rid, Color(0, 0, 0, 0), 0, 1, 0, layers)
	return rid


func bind(kind: int, slot: int, ids: Array) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = kind
	u.binding = slot
	for id in ids:
		u.add_id(id)
	return u


func run(s: RID, uniforms: Array[RDUniform], push: PackedByteArray, groups: Vector3i) -> void:
	var pipeline := rd.compute_pipeline_create(s)
	var set_rid := rd.uniform_set_create(uniforms, s, 0)
	var list := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list, pipeline)
	rd.compute_list_bind_uniform_set(list, set_rid, 0)
	rd.compute_list_set_push_constant(list, push, push.size())
	rd.compute_list_dispatch(list, groups.x, groups.y, groups.z)
	rd.compute_list_end()
	rd.submit()
	rd.sync()


func _initialize() -> void:
	rd = RenderingServer.create_local_rendering_device()
	var image := RenderingDevice.UNIFORM_TYPE_IMAGE
	var random := RandomNumberGenerator.new()
	random.seed = 3

	# Forty waves with known height, direction and phase in each tile.
	var waves := []
	var layers: Array[PackedByteArray] = []
	for tile in 3:
		var values := PackedFloat32Array()
		values.resize(SIZE * SIZE * 4)
		var list := []
		for i in 40:
			var n := Vector2i(random.randi_range(-60, 60), random.randi_range(-60, 60))
			if n == Vector2i.ZERO or list.any(func(w): return w[0] == n or w[0] == -n):
				continue
			var h := Vector2(random.randfn(), random.randfn()) * 0.02
			list.append([n, h])
			var at := (posmod(n.y, SIZE) * SIZE + posmod(n.x, SIZE)) * 4
			values[at] = h.x
			values[at + 1] = h.y
			var back := (posmod(-n.y, SIZE) * SIZE + posmod(-n.x, SIZE)) * 4
			values[back + 2] = h.x
			values[back + 3] = -h.y
		waves.append(list)
		layers.append(values.to_byte_array())
	var rest := texture(RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT, 3, layers)
	var moving := texture(RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT, 6)
	var time := 37.25
	var depth := 12.0
	run(shader("waves_spectrum.glsl"), [bind(image, 0, [rest]), bind(image, 1, [moving])], PackedFloat32Array([LENGTHS[0], LENGTHS[1], LENGTHS[2], 1.0, time, 9.81, depth, 1024.0]).to_byte_array(), Vector3i(32, 32, 3))
	var fft := shader("waves_fft.glsl")
	for vertical in 2:
		run(fft, [bind(image, 0, [moving])], PackedInt32Array([vertical, 0, 0, 0]).to_byte_array(), Vector3i(1, SIZE, 6))
	var worst := 0.0
	var largest := 0.0
	for tile in 3:
		var a := rd.texture_get_data(moving, tile * 2).to_float32_array()
		var b := rd.texture_get_data(moving, tile * 2 + 1).to_float32_array()
		for probe in 60:
			var cell := Vector2i(random.randi() % SIZE, random.randi() % SIZE)
			var expected := PackedFloat64Array([0, 0, 0, 0, 0, 0, 0, 0])
			for w in waves[tile]:
				var k: Vector2 = Vector2(w[0]) * TAU / LENGTHS[tile]
				var kl := k.length()
				var omega := sqrt(9.81 * kl * tanh(minf(kl * depth, 20.0)))
				omega = roundf(omega * 1024.0 / TAU) * TAU / 1024.0
				var angle: float = TAU * (w[0].x * cell.x + w[0].y * cell.y) / SIZE - omega * time
				# Height is 2 (a cos - b sin). Everything else follows from it.
				var up: float = 2.0 * (w[1].x * cos(angle) - w[1].y * sin(angle))
				var side: float = 2.0 * (-w[1].x * sin(angle) - w[1].y * cos(angle))
				for i in 8:
					expected[i] += [side * k.x / kl, up, side * k.y / kl, -up * k.x * k.y / kl, side * k.x, side * k.y, -up * k.x * k.x / kl, -up * k.y * k.y / kl][i]
			var at := (cell.y * SIZE + cell.x) * 4
			for i in 8:
				var got := a[at + i] if i < 4 else b[at + i - 4]
				worst = maxf(worst, absf(got - expected[i]))
				largest = maxf(largest, absf(expected[i]))
	check(worst < 2e-4 * largest, "wave heights, movements and slopes: largest error %s, largest value %.2f" % [String.num_scientific(worst), largest])

	# Light through a wavy surface: nothing gets lost, and calm water stays even.
	var sampler := rd.sampler_create(RDSamplerState.new())
	var photons := shader("light_photons.glsl")
	for bumpy in 2:
		var slope_values := PackedFloat32Array()
		var move_values := PackedFloat32Array()
		slope_values.resize(SIZE * SIZE * 4)
		move_values.resize(SIZE * SIZE * 4)
		for y in SIZE:
			for x in SIZE:
				var p := Vector2(x, y) * TAU / SIZE
				slope_values[(y * SIZE + x) * 4] = bumpy * (0.2 * sin(p.x * 5 + p.y * 3) + 0.15 * sin(p.x * 11 - p.y * 7))
				slope_values[(y * SIZE + x) * 4 + 1] = bumpy * (0.12 * sin(p.x * 5 + p.y * 3) - 0.1 * sin(p.x * 11 - p.y * 7))
		var f := RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT
		var slopes := texture(f, 2, [slope_values.to_byte_array(), slope_values.to_byte_array()] as Array[PackedByteArray])
		var moves := texture(f, 2, [move_values.to_byte_array(), move_values.to_byte_array()] as Array[PackedByteArray])
		var hits := texture(RenderingDevice.DATA_FORMAT_R32_UINT, 4)
		var sun := Vector3(-0.4, -1.0, 0.3).normalized()
		var push := PackedFloat32Array([0.3, 0.9, 2.2, 5.0, sun.x, sun.y, sun.z, 1.0, 11.0, 0.0]).to_byte_array()
		push.append_array(PackedInt32Array([512, 0]).to_byte_array())
		var both := RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
		run(photons, [bind(both, 0, [sampler, slopes]), bind(both, 1, [sampler, moves]), bind(image, 2, [hits])], push, Vector3i(64, 64, 1))
		for layer in 4:
			var counted := rd.texture_get_data(hits, layer).to_int32_array()
			var sum := 0.0
			var low := 1e9
			var high := 0.0
			for c in counted:
				sum += c
				low = minf(low, c)
				high = maxf(high, c)
			var mean := sum / counted.size() / 4096.0
			check(absf(mean - 1.0) < 0.002, "%s water, %.1f m deep: mean light %.4f, from %.2f to %.2f" % ["wavy" if bumpy else "calm", [0.3, 0.9, 2.2, 5.0][layer], mean, low / 4096.0, high / 4096.0])
			if not bumpy:
				check(high - low <= 8.0, "calm water throws no pattern")
	rd.free()

	# Making, changing and freeing nodes.
	var other := Node3D.new()
	root.add_child(other)
	for i in 6:
		var water = ClassDB.instantiate("MathdotWaterBody3D")
		root.add_child(water)
		await process_frame
		water.shape = i % 3
		water.look = i % 2
		if i % 3 == 2:
			var curve := Curve3D.new()
			curve.add_point(Vector3.ZERO)
			curve.add_point(Vector3(4, -1, 30))
			water.curve = curve
		await process_frame
		water.wind_speed = 3.0 + i * 4.0
		if i == 3:
			water.reparent(other)
		await process_frame
		water.free()
		await process_frame
	check(true, "six nodes made, changed and freed")
	print("%d failures" % failures)
	quit(1 if failures else 0)
