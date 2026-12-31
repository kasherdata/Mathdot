extends SceneTree
var rd: RenderingDevice
var rids: Array[RID]=[]
func _initialize()->void:
	call_deferred("run")
func track(r: RID)->RID:
	if r.is_valid(): rids.append(r)
	return r
func finish(code: int,reason: String)->void:
	print("EON_FIXTURE_RESULT code=",code," reason=",reason)
	if rd!=null:
		for i in range(rids.size()-1,-1,-1): rd.free_rid(rids[i])
		rd.free()
	quit(code)
func storage(binding: int,r: RID)->RDUniform:
	var u:=RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding=binding
	u.add_id(r)
	return u
func sampler_texture(binding: int,s: RID,t: RID)->RDUniform:
	var u:=RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	u.binding=binding
	u.add_id(s)
	u.add_id(t)
	return u
func texture(name: String,size: int,layers: int,levels: int)->RID:
	var fmt:=RDTextureFormat.new()
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY
	fmt.format=RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	fmt.width=size
	fmt.height=size
	fmt.depth=1
	fmt.array_layers=layers
	fmt.mipmaps=levels
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	if not rd.texture_is_format_supported_for_usage(fmt.format,fmt.usage_bits): return RID()
	var per_layer:=0
	for m in range(levels):
		var n:=maxi(1,size>>m)
		per_layer+=n*n*8
	var data:=FileAccess.get_file_as_bytes("res://"+name+".bin")
	if data.size()!=per_layer*layers:
		print("TEXTURE bytes mismatch: ",name," ",data.size()," expected ",per_layer*layers)
		return RID()
	var chunks: Array[PackedByteArray]=[]
	for i in range(layers):
		chunks.append(data.slice(i*per_layer,(i+1)*per_layer))
	return track(rd.texture_create(fmt,RDTextureView.new(),chunks))
