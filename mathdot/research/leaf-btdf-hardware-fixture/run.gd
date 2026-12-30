extends SceneTree
func uniform(kind: int, binding: int, ids: Array[RID]) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = kind
	u.binding = binding
	for id in ids:
		u.add_id(id)
	return u
func texture(rd: RenderingDevice, a: Array, n: int) -> RID:
	var raw := PackedByteArray()
	raw.resize(n*n*8)
	for i in range(n*n):
		for c in range(3):
			raw.encode_u16(i*8+c*2,int(a[c]["T"][i]))
		raw.encode_u16(i*8+6,15360)
	var fmt := RDTextureFormat.new()
	fmt.width=n
	fmt.height=n
	fmt.depth=1
	fmt.array_layers=1
	fmt.mipmaps=1
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	fmt.format=RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	return rd.texture_create(fmt,RDTextureView.new(),[raw])
func app4(a: PackedFloat32Array, vals: Array, factor: float=1.0) -> void:
	for v in vals:
		a.append(float(v)*factor)
	a.append(0.0)
func fail(msg: String) -> void:
	printerr(msg)
	quit(1)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	if not data is Dictionary or not data.has("cases"):
		fail("Invalid authored manifest")
		return
	var rd := RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("No local RenderingDevice; use real Vulkan/D3D12, not dummy.")
		return
	var t33 := texture(rd,data["tables33"],33)
	var t9 := texture(rd,data["tables9"],9)
	if not t33.is_valid() or not t9.is_valid():
		fail("RGBA16F texture unsupported")
		return
	var sa := RDSamplerState.new()
	sa.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	sa.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	sa.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	sa.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE
	var sampler := rd.sampler_create(sa)
	var src := RDShaderSource.new()
	src.source_compute=FileAccess.get_file_as_string("res://fixture.comp")
	var spirv := rd.shader_compile_spirv_from_source(src)
	var err := spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty():
		fail(err)
		return
	var shader := rd.shader_create_from_spirv(spirv)
	var pipeline := rd.compute_pipeline_create(shader)
	var cases: Array = data["cases"]
	var input_data := PackedFloat32Array()
	for row in cases:
		for key in ["n","l","v","T","fallback"]:
			app4(input_data,row[key])
	var params := PackedFloat32Array()
	for k in ["guard33","guard9"]:
		var values: Array = []
		for q in data[k]:
			values.append(q["gamma"])
		app4(params,values)
	app4(params,data["constant"],0.65)
	for i in range(64):
		app4(params,[data["cheb"][0][i],data["cheb"][1][i],data["cheb"][2][i]])
	if input_data.size()!=cases.size()*20 or params.size()!=67*4:
		fail("Buffer stride mismatch")
		return
	var raw:=input_data.to_byte_array()
	var par:=params.to_byte_array()
	var input:=rd.storage_buffer_create(raw.size(),raw)
	var pp:=rd.storage_buffer_create(par.size(),par)
	var output:=rd.storage_buffer_create(cases.size()*64)
	var uniforms: Array[RDUniform] = [
		uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[sampler,t33]),
		uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,1,[sampler,t9]),
		uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,2,[input]),
		uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,3,[output]),
		uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,4,[pp])]
	var us:=rd.uniform_set_create(uniforms,shader,0)
	var cmd:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cmd,pipeline)
	rd.compute_list_bind_uniform_set(cmd,us,0)
	rd.compute_list_dispatch(cmd,ceili(float(cases.size())/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var vals:=rd.buffer_get_data(output).to_float32_array()
	if vals.size()!=cases.size()*16:
		fail("Incorrect output length")
		return
	var keys:=["constant","small","cheb","actual"]
	var max_error: Array = [0.0,0.0,0.0,0.0]
	var sum_sq: Array = [0.0,0.0,0.0,0.0]
	var auth_sq: Array = [0.0,0.0,0.0,0.0]
	var accepted:=0
	var auth:=0
	var failures:=0
	var guard_fail:=0
	var rows: Array=[]
	for i in range(cases.size()):
		var row: Dictionary=cases[i]
		var expected_accept: bool=row["valid"]
		if expected_accept:
			accepted+=1
			if String(row["name"]).begins_with("authored"):
				auth+=1
		var rr: Array=[]
		for mode in range(4):
			var idx:=i*16+mode*4
			var actual:=Vector3(vals[idx],vals[idx+1],vals[idx+2])
			var good:=vals[idx+3]>0.5
			var e: Array=row[keys[mode] if expected_accept else "fallback"]
			var expected:=Vector3(e[0],e[1],e[2])
			var d: float=maxf(absf(actual.x-expected.x),maxf(absf(actual.y-expected.y),absf(actual.z-expected.z)))
			if good!=expected_accept:
				guard_fail+=1
			if not actual.is_finite() or d>0.0002+0.002*expected.length():
				failures+=1
			if actual.is_finite():
				max_error[mode]=maxf(max_error[mode],d)
				if expected_accept:
					var ref: Array=row["ref"]
					var target:=Vector3(ref[0],ref[1],ref[2])
					var sq: float=(actual-target).length_squared()/3.0
					sum_sq[mode]+=sq
					if String(row["name"]).begins_with("authored"):
						auth_sq[mode]+=sq
				rr.append([actual.x,actual.y,actual.z,good])
			else:
				rr.append(null)
		rows.append({"name":row["name"],"expected_accept":expected_accept,"modes":rr})
	for i in range(4):
		sum_sq[i]=sqrt(sum_sq[i]/maxi(1,accepted))
		auth_sq[i]=sqrt(auth_sq[i]/maxi(1,auth))
	var summary:={"cases":cases.size(),"accepted":accepted,"authored":auth,"mode_failures":failures,"guard_failures":guard_fail,"max_abs_gpu_cpu":max_error,"rms_reference":sum_sq,"rms_authored":auth_sq}
	print(JSON.stringify(summary))
	var file:=FileAccess.open("res://gpu-results.json",FileAccess.WRITE)
	if file!=null:
		file.store_string(JSON.stringify({"summary":summary,"rows":rows},"\t"))
	for id in [us,pipeline,shader,input,pp,output,t33,t9,sampler]:
		rd.free_rid(id)
	quit(0 if failures==0 and guard_fail==0 else 2)
