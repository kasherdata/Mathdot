extends SceneTree
var rd: RenderingDevice
var rids: Array[RID]=[]
func _initialize()->void:
	call_deferred("run")
func track(r: RID)->RID:
	if r.is_valid(): rids.append(r)
	return r
func finish(code: int, reason: String)->void:
	print("BMAP_RESULT code=",code," reason=",reason)
	if rd!=null:
		for i in range(rids.size()-1,-1,-1): rd.free_rid(rids[i])
		rd.free()
	quit(code)
func texture(name: String,header: Dictionary)->RID:
	var size:=int(header["size"])
	var levels:=int(header["levels"])
	var layers:=header["names"].size() as int
	var path:="res://"+name+".bc7"
	var raw:=FileAccess.get_file_as_bytes(path)
	if FileAccess.get_sha256(path)!=str(header["hashes"][name]):
		print("PAYLOAD HASH MISMATCH ",name)
		return RID()
	var per_layer:=0
	for m in range(levels):
		var n:=maxi(1,size>>m)
		var b:=ceili(float(n)/4.0)
		per_layer+=b*b*16
	if raw.size()!=layers*per_layer:
		print("PAYLOAD SIZE MISMATCH ",name)
		return RID()
	var fmt:=RDTextureFormat.new()
	fmt.texture_type=RenderingDevice.TEXTURE_TYPE_2D_ARRAY
	fmt.format=RenderingDevice.DATA_FORMAT_BC7_UNORM_BLOCK
	fmt.width=size
	fmt.height=size
	fmt.depth=1
	fmt.array_layers=layers
	fmt.mipmaps=levels
	fmt.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
	if not rd.texture_is_format_supported_for_usage(fmt.format,fmt.usage_bits):
		return RID()
	var chunks: Array[PackedByteArray]=[]
	for j in range(layers):
		chunks.append(raw.slice(j*per_layer,(j+1)*per_layer))
	return track(rd.texture_create(fmt,RDTextureView.new(),chunks))
