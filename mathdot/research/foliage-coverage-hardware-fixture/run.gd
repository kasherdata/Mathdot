extends SceneTree
func uniform(kind: int, binding: int, ids: Array[RID]) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type=kind
	u.binding=binding
	for id in ids:
		u.add_id(id)
	return u
func tex(rd:RenderingDevice,data:Dictionary,start:int)->RID:
	var n:int=data["expected"].size()
	var raw:=PackedByteArray()
	raw.resize(n*8)
	for i in range(n):
		var q:Array=data["expected"][i]["atlas"]
		for j in range(4):
			raw.encode_half(i*8+j*2,float(q[start+j]))
	var fmt:=RDTextureFormat.new()
	fmt.width=20
	fmt.height=n/20
	fmt.depth=1
	fmt.array_layers=1
	fmt.mipmaps=1
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D
	fmt.format=RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	return rd.texture_create(fmt,RDTextureView.new(),[raw])
func fail(s:String)->void:
	printerr(s)
	quit(1)
func _initialize()->void:
	call_deferred("run")
func run()->void:
	var d:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://data.json"))
	if not d is Dictionary:
		fail("Run node generate.mjs > data.json first")
		return
	var rd:=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("Real local RenderingDevice required; not dummy")
		return
	var l:=PackedFloat32Array()
	for q in d["leaves"]:
		if q["P"].size()!=8:
			fail("Expected eight vertex input")
			return
		for p in q["P"]:
			l.append(float(p[0]))
			l.append(float(p[1]))
		for k in ["z","c","n"]:
			for x in q[k]:
				l.append(float(x))
			l.append(0.0)
	var rows:=PackedInt32Array()
	for q in d["pixels"]:
		for x in q:
			rows.append(int(x))
	var ids:=PackedInt32Array(d["ids"])
	var n:int=d["pixels"].size()
	if l.size()!=d["leaves"].size()*28 or rows.size()!=n*4:
		fail("Stride mismatch")
		return
	var a:=rd.storage_buffer_create(l.to_byte_array().size(),l.to_byte_array())
	var b:=rd.storage_buffer_create(ids.to_byte_array().size(),ids.to_byte_array())
	var c:=rd.storage_buffer_create(rows.to_byte_array().size(),rows.to_byte_array())
	var o:=rd.storage_buffer_create(n*48)
	var t0:=tex(rd,d,0)
	var t1:=tex(rd,d,4)
	var sampler_state:=RDSamplerState.new()
	sampler_state.mag_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	sampler_state.min_filter=RenderingDevice.SAMPLER_FILTER_NEAREST
	var smp:=rd.sampler_create(sampler_state)
	var modes:Array=[]
	var errors:=0
	for mode in range(3):
		var src:=RDShaderSource.new()
		src.source_compute=FileAccess.get_file_as_string("res://fixture.comp").replace("#define MODE 2","#define MODE "+str(mode))
		var spirv:=rd.shader_compile_spirv_from_source(src)
		var err:=spirv.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
		if not err.is_empty():
			fail(err)
			return
		var shader:=rd.shader_create_from_spirv(spirv)
		var pipeline:=rd.compute_pipeline_create(shader)
		var us: Array[RDUniform]=[]
		# Optimized compilers may strip unused bindings; use only active bindings per mode.
		us.append(uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,4,[c]))
		us.append(uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,5,[o]))
		if mode==0:
			us.append(uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,0,[smp,t0]))
			us.append(uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE,1,[smp,t1]))
		else:
			us.append(uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,2,[a]))
			us.append(uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER,3,[b]))
		var set:=rd.uniform_set_create(us,shader,0)
		if not set.is_valid():
			fail("Invalid uniform set for mode "+str(mode))
			return
		var cmd:=rd.compute_list_begin()
		rd.compute_list_bind_compute_pipeline(cmd,pipeline)
		rd.compute_list_bind_uniform_set(cmd,set,0)
		rd.compute_list_dispatch(cmd,ceili(float(n)/64.0),1,1)
		rd.compute_list_end()
		rd.submit()
		rd.sync()
		var vals:=rd.buffer_get_data(o).to_float32_array()
		var max_delta:=0.0
		var max_rgb:=0.0
		var rgb_sq:=0.0
		var disagreements:=0
		var rejects:=0
		var bad:=0
		var samples:Array=[]
		for i in range(n):
			var row:Dictionary=d["expected"][i]
			var expected:Array=row[["atlas","base","hy"][mode]]
			var valid:bool=vals[i*12+8]>0.5
			if mode==2 and valid!=bool(row["valid"]):
				disagreements+=1
			if not valid:
				rejects+=1
				if mode==2:
					expected=row["base"]
			var v:Array=[]
			var errrow:=0.0
			for j in range(8):
				var z:float=vals[i*12+j]
				v.append(z if is_finite(z) else null)
				var delta:=absf(z-float(expected[j]))
				errrow=maxf(errrow,delta)
				if j>=2 and j<5:
					var e:=z-float(row["ref"][j])
					rgb_sq+=e*e/3.0
					max_rgb=maxf(max_rgb,absf(e))
				if not is_finite(z):
					errrow=INF
			max_delta=maxf(max_delta,errrow)
			if errrow>0.005:
				bad+=1
			samples.append({"idx":i,"value":v,"guard":valid})
		errors+=bad
		modes.append({"mode":mode,"failures":bad,"guard_disagreements":disagreements,"rejects":rejects,"max_cpu_delta":max_delta,"rms_rgb":sqrt(rgb_sq/n),"max_rgb":max_rgb,"rows":samples})
		for id in [set,pipeline,shader]:
			rd.free_rid(id)
	var report:={"modes":modes,"bytes":{"leaf":l.size()*4,"ids":ids.size()*4,"rows":rows.size()*4,"atlas":n*16}}
	var f:=FileAccess.open("res://gpu-results.json",FileAccess.WRITE)
	if f!=null:
		f.store_string(JSON.stringify(report))
	for m in modes:
		print(JSON.stringify({"mode":m["mode"],"failures":m["failures"],"guard_disagreements":m["guard_disagreements"],"rms_rgb":m["rms_rgb"],"max_cpu_delta":m["max_cpu_delta"]}))
	for id in [a,b,c,o,t0,t1,smp]:
		rd.free_rid(id)
	quit(0 if errors==0 else 2)
