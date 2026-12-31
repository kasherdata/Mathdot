extends SceneTree

var rd: RenderingDevice
var objects: Array[RID] = []
var shaders: Dictionary = {}
var failures: Array[String] = []
var rows: Array = []
var root: String
var rng := RandomNumberGenerator.new()

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)
		push_error(label)

func _track(rid: RID) -> RID:
	if rid.is_valid():
		objects.append(rid)
	return rid

func _release_from(start: int) -> void:
	for i in range(objects.size() - 1, start - 1, -1):
		rd.free_rid(objects[i])
	objects.resize(start)

func _shader(name: String) -> bool:
	var source := RDShaderSource.new()
	source.source_compute = FileAccess.get_file_as_string(root.path_join(name + ".comp"))
	if source.source_compute.is_empty():
		_check(false, "missing source " + name)
		return false
	var spirv := rd.shader_compile_spirv_from_source(source)
	if spirv == null or not spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
		_check(false, "compile " + name + " " + (spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE) if spirv != null else "null spirv"))
		return false
	var shader := _track(rd.shader_create_from_spirv(spirv))
	if not shader.is_valid():
		_check(false, "invalid shader " + name)
		return false
	var pipe := _track(rd.compute_pipeline_create(shader))
	if not pipe.is_valid():
		_check(false, "invalid pipeline " + name)
		return false
	shaders[name] = [shader, pipe]
	return true

func _bytes(size: int) -> PackedByteArray:
	var x := PackedByteArray()
	x.resize(size)
	x.fill(0)
	return x

func _buf(data: PackedByteArray) -> RID:
	return _track(rd.storage_buffer_create(data.size(), data))

func _uset(name: String, set_id: int, pairs: Array) -> RID:
	var uniforms: Array[RDUniform] = []
	for pair in pairs:
		var u := RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u.binding = pair[0]
		u.add_id(pair[1])
		uniforms.append(u)
	return _track(rd.uniform_set_create(uniforms, shaders[name][0], set_id))

func _rand_vec() -> Vector3:
	return Vector3(rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0), rng.randf_range(-1.0, 1.0))

func _bone_rows(n: int, mode: String) -> PackedByteArray:
	var data := _bytes(n * 48)
	for i in range(n):
		var axis := _rand_vec().normalized()
		if axis == Vector3.ZERO:
			axis = Vector3.UP
		var b := Basis(axis, rng.randf_range(-PI, PI))
		var t := _rand_vec() * 4.0
		if mode == "affine" or mode == "mirror":
			b.x *= rng.randf_range(0.2, 2.0)
			b.y = b.y * rng.randf_range(0.2, 2.0) + b.x * 0.2
			b.z = b.z * rng.randf_range(0.2, 2.0) - b.y * 0.1
			if mode == "mirror":
				b.x = -b.x
		elif mode == "degenerate":
			if i % 3 == 0:
				b.x = Vector3.ZERO
			elif i % 3 == 1:
				b.y = b.x * 2.0
		elif mode == "identity":
			b = Basis.IDENTITY
			t = Vector3.ZERO
		# Source stores affine rows in 3 consecutive vec4s.
		for r in range(3):
			var k := i * 48 + r * 16
			data.encode_float(k, b.x[r])
			data.encode_float(k + 4, b.y[r])
			data.encode_float(k + 8, b.z[r])
			data.encode_float(k + 12, t[r])
	return data

func _vertices(n: int, delta: bool = false) -> PackedByteArray:
	var data := _bytes(n * 20)
	for i in range(n):
		var v := _rand_vec() * (0.03 if delta else 2.0)
		for k in range(3):
			data.encode_float(i * 12 + k * 4, v[k])
		# Valid oct encodings, two tangent signs, deliberately varied frames.
		var no: int = 32768 | (32768 << 16) if i % 3 == 0 else rng.randi_range(4096, 61439) | (rng.randi_range(4096, 61439) << 16)
		var ta: int = 60000 | ((49151 if i % 2 == 0 else 16384) << 16)
		data.encode_u32(n * 12 + i * 8, no)
		data.encode_u32(n * 12 + i * 8 + 4, ta)
	return data

func _skin(n: int, bones: int, k: int, mode: String) -> PackedByteArray:
	var data := _bytes(n * k * 4)
	for i in range(n):
		var ids: Array[int] = []
		var ws: Array[int] = []
		var total := 0
		for j in range(k):
			ids.append(rng.randi_range(0, bones - 1))
			var w := 0 if (mode == "zero" or (i + j) % 7 == 0) else rng.randi_range(1, 4096)
			ws.append(w)
			total += w
		if mode != "zero" and total == 0:
			ws[0] = 1
			total = 1
		if total > 0:
			var sum := 0
			for j in range(k - 1):
				ws[j] = int(float(ws[j]) * 65535.0 / total)
				sum += ws[j]
			ws[k - 1] = 65535 - sum
		for j in range(k / 2):
			data.encode_u32(i * k * 4 + j * 4, ids[2*j] | (ids[2*j+1] << 16))
			data.encode_u32(i * k * 4 + (j + k / 2) * 4, ws[2*j] | (ws[2*j+1] << 16))
	return data