func run()->void:
	var header: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://header.json"))
	if not header is Dictionary:
		finish(2,"run python generate.py --write first")
		return
	var n:=int(header["count"])
	var q:=FileAccess.get_file_as_bytes("res://queries.bin")
	var e:=FileAccess.get_file_as_bytes("res://expected.bin")
	var ref:=FileAccess.get_file_as_bytes("res://reference.bin")
	var tol:=FileAccess.get_file_as_bytes("res://tolerance.bin")
	if q.size()!=n*48 or e.size()!=n*64 or ref.size()!=n*64 or tol.size()!=n*64:
		finish(2,"query/reference data size mismatch")
		return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		finish(2,"RenderingDevice unavailable")
		return
	var gpu:=rd.get_device_name()
	print("EON_DEVICE ",gpu," vendor=",rd.get_device_vendor_name()," api=",rd.get_device_api_version())
	var low:=gpu.to_lower()
	if low.contains("llvmpipe") or low.contains("lavapipe") or low.contains("swiftshader") or low.contains("software") or low.contains("basic render"):
		finish(2,"software renderer refused")
		return
	var state:=RDSamplerState.new()
	state.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	state.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	state.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	state.min_lod=0.0
	state.max_lod=float(header["levels"])-1.0
	var sampler:=track(rd.sampler_create(state))
	if not sampler.is_valid():
		finish(2,"sampler unavailable")
		return
	var uniforms: Array[RDUniform]=[]
	var names:=["base","U","m","T","c"]
	for i in range(names.size()):
		var tex:=texture(names[i],int(header["size"]),int(header["layers"]),int(header["levels"]))
		if not tex.is_valid():
			finish(2,"texture allocation failed "+names[i])
			return
		uniforms.append(sampler_texture(i,sampler,tex))
	var ib:=track(rd.storage_buffer_create(q.size(),q))
	var ob:=track(rd.storage_buffer_create(e.size()))
	if not ib.is_valid() or not ob.is_valid():
		finish(2,"buffer failure")
		return
	uniforms.append(storage(5,ib))
	uniforms.append(storage(6,ob))
	var sf:=load("res://fixture.glsl") as RDShaderFile
	if sf==null:
		finish(2,"shader missing")
		return
	var sp:=sf.get_spirv()
	var error:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not error.is_empty():
		finish(2,error)
		return
	var shader:=track(rd.shader_create_from_spirv(sp))
	if not shader.is_valid():
		finish(2,"shader creation")
		return
	var us:=track(rd.uniform_set_create(uniforms,shader,0))
	var pipe:=track(rd.compute_pipeline_create(shader))
	if not us.is_valid() or not pipe.is_valid():
		finish(2,"uniform/pipeline failure")
		return
	var cl:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipe)
	rd.compute_list_bind_uniform_set(cl,us,0)
	rd.compute_list_dispatch(cl,ceili(float(n)/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var raw:=rd.buffer_get_data(ob)
	if raw.size()!=e.size():
		finish(2,"readback size")
		return
	var values:=raw.to_float32_array()
	var expected:=e.to_float32_array()
	var reference:=ref.to_float32_array()
	var tolerance:=tol.to_float32_array()
	var bad:=0
	var refused:=0
	var compact:=0
	var max_ratio:=0.0
	var white_max:=0.0
	var white_min:=1.0
	var metrics: Dictionary={}
	for j in range(n):
		var offset:=j*16
		var group: Array=header["groups"][j]
		var key:=str(group[0])+"_"+str(group[1])
		var furnace: bool=group[2]=="furnace"
		if not metrics.has(key):
			metrics[key]={"den":0.0,"err":[0.0,0.0,0.0,0.0],"n":0}
		if expected[offset+3]<0.0: refused+=1
		if expected[offset+7]>0.0: compact+=1
		for k in range(16):
			var v:=values[offset+k]
			var ex:=expected[offset+k]
			if not is_finite(v):
				bad+=1
				continue
			if k%4==3:
				if v!=ex: bad+=1
				continue
			var allow:=tolerance[offset+k]
			var ratio:=absf(v-ex)/maxf(allow,1e-20)
			max_ratio=maxf(max_ratio,ratio)
			if ratio>1.0:
				bad+=1
				if bad<20: print("ARITH/SAMPLER ",j," ",k," ",v," ",ex," allow ",allow)
			if furnace and k<3:
				white_max=maxf(white_max,v)
				white_min=minf(white_min,v)
				if v>1.001 or v<0.997: bad+=1
		if not furnace and expected[offset+3]>0:
			var st: Dictionary=metrics[key]
			st["n"]+=1
			for c in range(3):
				var rr:=reference[offset+c]
				st["den"]+=rr*rr
				for k in range(4):
					var err:=values[offset+k*4+c]-rr
					st["err"][k]+=err*err
	for key in metrics:
		var st: Dictionary=metrics[key]
		if st["n"]>0:
			var quality: Array[float]=[]
			for k in range(4):
				quality.append(sqrt(st["err"][k]/maxf(st["den"],1e-30)))
			print("EON_PROFILE ",key," relative_rms=",quality," count=",st["n"])
	var dump:=FileAccess.open("user://eon_coefficient_readback.bin",FileAccess.WRITE)
	if dump: dump.store_buffer(raw)
	else: bad+=1
	var result: Dictionary={"queries":n,"refused":refused,"compact":compact,"bad":bad,"max_ratio":max_ratio,"white_max":white_max,"white_min":white_min,"gpu":gpu}
	var report:=FileAccess.open("user://eon_coefficient_summary.json",FileAccess.WRITE)
	if report: report.store_string(JSON.stringify(result))
	else: bad+=1
	print("EON_COUNTERS ",JSON.stringify(result))
	print("EON_READBACK ",ProjectSettings.globalize_path("user://eon_coefficient_readback.bin"))
	finish(0 if bad==0 else 1,"readback")
