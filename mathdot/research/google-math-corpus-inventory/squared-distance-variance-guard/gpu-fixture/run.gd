extends SceneTree

# Exact oracle uses integer coordinates in 1/256 units and q = distance^2 * 65536.
# All values <= MAX_Q are exactly representable in binary32 after division by 65536.
const SIZE := 8
const MAX_Q := 16777215
const QUERIES := 8192
const MAGIC := 0x53444647
const WEIGHT_DEN := 16777216 # 256^3

var rd: RenderingDevice
var shader: RID
var pipeline: RID
var sampler: RID
var output_path := "user://squared_sdf_gpu_results.json"

func _initialize() -> void:
	call_deferred("_run")

func _fail(message: String) -> void:
	push_error(message)
	print("MATHDOT_SDF_GPU_FIXTURE_BLOCKED: ", message)
	quit(2)

func _index(x: int, y: int, z: int) -> int:
	return x + SIZE * (y + SIZE * z)

func _point_q(p: Vector3i) -> int:
	var d := p - Vector3i(3 * 256 + 77, 2 * 256 + 41, 4 * 256 + 151)
	return d.x * d.x + d.y * d.y + d.z * d.z

func _box_q(p: Vector3i, lo: Vector3i, hi: Vector3i) -> int:
	var x: int = maxi(maxi(lo.x - p.x, p.x - hi.x), 0)
	var y: int = maxi(maxi(lo.y - p.y, p.y - hi.y), 0)
	var z: int = maxi(maxi(lo.z - p.z, p.z - hi.z), 0)
	return x*x+y*y+z*z

func _true_q(field: String, p: Vector3i) -> int:
	if field == "point":
		return _point_q(p)
	if field == "box":
		return _box_q(p, Vector3i(453, 639, 781), Vector3i(1003, 1191, 1427))
	if field == "union":
		return mini(_box_q(p, Vector3i(453, 639, 781), Vector3i(1003, 1191, 1427)), _box_q(p, Vector3i(105, 1080, 222), Vector3i(450, 1611, 630)))
	return -1 # stress field is NOT a valid distance field

func _field_values(field: String) -> PackedInt32Array:
	var result := PackedInt32Array()
	result.resize(SIZE*SIZE*SIZE)
	for z in range(SIZE):
		for y in range(SIZE):
			for x in range(SIZE):
				var q := _true_q(field, Vector3i(x*256,y*256,z*256))
				if field == "stress":
					# Checker-like huge slope plus irregular low/high values.
					var h: int = (x*73856093 ^ y*19349663 ^ z*83492791) & MAX_Q
					q = MAX_Q-h if ((x+y+z)&1)==1 else h
				result[_index(x,y,z)] = mini(MAX_Q, q)
	return result

func _texture(q: PackedInt32Array) -> RID:
	var bytes := PackedByteArray()
	bytes.resize(q.size()*4)
	for i in range(q.size()):
		bytes.encode_float(i*4, float(q[i])/65536.0)
	var fmt := RDTextureFormat.new()
	fmt.format = RenderingDevice.DATA_FORMAT_R32_SFLOAT
	fmt.texture_type = RenderingDevice.TEXTURE_TYPE_3D
	fmt.width = SIZE
	fmt.height = SIZE
	fmt.depth = SIZE
	fmt.array_layers = 1
	fmt.mipmaps = 1
	fmt.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	if not rd.texture_is_format_supported_for_usage(fmt.format, fmt.usage_bits) or not rd.sampler_is_format_supported_for_filter(fmt.format, RenderingDevice.SAMPLER_FILTER_LINEAR):
		return RID()
	var initial: Array[PackedByteArray] = [bytes]
	return rd.texture_create(fmt, RDTextureView.new(), initial)

func _uniform(kind: int, binding: int, ids: Array[RID]) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = kind
	u.binding = binding
	for id in ids:
		u.add_id(id)
	return u