func _constants(n: int, k: int, morph: int, keep: bool = true) -> PackedByteArray:
	var p := _bytes(96)
	var ints := [1, 1, 1, int(morph > 0), n, 3, k, int(k / 2), int(morph > 0), int(morph == 2), 2, int(keep)]
	for i in range(ints.size()):
		p.encode_u32(i * 4, ints[i])
	return p

func _dispatch(name: String, list_id: int, sets: Array, p: PackedByteArray, n: int) -> void:
	rd.compute_list_bind_compute_pipeline(list_id, shaders[name][1])
	for i in range(sets.size()):
		rd.compute_list_bind_uniform_set(list_id, sets[i], i)
	rd.compute_list_set_push_constant(list_id, p, p.size())
	rd.compute_list_dispatch(list_id, ceili(float(n) / 64.0), 1, 1)

func _execute(name: String, sets: Array, p: PackedByteArray, n: int, prep: Array = [], bp: PackedByteArray = PackedByteArray(), bones: int = 0, timing: bool = false) -> Dictionary:
	var start: int = Time.get_ticks_usec()
	if timing:
		rd.capture_timestamp("palette_begin")
	var list_id := rd.compute_list_begin()
	if not prep.is_empty():
		_dispatch("prepare", list_id, prep, bp, bones)
		rd.compute_list_add_barrier(list_id)
	_dispatch(name, list_id, sets, p, n)
	rd.compute_list_end()
	if timing:
		rd.capture_timestamp("palette_end")
	rd.submit()
	rd.sync()
	var wall: int = Time.get_ticks_usec() - start
	var gpu_ns := -1
	if timing:
		var a := -1
		var b := -1
		var count := rd.get_captured_timestamps_count()
		for i in range(count):
			var marker := rd.get_captured_timestamp_name(i)
			if marker == "palette_begin":
				a = rd.get_captured_timestamp_gpu_time(i)
			elif marker == "palette_end":
				b = rd.get_captured_timestamp_gpu_time(i)
		if a >= 0 and b > a:
			gpu_ns = b - a
	return {"wall_us": wall, "gpu_ns_unverified": gpu_ns}

func _compare(a: PackedByteArray, b: PackedByteArray, n: int) -> Dictionary:
	var v := 0
	var frame := 0
	var first := -1
	if a.size() != b.size() or a.size() != n * 20:
		return {"shape_error": true, "position_words": -1, "frame_words": -1, "first": -1}
	for i in range(n * 5):
		if a.decode_u32(i * 4) != b.decode_u32(i * 4):
			if i < n * 3:
				v += 1
			else:
				frame += 1
			if first < 0:
				first = i
	return {"shape_error": false, "position_words": v, "frame_words": frame, "first": first}

func _finite_cache(data: PackedByteArray, bones: int) -> bool:
	if data.size() != bones * 64:
		return false
	for i in range(bones * 16):
		if not is_finite(data.decode_float(i * 4)):
			return false
	return true

