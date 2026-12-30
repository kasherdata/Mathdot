extends SceneTree
# Actual hardware acceptance fixture. Never invoke via headless dummy renderer for a hardware claim.
const BASE := "res://"
var rd: RenderingDevice
var resources: Array[RID] = []

func _initialize() -> void:
	call_deferred("run")

func read_blob(name: String) -> PackedByteArray:
	return Marshalls.base64_to_raw(FileAccess.get_file_as_string(BASE + name).strip_edges())

func track(rid: RID) -> RID:
	if rid.is_valid():
		resources.append(rid)
	return rid

func clean() -> void:
	if rd != null:
		for i in range(resources.size() - 1, -1, -1):
			rd.free_rid(resources[i])
		resources.clear()
		rd.free()
		rd = null

func finish(code: int, reason: String) -> void:
	print("DUST_FIXTURE_RESULT code=", code, " reason=", reason)
	clean()
	quit(code)

func buffer_uniform(binding: int, rid: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding = binding
	u.add_id(rid)
	return u

func run() -> void:
	var header: Variant = JSON.parse_string(FileAccess.get_file_as_string(BASE + "fixture_header.json"))
	if not header is Dictionary:
		finish(2, "bad fixture header")
		return
	var profiles := int(header["profile_count"])
	var count := int(header["query_count"])
	var atlas := read_blob("atlas_rg16f.b64")
	var params := read_blob("params_f32.b64")
	var queries := read_blob("queries_f32.b64")
	var expected_bytes := read_blob("expected_f32.b64")
	if atlas.size() != profiles * 16 * 16 * 4 or params.size() != profiles * 9 * 16 or queries.size() != count * 32 or expected_bytes.size() != count * 40:
		finish(2, "fixture size mismatch")
		return
	var expected := expected_bytes.to_float32_array()
	var input_queries := queries.to_float32_array()
	rd = RenderingServer.create_local_rendering_device()
	if rd == null:
		finish(2, "RenderingDevice unavailable, no hardware attempt")
		return
	var gpu_name := rd.get_device_name()
	print("DUST_DEVICE ", gpu_name, " vendor=", rd.get_device_vendor_name(), " type=", rd.get_device_type(), " api=", rd.get_device_api_version())
	# Known software renderers can exercise syntax but are not acceptance hardware.
	var low_name := gpu_name.to_lower()
	var software := low_name.contains("llvmpipe") or low_name.contains("lavapipe") or low_name.contains("swiftshader") or low_name.contains("software") or low_name.contains("basic render")
	if software:
		finish(2, "software graphics device refused for hardware acceptance")
		return
	var format := RDTextureFormat.new()
	format.texture_type = RenderingDevice.TEXTURE_TYPE_2D
	format.format = RenderingDevice.DATA_FORMAT_R16G16_SFLOAT
	format.width = 16
	format.height = profiles * 16
	format.depth = 1
	format.array_layers = 1
	format.mipmaps = 1
	format.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	if not rd.texture_is_format_supported_for_usage(format.format, format.usage_bits):
		finish(2, "RG16F texture sampling unsupported; no substitute format")
		return
	var tex := track(rd.texture_create(format, RDTextureView.new(), [atlas]))
	var sampler_state := RDSamplerState.new()
	sampler_state.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	sampler_state.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	sampler_state.mip_filter = RenderingDevice.SAMPLER_FILTER_NEAREST
	sampler_state.repeat_u = RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	sampler_state.repeat_v = RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var sampler := track(rd.sampler_create(sampler_state))
	var in_rid := track(rd.storage_buffer_create(queries.size(), queries))
	var profile_rid := track(rd.storage_buffer_create(params.size(), params))
	var out_rid := track(rd.storage_buffer_create(count * 32))
	if not tex.is_valid() or not sampler.is_valid() or not in_rid.is_valid() or not profile_rid.is_valid() or not out_rid.is_valid():
		finish(2, "resource creation failed")
		return
	var shfile := load(BASE + "dust.glsl") as RDShaderFile
	if shfile == null:
		finish(2, "shader import missing; import in graphical editor or command line first")
		return
	var spirv := shfile.get_spirv()
	var compile_error := spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not compile_error.is_empty():
		finish(2, "shader compile error " + compile_error)
		return
	var shader := track(rd.shader_create_from_spirv(spirv))
	if not shader.is_valid():
		finish(2, "shader creation failed")
		return
	var sample_uniform := RDUniform.new()
	sample_uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	sample_uniform.binding = 0
	sample_uniform.add_id(sampler)
	sample_uniform.add_id(tex)
	var uniforms: Array[RDUniform] = [sample_uniform, buffer_uniform(1,in_rid), buffer_uniform(2, profile_rid), buffer_uniform(3,out_rid)]
	var uset := track(rd.uniform_set_create(uniforms, shader, 0))
	var pipeline := track(rd.compute_pipeline_create(shader))
	if not uset.is_valid() or not pipeline.is_valid():
		finish(2, "pipeline/uniform-set failure")
		return
	var cl := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipeline)
	rd.compute_list_bind_uniform_set(cl,uset,0)
	rd.compute_list_dispatch(cl,ceili(float(count)/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var raw := rd.buffer_get_data(out_rid)
	if raw.size() != count * 32:
		finish(2, "readback wrong size")
		return
	var actual := raw.to_float32_array()
	var failures := 0
	var admitted := 0
	var refused := 0
	var worst_fp_ratio := 0.0
	var worst_sampler_ratio := 0.0
	var sums := PackedFloat64Array()
	var errors := PackedFloat64Array()
	sums.resize(profiles)
	errors.resize(profiles*4)
	for i in range(count):
		var e := i*10
		var a := i*8
		var finite := true
		for k in range(8):
			if not is_finite(actual[a+k]):
				finite = false
		if not finite:
			failures += 1
			print("NONFINITE query ",i)
			continue
		if expected[e+7] == 0.0:
			refused += 1
			if actual[a+7] != 0.0:
				failures += 1
			for k in range(7):
				if actual[a+k] != -1.0:
					failures += 1
			continue
		admitted += 1
		if actual[a+7] != 1.0:
			failures += 1
			continue
		# FP32 algebra tolerance separate from conservative sampler allowance.
		for k in [0,2,3,4,6]:
			var tol: float = maxf(2e-6, absf(expected[e+k])*1e-4)
			var ratio: float = absf(actual[a+k]-expected[e+k])/tol
			worst_fp_ratio = maxf(worst_fp_ratio,ratio)
			if ratio > 1.0:
				failures += 1
				if failures < 20:
					print("FP32 mismatch query/channel ",i,"/",k," got ",actual[a+k]," expect ",expected[e+k]," allowance ",tol)
		for k in [1,5]:
			var tol: float = expected[e+9] + maxf(2e-6,absf(expected[e+k])*1e-4)
			var ratio: float = absf(actual[a+k]-expected[e+k])/tol
			worst_sampler_ratio = maxf(worst_sampler_ratio,ratio)
			if ratio > 1.0:
				failures += 1
				if failures < 20:
					print("SAMPLER mismatch query/channel ",i,"/",k," got ",actual[a+k]," expect ",expected[e+k]," allowance ",tol)
		var profile := int(input_queries[a+3])
		var ref := expected[e+8]
		sums[profile] += ref*ref
		for k in range(4):
			var err := actual[a+k]-ref
			errors[4*profile+k] += err*err
	for p in range(profiles):
		var metrics: Array[float] = []
		for k in range(4):
			metrics.append(sqrt(errors[p*4+k]/maxf(sums[p],1e-30)))
		print("DUST_PROFILE ", p," old-K/manual-hw-log/fitted/manual-log ",metrics)
		# Verify hardware quality threshold for all reference profiles, independent of algebra agreement.
		if metrics[0] > 0.01 or metrics[1] > 0.01 or metrics[3] > 0.01:
			failures += 1
	var result := {"query_count":count,"admitted":admitted,"refused":refused,"failures":failures,
		"worst_fp_ratio":worst_fp_ratio,"worst_sampler_ratio":worst_sampler_ratio,
		"gpu":gpu_name,"vendor":rd.get_device_vendor_name(),"api":rd.get_device_api_version(),
		"profile_count":profiles}
	var dump := FileAccess.open("user://dust_fixture_readback.bin",FileAccess.WRITE)
	if dump: dump.store_buffer(raw)
	else: failures += 1
	var summary := FileAccess.open("user://dust_fixture_summary.json",FileAccess.WRITE)
	if summary: summary.store_string(JSON.stringify(result))
	else: failures += 1
	print("DUST_COUNTERS ",JSON.stringify(result))
	print("DUST_READBACK_PATH ",ProjectSettings.globalize_path("user://dust_fixture_readback.bin"))
	finish(0 if failures == 0 else 1,"all checks" if failures == 0 else "hardware mismatch")
