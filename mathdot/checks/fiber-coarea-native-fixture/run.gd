extends SceneTree
# Isolated RenderingDevice math/texture acceptance fixture, no game or renderer integration.
var rd: RenderingDevice
var rids: Array[RID]=[]
func _initialize()->void:
	call_deferred("run")
func read_blob(name: String, header: Dictionary)->PackedByteArray:
	var b64 := ""
	for i in range(int(header["chunks"][name])):
		b64 += FileAccess.get_file_as_string("res://"+name+"."+str(i)+".b64").strip_edges()
	return Marshalls.base64_to_raw(b64)
func track(r: RID)->RID:
	if r.is_valid(): rids.append(r)
	return r
func finish(code: int,reason: String)->void:
	print("FIBER_FIXTURE_RESULT code=",code," reason=",reason)
	if rd!=null:
		for i in range(rids.size()-1,-1,-1): rd.free_rid(rids[i])
		rd.free()
	quit(code)
func tex_uniform(binding: int,s: RID,t: RID)->RDUniform:
	var u:=RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	u.binding=binding
	u.add_id(s)
	u.add_id(t)
	return u
func storage(binding: int,r: RID)->RDUniform:
	var u:=RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding=binding
	u.add_id(r)
	return u
func texture(fmt_id: RenderingDevice.DataFormat, width: int, height: int, layers: int,bpp: int,data: PackedByteArray)->RID:
	var fmt:=RDTextureFormat.new()
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY if layers>1 else RenderingDevice.TEXTURE_TYPE_2D
	fmt.format=fmt_id
	fmt.width=width
	fmt.height=height
	fmt.depth=1
	fmt.array_layers=layers
	fmt.mipmaps=1
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	if not rd.texture_is_format_supported_for_usage(fmt.format,fmt.usage_bits): return RID()
	var chunks: Array[PackedByteArray]=[]
	var n:=width*height*bpp
	for i in range(layers): chunks.append(data.slice(i*n,(i+1)*n))
	return track(rd.texture_create(fmt,RDTextureView.new(),chunks))