func _lerp_floor(a: int, b: int, t: int) -> int:
	return ((256-t)*a+t*b)>>8

func _corners(q: PackedInt32Array, base: Vector3i) -> Array[int]:
	var a: Array[int] = []
	for i in range(8):
		a.append(q[_index(base.x+(i&1),base.y+((i>>1)&1),base.z+((i>>2)&1))])
	return a

func _weights_numer(q: Array[int], t: Vector3i) -> int:
	var total := 0
	for i in range(8):
		var wx: int = t.x if (i&1)!=0 else 256-t.x
		var wy: int = t.y if (i&2)!=0 else 256-t.y
		var wz: int = t.z if (i&4)!=0 else 256-t.z
		total += q[i]*wx*wy*wz
	return total

func _stats() -> Dictionary:
	return {"queries":0, "integer_parity_errors":0, "integer_lower_errors":0, "exact_geometry_errors":0, "nonfinite_outputs":0, "corner_sampler_errors":0, "max_abs_raw_q_error":0.0, "max_positive_raw_q_error":0.0, "raw_filter_overshoots":0, "guard4_filter_breaches":0, "guard8_filter_breaches":0, "aligned_filter_breaches":0, "raw_geometry_false_clear":0, "guard4_geometry_false_clear":0, "guard8_geometry_false_clear":0, "aligned_geometry_false_clear":0, "integer_geometry_false_clear":0, "exact_clear_tests":0, "integer_clear_tests":0, "guard4_clear_tests":0, "guard8_clear_tests":0}