func _case(mode: String, n: int, bones: int, k: int, morph: int, benchmark: bool) -> void:
	var mark := objects.size()
	var source := _buf(_vertices(n))
	var skin := _buf(_skin(n, bones, k, mode))
	var mp := _bytes(4)
	mp.encode_float(0, 0.35)
	var morph_weights := _buf(mp)
	var morph_source := _buf(_vertices(n, true) if morph > 0 else _bytes(4))
	var raw_rows := _bone_rows(bones, mode)
	var bone_buffer := _buf(raw_rows)
	var factors := _buf(_bytes(bones * 64))
	var baseline_out := _buf(_bytes(n * 20))
	var candidate_out := _buf(_bytes(n * 20))
	var bs := [_uset("baseline", 0, [[1, baseline_out], [2, morph_weights]]), _uset("baseline", 1, [[0, source], [1, skin], [2, morph_source]]), _uset("baseline", 2, [[0, bone_buffer]])]
	var cs := [_uset("candidate", 0, [[1, candidate_out], [2, morph_weights]]), _uset("candidate", 1, [[0, source], [1, skin], [2, morph_source]]), _uset("candidate", 2, [[0, bone_buffer], [1, factors]])]
	var prep := [_uset("prepare", 0, [[0, bone_buffer], [1, factors]])]
	var valid := true
	for rid in bs + cs + prep:
		if not rid.is_valid():
			valid = false
	_check(valid, "uniform sets " + mode)
	if not valid:
		_release_from(mark)
		return
	var p := _constants(n, k, morph)
	var bp := _bytes(16)
	bp.encode_u32(0, bones)
	# Preparation push block is one uint; the generator declares explicit 16-byte padding.
	_execute("baseline", bs, p, n)
	_execute("candidate", cs, p, n, prep, bp, bones)
	var base := rd.buffer_get_data(baseline_out)
	var fast := rd.buffer_get_data(candidate_out)
	var cmp := _compare(base, fast, n)
	var label := "%s/%d/%d/%d/%d" % [mode, n, bones, k, morph]
	_check(not cmp.shape_error and cmp.position_words == 0 and cmp.frame_words == 0, "raw parity " + label + " " + str(cmp))
	var is_ok := _finite_cache(rd.buffer_get_data(factors), bones)
	_check(is_ok, "finite prepared factors " + label)
	# Independent native invocation of baseline must remain exact after candidate.
	_execute("baseline", bs, p, n)
	_check(base == rd.buffer_get_data(baseline_out), "baseline repeat " + label)
	# Off mode: candidate source must leave native ordinary skinning path untouched.
	var off := _constants(n, k, morph, false)
	_execute("baseline", bs, off, n)
	_execute("candidate", cs, off, n)
	_check(rd.buffer_get_data(baseline_out) == rd.buffer_get_data(candidate_out), "off-mode raw parity " + label)
	# Re-upload same allocation's changed pose, run true fresh preparation.
	var next_rows := _bone_rows(bones, "rigid" if mode == "identity" else mode)
	_check(rd.buffer_update(bone_buffer, 0, next_rows.size(), next_rows) == OK, "pose upload " + label)
	_execute("baseline", bs, p, n)
	# Deliberately stale factor pass is a negative control, never an admitted candidate.
	_execute("candidate", cs, p, n)
	var stale := _compare(rd.buffer_get_data(baseline_out), rd.buffer_get_data(candidate_out), n)
	if mode != "zero":
		_check(stale.position_words > 0 or stale.frame_words > 0, "stale control did not distinguish pose " + label)
	_execute("candidate", cs, p, n, prep, bp, bones)
	var changed := _compare(rd.buffer_get_data(baseline_out), rd.buffer_get_data(candidate_out), n)
	_check(not changed.shape_error and changed.position_words == 0 and changed.frame_words == 0, "changed-pose raw parity " + label)
	var row := {"label": label, "parity": cmp, "changed_pose": changed, "stale_control": stale, "timing": []}
	if benchmark and failures.is_empty() and cmp.position_words == 0 and cmp.frame_words == 0 and changed.position_words == 0 and changed.frame_words == 0 and is_ok:
		for w in range(4):
			_execute("baseline", bs, p, n)
			_execute("candidate", cs, p, n, prep, bp, bones)
		for i in range(24):
			for name in (["baseline", "candidate"] if i % 2 == 0 else ["candidate", "baseline"]):
				var rec := _execute(name, bs if name == "baseline" else cs, p, n, prep if name == "candidate" else [], bp, bones, true)
				rec["name"] = name
				rec["pair"] = i
				row.timing.append(rec)
	rows.append(row)
	_release_from(mark)

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		push_error("Usage: --script run.gd -- GENERATED_DIRECTORY")
		quit(2)
		return
	root = args[0]
	rng.seed = 3120658
	rd = RenderingServer.create_local_rendering_device()
	if rd == null:
		push_error("No local RenderingDevice: real Vulkan required, not headless/dummy")
		quit(2)
		return
	for name in ["baseline", "candidate", "prepare"]:
		if not _shader(name):
			_release_from(0)
			rd.free()
			quit(2)
			return
	for mode in ["rigid", "affine", "mirror", "degenerate", "identity", "zero"]:
		for k in [4, 8]:
			for morph in [0, 1, 2]:
				_case(mode, 263, 24, k, morph, false)
	_case("rigid", 20000, 96, 4, 0, true)
	_case("affine", 50000, 256, 8, 0, true)
	print("MATHDOT_BONE_PALETTE ", JSON.stringify({"rows": rows, "failures": failures, "device": rd.get_device_name(), "vendor": rd.get_device_vendor_name(), "gpu_timestamp_status": "unverified; inspect marker provenance separately", "result": "PASS_RAW_ONLY" if failures.is_empty() else "FAIL"}))
	_release_from(0)
	rd.free()
	quit(0 if failures.is_empty() else 1)