func sampler_tex(binding: int,s: RID,t: RID)->RDUniform:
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
func run()->void:
	var header: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://header.json"))
	if not header is Dictionary:
		finish(2,"generate archived payload and query files first")
		return
	var count:=int(header["count"])
	var queries:=FileAccess.get_file_as_bytes("res://queries.bin")
	var expected_raw:=FileAccess.get_file_as_bytes("res://expected.bin")
	var tol_raw:=FileAccess.get_file_as_bytes("res://tolerance.bin")
	var ref_raw:=FileAccess.get_file_as_bytes("res://reference.bin")
	if queries.size()!=count*64 or expected_raw.size()!=count*48 or tol_raw.size()!=count*48 or ref_raw.size()!=count*12:
		finish(2,"binary data size")
		return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		finish(2,"no RenderingDevice")
		return
	var gpu:=rd.get_device_name()
	print("BMAP_DEVICE ",gpu," vendor=",rd.get_device_vendor_name()," api=",rd.get_device_api_version())
	var low:=gpu.to_lower()
	if low.contains("llvmpipe") or low.contains("lavapipe") or low.contains("swiftshader") or low.contains("software") or low.contains("basic render"):
		finish(2,"software renderer refused")
		return
	var r:=texture("r",header)
	var b:=texture("B",header)
	if not r.is_valid() or not b.is_valid():
		finish(2,"BC7 array unsupported or payload mismatch")
		return
	var st:=RDSamplerState.new()
	st.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	st.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	st.mip_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	st.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	st.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	st.min_lod=0.0
	st.max_lod=float(header["levels"])-1.0
	var sampler:=track(rd.sampler_create(st))
	var ib:=track(rd.storage_buffer_create(queries.size(),queries))
	var ob:=track(rd.storage_buffer_create(expected_raw.size()))
	if not sampler.is_valid() or not ib.is_valid() or not ob.is_valid():
		finish(2,"sampling/buffer failure")
		return
	var sf:=load("res://fixture.glsl") as RDShaderFile
	if sf==null:
		finish(2,"shader import missing")
		return
	var sp:=sf.get_spirv()
	var error:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not error.is_empty():
		finish(2,error)
		return
	var shader:=track(rd.shader_create_from_spirv(sp))
	if not shader.is_valid():
		finish(2,"shader creation failed")
		return
	var un: Array[RDUniform]=[sampler_tex(0,sampler,r),sampler_tex(1,sampler,b),storage(2,ib),storage(3,ob)]
	var us:=track(rd.uniform_set_create(un,shader,0))
	var pipe:=track(rd.compute_pipeline_create(shader))
	if not us.is_valid() or not pipe.is_valid():
		finish(2,"pipeline/uniform creation")
		return
	var cl:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipe)
	rd.compute_list_bind_uniform_set(cl,us,0)
	rd.compute_list_dispatch(cl,ceili(float(count)/64.0),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	var bytes:=rd.buffer_get_data(ob)
	if bytes.size()!=expected_raw.size():
		finish(2,"readback size")
		return
	var a:=bytes.to_float32_array()
	var e:=expected_raw.to_float32_array()
	var t:=tol_raw.to_float32_array()
	var ref:=ref_raw.to_float32_array()
	var bad:=0
	var accepted:=0
	var worst:=0.0
	var white_min:=1.0
	var white_max:=0.0
	var metrics: Dictionary={}
	for i in range(count):
		var j:=i*12
		var group: Array=header["groups"][i]
		var furnace: bool=group[3]=="furnace"
		if a[j+7]>0.5: accepted+=1
		for k in range(12):
			if not is_finite(a[j+k]):
				bad+=1
				continue
			if k%4==3:
				if a[j+k]!=e[j+k]: bad+=1
				continue
			var ratio:=absf(a[j+k]-e[j+k])/maxf(t[j+k],1e-20)
			worst=maxf(worst,ratio)
			if ratio>1.0:
				bad+=1
				if bad<20: print("SAMPLER/ARITH ",i," ",k," ",a[j+k]," vs ",e[j+k]," allow ",t[j+k])
			if furnace and k<11:
				white_min=minf(white_min,a[j+k])
				white_max=maxf(white_max,a[j+k])
				if a[j+k]<0.998 or a[j+k]>1.002: bad+=1
		if not furnace and a[j+7]>0.5:
			var key:=str(header["names"][int(group[0])])+"_"+str(group[1])+"_"+str(group[2])
			if not metrics.has(key): metrics[key]={"den":0.0,"err":[0.0,0.0],"n":0}
			var z: Dictionary=metrics[key]
			z["n"]+=1
			for c in range(3):
				var rr:=ref[i*3+c]
				z["den"]+=rr*rr
				for k in range(2):
					var diff:=a[j+k*4+c]-rr
					z["err"][k]+=diff*diff
	if accepted!=int(header["accepted"]): bad+=1
	for key in metrics:
		var z: Dictionary=metrics[key]
		print("BMAP_PROFILE ",key," raw/B ",sqrt(z["err"][0]/maxf(z["den"],1e-30))," ",sqrt(z["err"][1]/maxf(z["den"],1e-30))," n ",z["n"])
	var out:=FileAccess.open("user://bmap_native_readback.bin",FileAccess.WRITE)
	if out: out.store_buffer(bytes)
	else: bad+=1
	var result: Dictionary={"count":count,"accepted":accepted,"bad":bad,"worst_ratio":worst,"white_min":white_min,"white_max":white_max,"gpu":gpu}
	var summary:=FileAccess.open("user://bmap_native_summary.json",FileAccess.WRITE)
	if summary: summary.store_string(JSON.stringify(result))
	else: bad+=1
	print("BMAP_COUNTERS ",JSON.stringify(result))
	print("BMAP_READBACK ",ProjectSettings.globalize_path("user://bmap_native_readback.bin"))
	finish(0 if bad==0 else 1,"readback")