func run()->void:
	var hdr: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fixture_header.json"))
	if not hdr is Dictionary:
		finish(2,"header invalid")
		return
	var count:=int(hdr["query_count"])
	var atlas:=read_blob("atlas_rgba16f",hdr)
	var norm:=read_blob("normalizer_r16f",hdr)
	var params:=read_blob("params_f32",hdr)
	var queries:=read_blob("queries_f32",hdr)
	var expected_bytes:=read_blob("expected_f32",hdr)
	if atlas.size()!=5*17*65*8 or norm.size()!=129*2 or params.size()!=5*16 or queries.size()!=count*64 or expected_bytes.size()!=count*88:
		finish(2,"fixture size mismatch")
		return
	var expected:=expected_bytes.to_float32_array()
	var q:=queries.to_float32_array()
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		finish(2,"RenderingDevice unavailable")
		return
	var gpu:=rd.get_device_name()
	print("FIBER_DEVICE ",gpu," vendor=",rd.get_device_vendor_name()," type=",rd.get_device_type()," api=",rd.get_device_api_version())
	var low:=gpu.to_lower()
	if low.contains("llvmpipe") or low.contains("lavapipe") or low.contains("swiftshader") or low.contains("software") or low.contains("basic render"):
		finish(2,"software renderer refused for hardware acceptance")
		return
	var tex:=texture(RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,65,17,5,8,atlas)
	var nit:=texture(RenderingDevice.DATA_FORMAT_R16_SFLOAT,129,1,1,2,norm)
	var state:=RDSamplerState.new()
	state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mip_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var sampler:=track(rd.sampler_create(state))
	var par:=track(rd.storage_buffer_create(params.size(),params))
	var ib:=track(rd.storage_buffer_create(queries.size(),queries))
	var ob:=track(rd.storage_buffer_create(count*48))
	if not tex.is_valid() or not nit.is_valid() or not sampler.is_valid() or not par.is_valid() or not ib.is_valid() or not ob.is_valid():
		finish(2,"texture/sampler/buffer format refused")
		return
	var shfile:=load("res://fiber.glsl") as RDShaderFile
	if shfile==null:
		finish(2,"shader import missing")
		return
	var spirv:=shfile.get_spirv()
	var error:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not error.is_empty():
		finish(2,"shader compilation: "+error)
		return
	var shader:=track(rd.shader_create_from_spirv(spirv))
	if not shader.is_valid():
		finish(2,"shader creation failed")
		return
	var un: Array[RDUniform]=[tex_uniform(0,sampler,tex),tex_uniform(1,sampler,nit),storage(2,par),storage(3,ib),storage(4,ob)]
	var uset:=track(rd.uniform_set_create(un,shader,0))
	var pipe:=track(rd.compute_pipeline_create(shader))
	if not uset.is_valid() or not pipe.is_valid():
		finish(2,"pipeline/uniform failure")
		return
	var cl:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipe)
	rd.compute_list_bind_uniform_set(cl,uset,0)
	rd.compute_list_dispatch(cl,ceili(float(count)/32.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var raw:=rd.buffer_get_data(ob)
	if raw.size()!=count*48:
		finish(2,"readback wrong byte length")
		return
	var values:=raw.to_float32_array()
	var failures:=0
	var worst:=0.0
	var admitted:=PackedInt32Array([0,0])
	var refused:=PackedInt32Array([0,0])
	var groups: Dictionary={}
	for i in range(count):
		var a:=i*12
		var e:=i*22
		var mode:=int(q[i*16+8])
		var key:=str(int(q[i*16+3]))+("-point" if mode==0 else "-sector") if is_finite(q[i*16+3]) else "invalid"
		var finite:=true
		for t in range(12):
			if not is_finite(values[a+t]): finite=false
		if not finite:
			failures+=1
			print("NONFINITE ",i)
			continue
		for j in range(2):
			var offset:=j*4
			var status:=values[a+offset+3]
			if status!=expected[e+offset+3]:
				failures+=1
				if failures<20: print("STATUS ",i,"/",j," ",status," expected ",expected[e+offset+3])
			if values[a+8+j]!=expected[e+8+j] or values[a+10+j]!=expected[e+10+j]:
				failures+=1
				if failures<20: print("DIAGNOSTIC ",i,"/",j)
			if status==0.0:
				refused[j]+=1
				for c in range(3):
					if values[a+offset+c]!=-1.0: failures+=1
				continue
			if status!=1.0:
				failures+=1
				continue
			admitted[j]+=1
			if not groups.has(key): groups[key]={"den":[0.0,0.0],"err":[0.0,0.0],"reads":[0.0,0.0],"n":[0,0]}
			var st: Dictionary=groups[key]
			st["reads"][j]+=values[a+8+j]
			st["n"][j]+=1
			for c in range(3):
				var v:=values[a+offset+c]
				var ex:=expected[e+offset+c]
				var tol:=expected[e+16+j*3+c]+maxf(2e-6 if mode==0 else 2e-8,absf(ex)*0.002)
				var ratio:=absf(v-ex)/tol
				worst=maxf(worst,ratio)
				if ratio>1.0:
					failures+=1
					if failures<20: print("SAMPLER/ARITH ",i,"/",j,"/",c," ",v," expected ",ex," tolerance ",tol)
				var ref:=expected[e+12+c]
				st["den"][j]+=ref*ref
				st["err"][j]+=(v-ref)*(v-ref)
			groups[key]=st
	var metrics: Dictionary={}
	for key in groups:
		var st: Dictionary=groups[key]
		var quality: Array[float]=[]
		var reads: Array[float]=[]
		for j in range(2):
			quality.append(sqrt(st["err"][j]/maxf(st["den"][j],1e-30)))
			reads.append(st["reads"][j]/maxf(st["n"][j],1.0))
			if not hdr["profiles"].has(key) or quality[j]>float(hdr["profiles"][key]["quality"][j])+0.002:
				failures+=1
		metrics[key]={"quality":quality,"avgreads":reads,"accepted":st["n"]}
		print("FIBER_PROFILE ",key," ",metrics[key])
	if admitted[0]!=2630 or admitted[1]!=2630 or refused[0]!=144 or refused[1]!=144: failures+=1
	var dump:=FileAccess.open("user://fiber_coarea_readback.bin",FileAccess.WRITE)
	if dump: dump.store_buffer(raw)
	else: failures+=1
	var counters={"query_count":count,"accepted":Array(admitted),"refused":Array(refused),"failures":failures,
		"worst_allowance":worst,"gpu":gpu,"vendor":rd.get_device_vendor_name(),"api":rd.get_device_api_version(),"metrics":metrics}
	var summary:=FileAccess.open("user://fiber_coarea_summary.json",FileAccess.WRITE)
	if summary: summary.store_string(JSON.stringify(counters))
	else: failures+=1
	print("FIBER_COUNTERS ",JSON.stringify(counters))
	print("FIBER_READBACK_PATH ",ProjectSettings.globalize_path("user://fiber_coarea_readback.bin"))
	finish(0 if failures==0 else 1,"all checks" if failures==0 else "hardware mismatch")
