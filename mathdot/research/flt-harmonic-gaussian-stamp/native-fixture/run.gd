extends SceneTree

const TOL: float = 0.0002
const RAW_TOL: float = 0.0003

func _initialize() -> void:
	call_deferred("_run")

func _die(message: String) -> void:
	printerr(message)
	quit(2)

func _dispatch(rd: RenderingDevice, pipeline: RID, uniform_set: RID, n: int, test_mode: int) -> int:
	var push: PackedByteArray = PackedInt32Array([test_mode, n, 0, 0]).to_byte_array()
	var t0: int = Time.get_ticks_usec()
	var cl: int = rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl, pipeline)
	rd.compute_list_bind_uniform_set(cl, uniform_set, 0)
	rd.compute_list_set_push_constant(cl, push, push.size())
	rd.compute_list_dispatch(cl, ceili(float(n) / 64.0), 1, 1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	return Time.get_ticks_usec() - t0

func _uniform(rd: RenderingDevice, shader: RID, input_rid: RID, output_rid: RID) -> RID:
	var u0: RDUniform = RDUniform.new()
	u0.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u0.binding = 0
	u0.add_id(input_rid)
	var u1: RDUniform = RDUniform.new()
	u1.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u1.binding = 1
	u1.add_id(output_rid)
	return rd.uniform_set_create([u0, u1], shader, 0)

func _run() -> void:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	if not parsed is Array:
		_die("cases.json could not be read")
		return
	var cases: Array = parsed
	if cases.size() != 1408:
		_die("unexpected case count")
		return
	var rd: RenderingDevice = RenderingServer.create_local_rendering_device()
	if rd == null:
		_die("no local RenderingDevice; no GPU result")
		return
	var sf: RDShaderFile = load("res://stamp.glsl")
	if sf == null:
		_die("shader file missing or not imported")
		rd.free()
		return
	var spirv: RDShaderSPIRV = sf.get_spirv()
	if spirv == null:
		_die("shader SPIR-V missing")
		rd.free()
		return
	var compile_error: String = spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not compile_error.is_empty():
		_die(compile_error)
		rd.free()
		return
	var shader: RID = rd.shader_create_from_spirv(spirv)
	if not shader.is_valid():
		_die("shader RID invalid")
		rd.free()
		return
	var pipeline: RID = rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():
		_die("pipeline RID invalid")
		rd.free_rid(shader)
		rd.free()
		return
	var input: PackedFloat32Array = PackedFloat32Array()
	var valid_input: PackedFloat32Array = PackedFloat32Array()
	for item in cases:
		var row: PackedFloat32Array = PackedFloat32Array(item["input"])
		input.append_array(row)
		if bool(item["valid"]):
			valid_input.append_array(row)
	var ib: RID = rd.storage_buffer_create(input.size() * 4, input.to_byte_array())
	var output_bytes: PackedByteArray = PackedByteArray()
	output_bytes.resize(cases.size() * 32)
	var ob: RID = rd.storage_buffer_create(output_bytes.size(), output_bytes)
	var us: RID = _uniform(rd, shader, ib, ob)
	if not ib.is_valid() or not ob.is_valid() or not us.is_valid():
		_die("correctness buffers or bindings invalid")
		rd.free()
		return
	_dispatch(rd, pipeline, us, cases.size(), 0)
	var result: PackedFloat32Array = rd.buffer_get_data(ob).to_float32_array()
	var failures: int = 0
	var accepted: int = 0
	var refused: int = 0
	var cand_err: float = 0.0
	var base_err: float = 0.0
	var raw_err: float = 0.0
	var per_family: Dictionary = {}
	if result.size() != cases.size() * 8:
		_die("result size mismatch")
		rd.free()
		return
	for i in range(cases.size()):
		var item: Dictionary = cases[i]
		var j: int = i * 8
		var family: String = item["family"]
		if not per_family.has(family):
			per_family[family] = {"count": 0, "failures": 0, "candidate_max": 0.0, "quadrature_max": 0.0, "raw_max": 0.0}
		var stat: Dictionary = per_family[family]
		stat["count"] += 1
		var fail: bool = false
		for k in range(8):
			if not is_finite(result[j+k]):
				fail = true
		if not bool(item["valid"]):
			refused += 1
			for k in range(8):
				if result[j+k] != 0.0:
					fail = true
		else:
			accepted += 1
			if result[j+6] != 1.0:
				fail = true
			var expected: Array = item["expected"]
			for k in range(2):
				var ec: float = absf(result[j+k] - float(expected[k]))
				var eb: float = absf(result[j+2+k] - float(expected[k]))
				var er: float = absf(result[j+4+k] - float(expected[2+k]))
				cand_err = maxf(cand_err, ec)
				base_err = maxf(base_err, eb)
				raw_err = maxf(raw_err, er)
				stat["candidate_max"] = maxf(float(stat["candidate_max"]), ec)
				stat["quadrature_max"] = maxf(float(stat["quadrature_max"]), eb)
				stat["raw_max"] = maxf(float(stat["raw_max"]), er)
				if ec > TOL or eb > TOL or er > RAW_TOL:
					fail = true
		if fail:
			failures += 1
			stat["failures"] += 1
		per_family[family] = stat
	rd.free_rid(us)
	rd.free_rid(ob)
	rd.free_rid(ib)
	var timing: Dictionary = {}
	if failures == 0:
		var repeated: PackedFloat32Array = PackedFloat32Array()
		for _j in range(16):
			repeated.append_array(valid_input)
		var n: int = repeated.size() / 8
		var t_ib: RID = rd.storage_buffer_create(repeated.size()*4, repeated.to_byte_array())
		var t_bytes: PackedByteArray = PackedByteArray()
		t_bytes.resize(n*32)
		var t_ob: RID = rd.storage_buffer_create(t_bytes.size(), t_bytes)
		var t_us: RID = _uniform(rd, shader, t_ib, t_ob)
		if not t_us.is_valid():
			_die("timing bindings invalid")
			rd.free()
			return
		_dispatch(rd, pipeline, t_us, n, 1)
		_dispatch(rd, pipeline, t_us, n, 2)
		_dispatch(rd, pipeline, t_us, n, 3)
		var times: Dictionary = {"1": [], "2": [], "3": []}
		for it in range(12):
			var order: Array = [1, 2, 3] if it % 2 == 0 else [3, 2, 1]
			for test_mode in order:
				times[str(test_mode)].append(_dispatch(rd, pipeline, t_us, n, int(test_mode)))
		timing = {"queries": n, "host_submit_sync_usec": times}
		rd.free_rid(t_us)
		rd.free_rid(t_ib)
		rd.free_rid(t_ob)
	print(JSON.stringify({"device":rd.get_device_name(),"accepted_expected":accepted,"refused_expected":refused,"failures":failures,"candidate_max":cand_err,"quadrature_max":base_err,"raw_max":raw_err,"family":per_family,"timing":timing}))
	rd.free_rid(pipeline)
	rd.free_rid(shader)
	rd.free()
	quit(0 if failures == 0 else 1)
