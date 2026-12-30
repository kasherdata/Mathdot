extends SceneTree
# Isolated actual RenderingDevice acceptance, not automatic game/engine patch.
var rd: RenderingDevice
var resources: Array[RID] = []
func _initialize() -> void:
	call_deferred("run")
func read_blob(name: String) -> PackedByteArray:
	return Marshalls.base64_to_raw(FileAccess.get_file_as_string("res://"+name).strip_edges())
func track(r: RID) -> RID:
	if r.is_valid(): resources.append(r)
	return r
func finish(code: int, reason: String) -> void:
	print("WEAVE_FIXTURE_RESULT code=",code," reason=",reason)
	if rd != null:
		for i in range(resources.size()-1,-1,-1): rd.free_rid(resources[i])
		rd.free()
	quit(code)
func storage(binding: int,r: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding=binding
	u.add_id(r)
	return u
func tex_uniform(binding: int,s: RID,t: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	u.binding=binding
	u.add_id(s)
	u.add_id(t)
	return u
func texture_array(format: RenderingDevice.DataFormat,width: int,height: int,layers: int,bytes_per_pixel: int,data: PackedByteArray) -> RID:
	var fmt:=RDTextureFormat.new()
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY
	fmt.format=format
	fmt.width=width
	fmt.height=height
	fmt.depth=1
	fmt.array_layers=layers
	fmt.mipmaps=1
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	if not rd.texture_is_format_supported_for_usage(format,fmt.usage_bits): return RID()
	var chunks: Array[PackedByteArray]=[]
	var size:=width*height*bytes_per_pixel
	for i in range(layers): chunks.append(data.slice(i*size,(i+1)*size))
	return track(rd.texture_create(fmt,RDTextureView.new(),chunks))
func run() -> void:
	var header: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture_header.json"))
	if not header is Dictionary:
		finish(2,"bad fixture header")
		return
	var count:=int(header["query_count"])
	var direct:=read_blob("direct_rgba16f.b64")
	var mass:=read_blob("mass_r16f.b64")
	var queries:=read_blob("queries_f32.b64")
	var eb:=read_blob("expected_f32.b64")
	if direct.size()!=72*7*12*8 or mass.size()!=3*46*90*2 or queries.size()!=count*48 or eb.size()!=count*92:
		finish(2,"fixture byte size mismatch")
		return
	var expected:=eb.to_float32_array()
	var q:=queries.to_float32_array()
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		finish(2,"RenderingDevice unavailable")
		return
	var gpu:=rd.get_device_name()
	print("WEAVE_DEVICE ",gpu," vendor=",rd.get_device_vendor_name()," type=",rd.get_device_type()," api=",rd.get_device_api_version())
	var low:=gpu.to_lower()
	if low.contains("llvmpipe") or low.contains("lavapipe") or low.contains("swiftshader") or low.contains("software") or low.contains("basic render"):
		finish(2,"software graphics renderer refused for hardware acceptance")
		return
	var ta:=texture_array(RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,12,7,72,8,direct)
	var tm:=texture_array(RenderingDevice.DATA_FORMAT_R16_SFLOAT,90,46,3,2,mass)
	var state:=RDSamplerState.new()
	state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var sampler:=track(rd.sampler_create(state))
	var ib:=track(rd.storage_buffer_create(queries.size(),queries))
	var ob:=track(rd.storage_buffer_create(count*48))
	if not ta.is_valid() or not tm.is_valid() or not sampler.is_valid() or not ib.is_valid() or not ob.is_valid():
		finish(2,"array format/sampler/buffer unavailable")
		return
	var shfile:=load("res://weave.glsl") as RDShaderFile
	if shfile==null:
		finish(2,"shader not imported")
		return
	var spirv:=shfile.get_spirv()
	var compile_error:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not compile_error.is_empty():
		finish(2,"shader compile: "+compile_error)
		return
	var shader:=track(rd.shader_create_from_spirv(spirv))
	if not shader.is_valid():
		finish(2,"shader creation failed")
		return
	var uniforms: Array[RDUniform]=[tex_uniform(0,sampler,ta),tex_uniform(1,sampler,tm),storage(2,ib),storage(3,ob)]
	var uset:=track(rd.uniform_set_create(uniforms,shader,0))
	var pipe:=track(rd.compute_pipeline_create(shader))
	if not uset.is_valid() or not pipe.is_valid():
		finish(2,"pipeline/uniform failure")
		return
	var cl:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipe)
	rd.compute_list_bind_uniform_set(cl,uset,0)
	rd.compute_list_dispatch(cl,ceili(float(count)/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var raw:=rd.buffer_get_data(ob)
	if raw.size()!=count*48:
		finish(2,"bad readback size")
		return
	var result:=raw.to_float32_array()
	var failures:=0
	var admitted:=0
	var refused:=0
	var worst:=0.0
	var den:=PackedFloat64Array([0.0,0.0,0.0])
	var err:=PackedFloat64Array([0.0,0.0,0.0])
	for i in range(count):
		var e:=i*23
		var a:=i*12
		var finite:=true
		for k in range(12):
			if not is_finite(result[a+k]): finite=false
		if not finite:
			failures+=1
			print("NONFINITE ",i)
			continue
		if expected[e+3]==0.0:
			refused+=1
			if result[a+3]!=0.0: failures+=1
			for k in range(12):
				if k!=3 and result[a+k]!=-1.0: failures+=1
			continue
		admitted+=1
		if result[a+3]!=1.0:
			failures+=1
			continue
		# Bound the actual half sampler path and isolate mismatch against CPU ideal packed interpolation.
		for k in [0,1,2,4,5,6,7,8]:
			var allowance_index: int=15+k if k<3 else (18 if k==4 else 19+(k-5))
			var tol:=maxf(2e-5,absf(expected[e+k])*3e-4)+expected[e+allowance_index]
			var ratio:=absf(result[a+k]-expected[e+k])/tol
			worst=maxf(worst,ratio)
			if ratio>1.0:
				failures+=1
				if failures<20: print("SAMPLER/ARITH mismatch ",i,"/",k," got ",result[a+k]," expected ",expected[e+k]," tolerance ",tol)
		var id:=int(q[a+3])
		for k in range(3):
			var ref:=expected[e+12+k]
			var d:=result[a+k]-ref
			den[id]+=ref*ref
			err[id]+=d*d
	for p in range(3):
		var rel:=sqrt(err[p]/maxf(den[p],1e-30))
		var cpu:=float(header["quality"][p][0])
		print("WEAVE_PROFILE ",p," GPU L2 ",rel," CPU ideal ",cpu)
		if rel>cpu+0.01: failures+=1
	var dump:=FileAccess.open("user://weave_fixture_readback.bin",FileAccess.WRITE)
	if dump: dump.store_buffer(raw)
	else: failures+=1
	var counters:={"query_count":count,"admitted":admitted,"refused":refused,"failures":failures,"worst_allowance_ratio":worst,
		"gpu":gpu,"vendor":rd.get_device_vendor_name(),"api":rd.get_device_api_version()}
	var summary:=FileAccess.open("user://weave_fixture_summary.json",FileAccess.WRITE)
	if summary: summary.store_string(JSON.stringify(counters))
	else: failures+=1
	print("WEAVE_COUNTERS ",JSON.stringify(counters))
	print("WEAVE_READBACK_PATH ",ProjectSettings.globalize_path("user://weave_fixture_readback.bin"))
	finish(0 if failures==0 else 1,"all checks" if failures==0 else "hardware mismatch")