func _dispatch_field(field: String) -> Dictionary:
	var q := _field_values(field)
	var tex := _texture(q)
	if not tex.is_valid():
		return {"error":"R32_SFLOAT 3D texture creation unsupported"}
	var rng := RandomNumberGenerator.new()
	rng.seed = 0x4d534446
	var bytes := PackedByteArray()
	bytes.resize(QUERIES*8*4)
	var choices := [7,8,9,15,16,17,127,128,129,247,248,249,255,256]
	var names := ["aligned_4bit","dyadic_8bit","phase_boundaries","centers"]
	for i in range(QUERIES):
		var b := Vector3i(rng.randi_range(0,6),rng.randi_range(0,6),rng.randi_range(0,6))
		var t := Vector3i()
		match i%4:
			0: t = Vector3i(rng.randi_range(0,16)*16,rng.randi_range(0,16)*16,rng.randi_range(0,16)*16)
			1: t = Vector3i(rng.randi_range(0,256),rng.randi_range(0,256),rng.randi_range(0,256))
			2: t = Vector3i(choices[rng.randi_range(0,choices.size()-1)],choices[rng.randi_range(0,choices.size()-1)],choices[rng.randi_range(0,choices.size()-1)])
			3: t = Vector3i(rng.randi_range(0,1)*256,rng.randi_range(0,1)*256,rng.randi_range(0,1)*256)
		var vals := [b.x,b.y,b.z,t.x,t.y,t.z,0,0]
		for k in range(8):
			bytes.encode_u32((i*8+k)*4,vals[k])
	var query_buffer := rd.storage_buffer_create(bytes.size(),bytes)
	var result_buffer := rd.storage_buffer_create(QUERIES*12*4)
	var texture_ids: Array[RID] = [sampler, tex]
	var query_ids: Array[RID] = [query_buffer]
	var result_ids: Array[RID] = [result_buffer]
	var uniforms: Array[RDUniform] = [
		_uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,texture_ids),
		_uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,1,query_ids),
		_uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,2,result_ids)]
	var us := rd.uniform_set_create(uniforms,shader,0)
	if not query_buffer.is_valid() or not result_buffer.is_valid() or not us.is_valid():
		return {"error":"invalid RD buffer or uniform set"}
	var cmd := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cmd,pipeline)
	rd.compute_list_bind_uniform_set(cmd,us,0)
	rd.compute_list_dispatch(cmd,QUERIES>>6,1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var got := rd.buffer_get_data(result_buffer)
	if got.size()!=QUERIES*12*4:
		return {"error":"wrong result buffer length"}
	var groups := {}
	for n in names:
		groups[n]=_stats()
	for i in range(QUERIES):
		var group: Dictionary = groups[names[i%4]]
		group["queries"] += 1
		var qo := i*8*4
		var b := Vector3i(bytes.decode_u32(qo),bytes.decode_u32(qo+4),bytes.decode_u32(qo+8))
		var t := Vector3i(bytes.decode_u32(qo+12),bytes.decode_u32(qo+16),bytes.decode_u32(qo+20))
		var c := _corners(q,b)
		var num := _weights_numer(c,t)
		# Numerator <= 2^48; converting to double then dividing by 2^24 is exact.
		var ideal := float(num)/float(WEIGHT_DEN)
		var vq: int = t.x*(256-t.x)+t.y*(256-t.y)+t.z*(256-t.z)
		var ideal_lower := maxf(0.0,ideal-float(vq))
		var x0 := _lerp_floor(c[0],c[1],t.x)
		var x1 := _lerp_floor(c[2],c[3],t.x)
		var x2 := _lerp_floor(c[4],c[5],t.x)
		var x3 := _lerp_floor(c[6],c[7],t.x)
		var yi0 := _lerp_floor(x0,x1,t.y)
		var yi1 := _lerp_floor(x2,x3,t.y)
		var expected_int := _lerp_floor(yi0,yi1,t.z)
		var expected_lower := maxi(0,expected_int-vq)
		var maxd := [0,0,0]
		var qsum := 0
		for k in range(8):
			qsum += c[k]
			for axis in range(3):
				var bit := 1<<axis
				if (k&bit)==0:
					maxd[axis]=maxi(maxd[axis],absi(c[k]-c[k|bit]))
		var grad: int = maxd[0]+maxd[1]+maxd[2]
		var o := i*12*4
		var raw := got.decode_float(o)
		var int_filtered := got.decode_u32(o+4)
		var gpu_vq := got.decode_u32(o+8)
		var gpu_grad := got.decode_u32(o+12)
		var lower0 := got.decode_float(o+16)
		var lower4 := got.decode_float(o+20)
		var lower8 := got.decode_float(o+24)
		var lower_a := got.decode_float(o+28)
		var lower_i := got.decode_u32(o+32)
		if got.decode_u32(o+44)!=MAGIC or got.decode_u32(o+36)!=qsum or got.decode_u32(o+40)!=c[0] or int_filtered!=expected_int or gpu_vq!=vq or gpu_grad!=grad or lower_i!=expected_lower:
			group["integer_parity_errors"] += 1
		if int_filtered*WEIGHT_DEN>num or float(lower_i)>ideal_lower:
			group["integer_lower_errors"] += 1
		if not is_finite(raw) or not is_finite(lower0) or not is_finite(lower4) or not is_finite(lower8) or not is_finite(lower_a):
			group["nonfinite_outputs"] += 1
			continue
		group["max_abs_raw_q_error"] = maxf(group["max_abs_raw_q_error"],absf(raw-ideal))
		group["max_positive_raw_q_error"] = maxf(group["max_positive_raw_q_error"],raw-ideal)
		if raw>ideal:
			group["raw_filter_overshoots"] += 1
		if lower4>ideal_lower:
			group["guard4_filter_breaches"] += 1
		if lower8>ideal_lower:
			group["guard8_filter_breaches"] += 1
		if (i%4==0 or i%4==3) and lower_a>ideal_lower:
			group["aligned_filter_breaches"] += 1
		if i%4==3 and raw!=ideal:
			group["corner_sampler_errors"] += 1
		var truth := _true_q(field,b*256+t)
		if truth>=0:
			if num > (truth+vq)*WEIGHT_DEN:
				group["exact_geometry_errors"] += 1
			# Strict > actual d^2 at the query can falsely clear a tangent sphere.
			if lower0>float(truth): group["raw_geometry_false_clear"] += 1
			if lower4>float(truth): group["guard4_geometry_false_clear"] += 1
			if lower8>float(truth): group["guard8_geometry_false_clear"] += 1
			if (i%4==0 or i%4==3) and lower_a>float(truth): group["aligned_geometry_false_clear"] += 1
			if lower_i>truth: group["integer_geometry_false_clear"] += 1
			var radii_sq: Array[int] = [maxi(0,truth-1),truth,truth+1,655,4096,65536]
			for r2 in radii_sq:
				if truth>r2:
					group["exact_clear_tests"] += 1
					if lower_i>r2: group["integer_clear_tests"] += 1
					if lower4>float(r2): group["guard4_clear_tests"] += 1
					if lower8>float(r2): group["guard8_clear_tests"] += 1
	rd.free_rid(us)
	rd.free_rid(result_buffer)
	rd.free_rid(query_buffer)
	rd.free_rid(tex)
	return {"field":field, "distance_field":field!="stress", "groups":groups}

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	for i in range(args.size()-1):
		if args[i]=="--out":
			output_path=args[i+1]
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		_fail("No local Vulkan RenderingDevice (do not use headless dummy renderer)")
		return
	var source := RDShaderSource.new()
	source.source_compute=FileAccess.get_file_as_string("res://kernel.glsl.txt")
	var spirv := rd.shader_compile_spirv_from_source(source)
	if spirv==null:
		_fail("SPIR-V compilation returned null")
		return
	var err := spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		_fail("Shader compile: "+err)
		return
	shader=rd.shader_create_from_spirv(spirv)
	if not shader.is_valid():
		_fail("Invalid shader RID")
		return
	pipeline=rd.compute_pipeline_create(shader)
	if not pipeline.is_valid():
		_fail("Invalid pipeline RID")
		return
	var state := RDSamplerState.new()
	state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	state.repeat_w=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	sampler=rd.sampler_create(state)
	if not sampler.is_valid():
		_fail("Invalid sampler RID")
		return
	var fields: Array = []
	var checks := {"integer_pass":true,"empirical_hardware_guard4_pass":true,"corner_sampler_pass":true}
	for field in ["point","box","union","stress"]:
		var result := _dispatch_field(field)
		if result.has("error"):
			_fail(str(result["error"]))
			return
		fields.append(result)
		for group in result["groups"].values():
			for key in ["integer_parity_errors","integer_lower_errors","exact_geometry_errors","integer_geometry_false_clear"]:
				if group[key]!=0: checks["integer_pass"]=false
			for key in ["guard4_filter_breaches","guard4_geometry_false_clear","nonfinite_outputs"]:
				if group[key]!=0: checks["empirical_hardware_guard4_pass"]=false
			if group["corner_sampler_errors"]!=0: checks["corner_sampler_pass"]=false
	var report := {"fixture":"squared-sdf-hardware-filter-v1", "adapter":rd.get_device_name(), "vendor":rd.get_device_vendor_name(), "pipeline_cache_uuid":rd.get_device_pipeline_cache_uuid(), "version":Engine.get_version_info(), "queries_per_field":QUERIES, "cases":fields, "checks":checks, "hardware_margin_note":"Empirical only; not universal hardware proof; exact dyadic integer path separate."}
	var file := FileAccess.open(output_path,FileAccess.WRITE)
	if file==null:
		_fail("Cannot write output "+output_path)
		return
	file.store_string(JSON.stringify(report,"  "))
	file.close()
	rd.free_rid(sampler)
	rd.free_rid(pipeline)
	rd.free_rid(shader)
	rd.free()
	print("MATHDOT_SDF_GPU_FIXTURE: ",JSON.stringify(checks)," output=",ProjectSettings.globalize_path(output_path))
	quit(0 if checks["integer_pass"] and checks["empirical_hardware_guard4_pass"] and checks["corner_sampler_pass"] else 1)
