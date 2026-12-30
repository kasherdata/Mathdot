extends SceneTree
# Standalone review-only compute acceptance. Run with a real RenderingDevice; no game resources.
func uniform(kind: int, binding: int, ids: Array[RID]) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = kind
	u.binding = binding
	for id in ids:
		u.add_id(id)
	return u

func image_texture(rd: RenderingDevice, w: int, h: int, bytes: PackedByteArray) -> RID:
	var fmt := RDTextureFormat.new()
	fmt.width = w
	fmt.height = h
	fmt.depth = 1
	fmt.array_layers = 1
	fmt.mipmaps = 1
	fmt.texture_type = RenderingDevice.TEXTURE_TYPE_2D
	fmt.format = RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT
	fmt.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	return rd.texture_create(fmt, RDTextureView.new(), [bytes])

func _initialize() -> void:
	call_deferred("run")

func fail(msg: String) -> void:
	printerr(msg)
	quit(1)

func run() -> void:
	var rd := RenderingServer.create_local_rendering_device()
	if rd == null:
		fail("No local RenderingDevice. Run using real Vulkan or supported D3D12, not dummy/headless.")
		return
	var root := ProjectSettings.globalize_path("res://../../../servers/rendering/storage/ltc/")
	var d1 := FileAccess.get_file_as_bytes(root.path_join("ltc_lut1.dds"))
	var d2 := FileAccess.get_file_as_bytes(root.path_join("ltc_lut2.dds"))
	if d1.size() != 65684 or d2.size() != 65684:
		fail("Pinned LTC DDS missing or changed.")
		return
	var t1 := image_texture(rd, 64, 64, d1.slice(148))
	var p2 := d2.slice(148)
	var atlas := PackedByteArray()
	atlas.resize(128 * 256 * 16)
	# F82 off: only original RGB top-left is read. Alpha and unused atlas texels are zero.
	for y in range(64):
		for x in range(64):
			for b in range(12):
				atlas[(y * 128 + x) * 16 + b] = p2[(y * 64 + x) * 16 + b]
	var t2 := image_texture(rd, 128, 256, atlas)
	if not t1.is_valid() or not t2.is_valid():
		fail("RGBA32F texture creation failed on this device.")
		return
	var ss := RDSamplerState.new()
	ss.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	ss.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	ss.repeat_u = RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	ss.repeat_v = RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var samp := rd.sampler_create(ss)
	var src := RDShaderSource.new()
	src.source_compute = FileAccess.get_file_as_string("res://fixture.comp")
	var spirv := rd.shader_compile_spirv_from_source(src)
	var error := spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not error.is_empty():
		fail("Compute compilation failed: " + error)
		return
	var shader := rd.shader_create_from_spirv(spirv)
	var pipeline := rd.compute_pipeline_create(shader)
	if not shader.is_valid() or not pipeline.is_valid():
		fail("Invalid compute shader or pipeline")
		return
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	if not data is Dictionary or not data.has("cases"):
		fail("Invalid case manifest")
		return
	var cases: Array = data["cases"]
	var buffer := PackedFloat32Array()
	var ranges: Array[Vector2i] = []
	var num := 0
	for c in cases:
		var start := num
		for poly in c["polys"]:
			if poly.size() < 3 or poly.size() > 8:
				fail("Invalid polygon count")
				return
			for v in c["n"]:
				buffer.append(float(v))
			buffer.append(float(c["rough"]))
			for v in c["v"]:
				buffer.append(float(v))
			buffer.append(float(poly.size()))
			for v in c["f0"]:
				buffer.append(float(v))
			buffer.append(0.0)
			for p in range(8):
				if p < poly.size():
					for v in poly[p]:
						buffer.append(float(v))
				else:
					buffer.append_array(PackedFloat32Array([0.0,0.0,0.0]))
				buffer.append(0.0)
			num += 1
		ranges.append(Vector2i(start,num))
	if num != int(data["polyCount"]) or buffer.size() != num*44:
		fail("Input count/stride mismatch")
		return
	var bytes := buffer.to_byte_array()
	var input := rd.storage_buffer_create(bytes.size(),bytes)
	var output := rd.storage_buffer_create(num*64)
	var uniforms: Array[RDUniform] = [
		uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[samp,t1]),
		uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,1,[samp,t2]),
		uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,2,[input]),
		uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,3,[output])]
	var uset := rd.uniform_set_create(uniforms,shader,0)
	var command := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(command,pipeline)
	rd.compute_list_bind_uniform_set(command,uset,0)
	rd.compute_list_dispatch(command,ceili(float(num)/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var result := rd.buffer_get_data(output).to_float32_array()
	if result.size() != num*16:
		fail("Output stride mismatch")
		return
	var report: Array = []
	var failures := 0
	var finite_failures := 0
	var physical_sq := [0.0,0.0]
	var qualified := 0
	var keys := ["legacy","corrected","legacyHill","correctedHill"]
	for i in range(cases.size()):
		var c: Dictionary = cases[i]
		var rec := {"name":c["name"], "qualified":c["qualified"], "values":[],"errors":[]}
		var finite_case := true
		var vals: Array = []
		for mode in range(4):
			var rgb := Vector3.ZERO
			for j in range(ranges[i].x,ranges[i].y):
				var off := j*16+mode*4
				rgb += Vector3(result[off],result[off+1],result[off+2])
			vals.append(rgb)
			var e: Array = c[keys[mode]]
			var expected := Vector3(float(e[0]),float(e[1]),float(e[2]))
			var delta := (rgb-expected).abs()
			# Provisional numeric tolerance; hardware precision and narrow cases must be reviewed.
			var ok := rgb.is_finite() and delta.x<=0.002+0.005*absf(expected.x) and delta.y<=0.002+0.005*absf(expected.y) and delta.z<=0.002+0.005*absf(expected.z)
			if not rgb.is_finite():
				finite_case = false
				finite_failures += 1
			if not ok:
				failures += 1
			rec["values"].append([rgb.x,rgb.y,rgb.z] if rgb.is_finite() else null)
			rec["errors"].append([delta.x,delta.y,delta.z] if rgb.is_finite() else null)
		if c["qualified"] and finite_case:
			var p: Array = c["physical"]
			var physical := Vector3(float(p[0]),float(p[1]),float(p[2]))
			for mode in range(2):
				physical_sq[mode] += (vals[mode]-physical).length_squared()
			qualified += 1
		report.append(rec)
	var summary := {"case_count":cases.size(),"polygon_count":num,"mode_failures":failures,"nonfinite":finite_failures,"qualified":qualified,"legacy_physical_rms":sqrt(physical_sq[0]/maxi(1,qualified)),"corrected_physical_rms":sqrt(physical_sq[1]/maxi(1,qualified))}
	var file := FileAccess.open("res://gpu-results.json",FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify({"summary":summary,"cases":report},"\t"))
	print(JSON.stringify(summary))
	for id in [uset,pipeline,shader,input,output,t1,t2,samp]:
		rd.free_rid(id)
	quit(0 if failures==0 else 2)
