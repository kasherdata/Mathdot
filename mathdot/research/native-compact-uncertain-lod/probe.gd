extends SceneTree
var rd: RenderingDevice
var owned: Array[RID] = []
var shader: RID
var pipeline: RID
var sampler: RID
var nearest_sampler: RID

func _initialize():
	call_deferred("run")

func cleanup():
	if rd != null:
		for i in range(owned.size()-1,-1,-1):
			rd.free_rid(owned[i])
		rd.free()
		rd=null
	owned.clear()

func fail(message: String):
	cleanup()
	printerr("UNCERTAIN_LOD_FAILED: ",message)
	quit(1)

func keep(r: RID) -> RID:
	if r.is_valid():
		owned.append(r)
	return r

func storage_uniform(binding: int,r: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding=binding
	u.add_id(r)
	return u

func texture_uniform(binding: int,s: RID,t: RID) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type=RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	u.binding=binding
	u.add_id(s)
	u.add_id(t)
	return u

func make_sampler(mip_filter: int) -> RID:
	var s := RDSamplerState.new()
	s.mag_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	s.min_filter=RenderingDevice.SAMPLER_FILTER_LINEAR
	s.mip_filter=mip_filter
	s.repeat_u=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	s.repeat_v=RenderingDevice.SAMPLER_REPEAT_MODE_REPEAT
	s.lod_bias=0.0
	s.use_anisotropy=false
	s.min_lod=0.0
	s.max_lod=5.0
	return keep(rd.sampler_create(s))

func dispatch(set: RID,count: int) -> float:
	var bytes := PackedByteArray()
	bytes.resize(16)
	bytes.encode_u32(0,count)
	var t:=Time.get_ticks_usec()
	var cl:=rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl,pipeline)
	rd.compute_list_bind_uniform_set(cl,set,0)
	rd.compute_list_set_push_constant(cl,bytes,16)
	rd.compute_list_dispatch(cl,int(ceil(float(count)/64.0)),1,1)
	rd.compute_list_end()
	rd.submit()
	rd.sync()
	return (Time.get_ticks_usec()-t)/1000.0

func run():
	if not OS.get_cmdline_user_args().is_empty():
		fail("Fixed isolated validation project; unexpected arguments.")
		return
	if DisplayServer.get_name().to_lower()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("Physical Vulkan Forward+ window is required.")
		return
	var manifest = JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	if not manifest is Dictionary or manifest.get("width",0)!=32 or manifest.get("height",0)!=32 or manifest.get("mips",0)!=6 or not manifest.get("textures",[]) is Array or manifest["textures"].size()!=7:
		fail("Run the fixed preparation first.")
		return
	rd=RenderingServer.create_local_rendering_device()
	if rd==null:
		fail("No local rendering device.")
		return
	var device:=rd.get_device_name()
	var lower:=device.to_lower()
	if device.is_empty() or "llvmpipe" in lower or "lavapipe" in lower or "software" in lower:
		fail("Software device rejected.")
		return
	var source := RDShaderSource.new()
	source.source_compute=FileAccess.get_file_as_string("res://probe.comp")
	var sp:=rd.shader_compile_spirv_from_source(source,false)
	if sp==null:
		fail("SPIR-V compile returned null.")
		return
	var err:=sp.get_stage_compile_error(RenderingDevice.SHADER_STAGE_COMPUTE)
	if not err.is_empty() or sp.get_stage_bytecode(RenderingDevice.SHADER_STAGE_COMPUTE).is_empty():
		fail("Compute compile: "+err)
		return
	shader=keep(rd.shader_create_from_spirv(sp))
	pipeline=keep(rd.compute_pipeline_create(shader))
	sampler=make_sampler(RenderingDevice.SAMPLER_FILTER_LINEAR)
	nearest_sampler=make_sampler(RenderingDevice.SAMPLER_FILTER_NEAREST)
	if not shader.is_valid() or not pipeline.is_valid() or not sampler.is_valid() or not nearest_sampler.is_valid():
		fail("Shader/pipeline/sampler invalid.")
		return
	var seen: Array[String]=[]
	var records: Array=[]
	for item in manifest["textures"]:
		var kind: String = item.get("kind","")
		if kind not in ["checker","stripes","edge","speckle","wave","noise","sampler-control"] or kind in seen:
			fail("Unexpected texture key.")
			return
		seen.append(kind)
		var data:=FileAccess.get_file_as_bytes("res://tex-"+kind+".bin")
		var queries:=FileAccess.get_file_as_bytes("res://query-"+kind+".bin")
		if data.size()!=21840 or queries.size()!=16384 or item.get("count",0)!=1024 or item.get("meta",[]).size()!=5:
			fail("Fixed resource shape mismatch: "+kind)
			return
		var format:=RDTextureFormat.new()
		format.width=32
		format.height=32
		format.mipmaps=6
		format.texture_type=RenderingDevice.TEXTURE_TYPE_2D
		format.format=RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT
		format.usage_bits=RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT
		var layers: Array[PackedByteArray]=[data]
		var texture:=keep(rd.texture_create(format,RDTextureView.new(),layers))
		var input:=keep(rd.storage_buffer_create(queries.size(),queries))
		var output:=keep(rd.storage_buffer_create(1024*64))
		var m:=PackedFloat32Array()
		for z in item["meta"]:
			m.append(float(z))
		var mb:=m.to_byte_array()
		var meta:=keep(rd.storage_buffer_create(mb.size(),mb))
		if not texture.is_valid() or not rd.texture_is_valid(texture) or not input.is_valid() or not output.is_valid() or not meta.is_valid():
			fail("Texture or buffer invalid: "+kind)
			return
		var uniforms: Array[RDUniform]=[storage_uniform(0,input),storage_uniform(1,output),texture_uniform(2,sampler,texture),texture_uniform(3,nearest_sampler,texture),storage_uniform(4,meta)]
		var set:=keep(rd.uniform_set_create(uniforms,shader,0))
		if not set.is_valid():
			fail("Uniform set invalid: "+kind)
			return
		var t1:=dispatch(set,1024)
		var first:=rd.buffer_get_data(output)
		var t2:=dispatch(set,1024)
		var second:=rd.buffer_get_data(output)
		if first.size()!=1024*64 or first!=second:
			fail("Native readback length or repeat mismatch: "+kind)
			return
		for z in first.to_float32_array():
			if not is_finite(z):
				fail("Nonfinite output: "+kind)
				return
		var f:=FileAccess.open("res://native-"+kind+".bin",FileAccess.WRITE)
		if f==null:
			fail("Readback file open failed.")
			return
		f.store_buffer(first)
		f.close()
		records.append({"kind":kind,"first_ms":t1,"second_ms":t2,"bytes":first.size(),"repeat_exact":true})
	var f:=FileAccess.open("res://native-meta.json",FileAccess.WRITE)
	if f==null:
		fail("Native metadata open failed.")
		return
	f.store_string(JSON.stringify({"device":device,"driver":RenderingServer.get_current_rendering_driver_name(),"method":RenderingServer.get_current_rendering_method(),"records":records}))
	f.close()
	print("UNCERTAIN_LOD_NATIVE_CAPTURE_COMPLETE "+device)
	cleanup()
	quit(0)
