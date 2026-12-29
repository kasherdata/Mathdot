extends SceneTree
const ANGULAR_EPS := 0.00001
const POINT_EPS := 0.000002
var failures: Array[String] = []
var checks := 0
func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
func finish(info: Dictionary) -> void:
	info["checks"] = checks
	info["failures"] = failures
	print("ANGULAR_TIR_GPU_RESULT=" + JSON.stringify(info))
	quit(0 if failures.is_empty() else 1)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var fixture = JSON.parse_string(FileAccess.get_file_as_string("res://fixture.json"))
	if typeof(fixture) != TYPE_DICTIONARY or not fixture.has("rows"):
		check(false, "missing input fixture")
		finish({})
		return
	var rows: Array = fixture.rows
	if rows.size() != 525:
		check(false, "fixed authored fixture size")
		finish({})
		return
	var rd := RenderingServer.create_local_rendering_device()
	if rd == null:
		check(false, "no local RenderingDevice; actual Vulkan device required")
		finish({})
		return
	var source := RDShaderSource.new()
	source.source_compute = FileAccess.get_file_as_string("res://fixture.glsl")
	var spirv := rd.shader_compile_spirv_from_source(source)
	var err := spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		check(false, "shader compile " + err)
		rd.free()
		finish({})
		return
	var shader := rd.shader_create_from_spirv(spirv)
	var pipe := rd.compute_pipeline_create(shader)
	var data := PackedByteArray()
	data.resize(rows.size() * 32)
	for i in range(rows.size()):
		for j in range(8):
			data.encode_float(i * 32 + j * 4, float(rows[i].input[j]))
	var buffers: Array[RID] = [rd.storage_buffer_create(data.size(), data), rd.storage_buffer_create(rows.size() * 48)]
	var uniforms: Array[RDUniform] = []
	for i in range(buffers.size()):
		var uniform := RDUniform.new()
		uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		uniform.binding = i
		uniform.add_id(buffers[i])
		uniforms.append(uniform)
	var set0 := rd.uniform_set_create(uniforms, shader, 0)
	var push := PackedByteArray()
	push.resize(16)
	push.encode_u32(0, rows.size())
	var list := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list, pipe)
	rd.compute_list_bind_uniform_set(list, set0, 0)
	rd.compute_list_set_push_constant(list, push, push.size())
	rd.compute_list_dispatch(list, ceili(float(rows.size()) / 64.0), 1, 1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var result := rd.buffer_get_data(buffers[1])
	var counts := [0,0,0,0]
	var angular_max := 0.0
	var direct_max := 0.0
	var point_max := 0.0
	var point_naive_max := 0.0
	var naive_wrong := 0
	var direct_bad := 0
	for i in range(rows.size()):
		var off := i * 48
		var expect: Dictionary = rows[i]
		var status := result.decode_float(off + 32)
		var wanted := int(expect.status)
		check(status == float(wanted), "status %d" % i)
		if status >= 0.0 and status <= 3.0 and status == floor(status):
			counts[int(status)] += 1
		else:
			check(false, "invalid status %d" % i)
		var candidate: Array[float] = []
		var baseline: Array[float] = []
		for j in range(4):
			candidate.append(result.decode_float(off + j * 4))
			baseline.append(result.decode_float(off + 16 + j * 4))
		for v in candidate + baseline:
			check(is_finite(v), "finite %d" % i)
		if wanted == 0:
			for j in range(4):
				check(candidate[j] == -1.0 and baseline[j] == -1.0, "explicit refusal %d" % i)
		elif wanted == 2:
			for j in range(4):
				check(candidate[j] == 0.0 and baseline[j] == 0.0, "exact TIR zero %d" % i)
		elif wanted == 3:
			var e := absf(candidate[0] - float(expect.expected[0]))
			point_max = maxf(point_max,e)
			point_naive_max = maxf(point_naive_max,absf(baseline[0]-float(expect.expected[0])))
			check(e <= POINT_EPS, "point cosine %d" % i)
			check(candidate[1] == float(expect.expected[1]), "point TIR classification %d" % i)
			if baseline[1] != float(expect.expected[1]):
				naive_wrong += 1
		else:
			var e := 0.0
			var b := 0.0
			for j in range(4):
				e=maxf(e,absf(candidate[j]-float(expect.expected[j])))
				b=maxf(b,absf(baseline[j]-float(expect.expected[j])))
				check(candidate[j]>=-0.0000005 and candidate[j]<=1.0000005, "energy %d" % i)
			angular_max=maxf(angular_max,e)
			direct_max=maxf(direct_max,b)
			check(e<=ANGULAR_EPS,"angular power %d" % i)
			if b>ANGULAR_EPS:
				direct_bad+=1
	check(counts==[102,129,42,252],"exact authored/refused/TIR/point counts")
	rd.free_rid(set0)
	for b in buffers:
		rd.free_rid(b)
	rd.free_rid(pipe)
	rd.free_rid(shader)
	rd.free()
	finish({"counts":counts,"angular_max":angular_max,"direct_max":direct_max,"direct_above_tol":direct_bad,"point_max":point_max,"point_naive_max":point_naive_max,"naive_wrong_class":naive_wrong})
